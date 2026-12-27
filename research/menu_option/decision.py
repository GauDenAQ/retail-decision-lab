"""Two-period optimizer. This module has no access to the generator or test outcomes.

Column zero is no launch. Column j + 1 means menu j of P02. Only the sample
count K is observed between stages. A complete rule is sealed before testing.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.special import logsumexp
from scipy.stats import binom

SIZES = (0, 16, 48, 144)
TIE = 1e-9
TOL = 1e-6


def _number(x, low=0, high=math.inf):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise ValueError("Parameter outside its finite domain")


def _count(n):
    if type(n) is not int or not 0 <= n <= max(SIZES):
        raise ValueError("Invalid sample size")


@dataclass(frozen=True)
class Terms:
    hold: float = 250.0
    setup: float = 150.0
    unit: float = 5.0
    months: int = 1
    error: float = 0.0

    def __post_init__(self):
        for x in (self.hold, self.setup, self.unit):
            _number(x)
        _number(self.hold + self.setup + 144 * self.unit)
        if type(self.months) is not int or not 0 <= self.months <= 11:
            raise ValueError("The launch horizon must remain positive")
        _number(self.error, 0, 0.5)

    def fee(self, m):
        _count(m)
        return self.hold + self.setup + m * self.unit if m else 0.0

    def factor(self, m):
        _count(m)
        return (12 - self.months) / 12 if m else 1.0


@dataclass(frozen=True)
class Prior:
    values: np.ndarray
    prob: np.ndarray
    weight: np.ndarray

    def __post_init__(self):
        for key in ("values", "prob", "weight"):
            a = np.asarray(getattr(self, key))
            if a.dtype.kind not in "iuf" or not np.isfinite(a).all():
                raise ValueError("Prior must be finite and numerical")
            a = a.astype(float, copy=True)
            a.flags.writeable = False
            object.__setattr__(self, key, a)
        v, p, w = self.values, self.prob, self.weight
        if v.ndim != 2 or v.shape[1] < 2 or p.shape != (v.shape[0],) or w.shape != p.shape:
            raise ValueError("Unaligned markets or menus")
        if (v[:, 0] != 0).any() or (p < 0).any() or (p > 1).any():
            raise ValueError("Invalid outside action or response probability")
        if (w <= 0).any() or abs(w.sum() - 1) > 1e-12:
            raise ValueError("Require a positive normalized prior")


@dataclass(frozen=True)
class Rule:
    m: int
    actions: tuple[int, ...]

    def __post_init__(self):
        _count(self.m)
        if type(self.actions) is not tuple or len(self.actions) != self.m + 1:
            raise ValueError("One action is required per possible count")
        if any(type(a) is not int or a < 0 for a in self.actions):
            raise ValueError("Invalid action index")

    def choose(self, count: int) -> int:
        if type(count) is not int or not 0 <= count <= self.m:
            raise ValueError("Response count must be an integer in [0, m]")
        return self.actions[count]

    def validate(self, n_actions, *, official=True):
        if (type(n_actions) is not int or n_actions < 2 or max(self.actions) >= n_actions
                or (official and self.m not in SIZES)):
            raise ValueError("Rule outside feasible set")

    def menu_codes(self):
        return [a - 1 for a in self.actions]


@dataclass(frozen=True)
class Forecast:
    rule: Rule
    gross: float

    def net(self, terms):
        return terms.factor(self.rule.m) * self.gross - terms.fee(self.rule.m)


@dataclass(frozen=True)
class Plan:
    terms: Terms
    rules: dict[str, Rule]
    expected: dict[int, float]
    full_info: float

    def budget(self, m):
        v0, gross = self.expected[0], self.expected[m]
        delay = gross * (1 - self.terms.factor(m))
        fee = self.terms.fee(m)
        return dict(
            m=m, immediate=v0, evpi=self.full_info - v0, gross=gross, evsi=gross - v0,
            delay=delay, fee=fee, net=gross - delay - fee, gain=gross - delay - fee - v0,
            hold_break_even=gross - delay - v0 - self.terms.setup - self.terms.unit*m if m else None,
        )


def _argmax(rows):
    # The columns are ordered by preference in case of a numerical tie.
    return (rows >= rows.max(axis=1)[:, None] - TIE).argmax(axis=1)


def sample_value(prior: Prior, m: int, error: float = 0.0, allowed=None) -> Forecast:
    """Solve the second stage exactly by integration over the sufficient statistic."""
    _count(m)
    _number(error, 0, .5)
    p = error + (1 - 2*error) * prior.prob
    k = np.arange(m + 1)[:, None]
    log_joint = binom.logpmf(k, m, p) + np.log(prior.weight)
    log_prob = logsumexp(log_joint, axis=1)
    possible = np.isfinite(log_prob)
    posterior = np.exp(log_joint[possible] - log_prob[possible, None])
    means = posterior @ prior.values
    if allowed is not None:
        if 0 not in allowed or any(type(a) is not int or not 0 <= a < means.shape[1] for a in allowed):
            raise ValueError("Bad action restriction")
        means[:, ~np.isin(np.arange(means.shape[1]), list(allowed))] = -np.inf
    actions = np.zeros(m + 1, dtype=int)
    actions[possible] = _argmax(means)
    chosen = means[np.arange(len(means)), actions[possible]]
    gross = float(np.exp(log_prob[possible]) @ chosen)
    return Forecast(Rule(m, tuple(actions.tolist())), gross)


def best_stage(options, terms):
    """Optimize net value including m=0. No refund on a negative sample."""
    if 0 not in options or any(m != f.rule.m for m, f in options.items()):
        raise ValueError("Inconsistent trial alternatives")
    top = max(v.net(terms) for v in options.values())
    return min(m for m, f in options.items() if f.net(terms) >= top - TIE)


def plan(prior, nominal, terms=Terms()):
    raw = np.asarray(nominal)
    if (raw.shape != (prior.values.shape[1],) or raw.dtype.kind not in "iuf"
            or not np.isfinite(raw).all() or raw[0] != 0):
        raise ValueError("Inconsistent nominal vector")
    alternatives = {m: sample_value(prior, m, terms.error) for m in SIZES}
    expected = {m: f.gross for m, f in alternatives.items()}
    perfect = float(prior.weight @ prior.values.max(axis=1))
    if np.min(np.diff([0., *expected.values(), perfect])) < -TOL:
        raise ArithmeticError("Invalid information bounds")
    m = best_stage(alternatives, terms)
    now = alternatives[0].rule
    current = now.actions[0]
    rules = {
        "none": Rule(0, (0,)),
        "nominal": Rule(0, (1 + int(np.argmax(np.round(raw[1:], 6))),)),
        "immediate": now,
        "option": alternatives[m].rule,
        **{f"trial{n}": alternatives[n].rule for n in SIZES[1:]},
        "screen48": sample_value(prior, 48, terms.error, (0, current)).rule,
        "blind48": Rule(48, (current,)*49),
    }
    for r in rules.values():
        r.validate(len(nominal))
    return Plan(terms, rules, expected, perfect)
