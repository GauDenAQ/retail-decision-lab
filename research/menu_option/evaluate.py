"""After the rule table is sealed, score all K, plus one common-random-number path."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy.stats import binom

from .decision import Rule, Terms
from .market import SCENES


@dataclass(frozen=True)
class Condition:
    terms: Terms
    actual_error: float = 0.0
    swap: bool = False

    def __post_init__(self):
        if type(self.terms) is not Terms or type(self.swap) is not bool:
            raise ValueError("Invalid conditions")
        if type(self.actual_error) not in (int, float) or not 0 <= self.actual_error <= .5:
            raise ValueError("Incorrect realized signal quality")

    def prob(self, paid):
        return self.actual_error + (1 - 2*self.actual_error)*paid

    def pre_index(self, j):
        return (0, 2, 1)[j] if self.swap else j


DEFAULT = Terms()
CONDITIONS = {
    "default": Condition(DEFAULT),
    "free": Condition(Terms(0, 0, 0, 0)),
    "hold0": Condition(replace(DEFAULT, hold=0)),
    "hold1000": Condition(replace(DEFAULT, hold=1000)),
    "delay0": Condition(replace(DEFAULT, months=0)),
    "delay2": Condition(replace(DEFAULT, months=2)),
    "unit15": Condition(replace(DEFAULT, unit=15)),
    "known15": Condition(replace(DEFAULT, error=.15), .15),
    "unknown15": Condition(DEFAULT, .15),
    "known50": Condition(replace(DEFAULT, error=.5), .5),
    "unknown50": Condition(DEFAULT, .5),
    "swap": Condition(DEFAULT, swap=True),
}


def score(rule: Rule, values, prob: float, terms: Terms, path):
    truth = np.asarray(values)
    if (truth.ndim != 1 or truth.dtype.kind not in "iuf" or len(truth) < 2
            or truth[0] != 0 or not np.isfinite(truth).all() or type(prob) not in (float, int)
            or not 0 <= prob <= 1):
        raise ValueError("Invalid test market")
    m = rule.m
    rule.validate(len(truth), official=False)
    draws = np.asarray(path)
    if (draws.ndim != 1 or len(draws) < m or draws.dtype.kind not in "iuf"
            or not np.isfinite(draws).all() or (draws < 0).any() or (draws >= 1).any()):
        raise ValueError("Invalid test path")
    action = np.asarray(rule.actions)
    mass = binom.pmf(np.arange(m + 1), m, prob)
    if abs(mass.sum() - 1) > 1e-10:
        raise ArithmeticError("Invalid count distribution")
    fee = terms.fee(m)
    gross = truth[action]
    net = terms.factor(m) * gross - fee
    optimum = float(truth.max())
    if net.max() > optimum + 1e-6:
        raise ArithmeticError("Policy exceeds perfect foresight")
    observed = int(np.sum(draws[:m] < prob))
    expected = float(net @ mass)
    return dict(
        m=m, fee=fee, gross=float(gross @ mass),
        delay=float((1 - terms.factor(m)) * (gross @ mass)), score=expected,
        open=float((action > 0) @ mass), loss_open=float((gross < 0) @ mass),
        loss_net=float((net < 0) @ mass),
        missed=float(((action == 0) & (optimum > 0)) @ mass), gap=optimum - expected,
        observed=observed, menu=rule.choose(observed) - 1, path=float(net[observed]),
    )


def outcomes(policy, states, condition, path):
    if len(states) != len(SCENES) or policy.terms != condition.terms:
        raise ValueError("Mismatched terms or missing test market")
    for j, name in enumerate(SCENES):
        prob = condition.prob(states[condition.pre_index(j)].paid)
        values = states[j].values
        perfect = Rule(0, (int(values.argmax()),))
        rules = {**policy.rules, "perfect": perfect}
        for method, r in rules.items():
            r.validate(len(values))
            metrics = score(r, values, prob, policy.terms, path)
            yield dict(scene=name, method=method, p=prob, **metrics)
