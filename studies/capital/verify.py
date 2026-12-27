"""Independent scalar replay. No P04 solver, P04 generator, study policy or scoring calls."""
from __future__ import annotations

from math import floor, fsum, isclose, isfinite
from typing import NamedTuple

from research.p04_audit.audit import _hidden, _profiles
from .contract import N, NOTICE, NAMES, UNIT, VERSION, RULE, fingerprint, stamp

EPS = 1e-7
PROB = (.06, .24, .40, .24, .06)


class Row(NamedTuple):
    ident: int
    region: int
    review: bool
    capital: float
    el: float
    gain: float
    states: tuple
    realized: float
    loss: float
    outcome: float


def _require(condition, label):
    if not condition:
        raise ValueError(label)


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def _same(actual, expected, label):
    if type(expected) is int:
        _require(type(actual) is int and actual == expected, label)
    else:
        _require(_number(actual) and isclose(actual, expected, abs_tol=EPS, rel_tol=1e-11), label)


def _offers(raw, hidden, shock):
    demand, sensitivity, default = hidden
    rows = []
    for i, limit in enumerate(raw["old"]):
        old, income, spend, risk, act = (float(raw[k][i]) for k in
                                          ("old", "income", "spend", "risk", "activity"))
        r = int(raw["region"][i])
        if not (limit > 0 and income - spend >= 2200 and risk <= .066):
            continue
        for bump in (.20, .55):
            change = 100 * floor(old * bump / 100)
            if not 0 < change <= min(2.6 * income - old, 1.5 * (income - spend)):
                continue
            u = min(.96, .17 + .59 * act + .1 * bump)
            amount = change * (.27 + .37 * spend / income)
            pd = risk * (1 + .9 * bump)
            lgd = .46 + .07 * bump

            def cash(prob, default_prob):
                drawn = amount * prob
                ead = .31 * change + .69 * drawn
                k = .12 * ead
                el = default_prob * lgd * ead
                return k, el, .083 * drawn - .1 * k - 9 - el

            cap, loss, net = cash(u, pd)
            actual = cash(min(1., u * float(demand[i]) * shock), min(1., pd * float(default[i])))
            states = []
            for f in (.84, .94, 1.04, 1.14, 1.24):
                p = (.2 * min(1., u * f * .6) + .6 * min(1., u * f)
                     + .2 * min(1., u * f * 1.4))
                states.append(.12 * (.31 * change + .69 * amount * p))
            rows.append(Row(i, r, False, cap, loss, net, tuple(states), *actual))
        info = 11 + 270 * risk - 5 * act
        rows.append(Row(i, r, True, 0., 0., info - 12, (0.,) * 5, 0., 0.,
                        info * float(sensitivity[i]) - 12))
    return rows


def _certificate(cert, offers, timeout):
    _require(type(cert) is dict and set(cert) == {"prices", "plan_bound_k"}, "certificate fields")
    p = cert["prices"]
    if timeout:
        _require(p is None and cert["plan_bound_k"] is None, "timeout certificate")
        return None
    _require(type(p) is list and len(p) == 32 and all(_number(x) and x >= 0 for x in p),
             "invalid prices")
    soft = [p[7 + 5*s:12 + 5*s] for s in range(5)]
    for w, prices in zip(PROB, soft):
        _require(prices[0] + max(prices[1:]) <= w + 1e-12, "invalid shortage dual")
    cap, region = 55 * N, .31 * 55 * N
    intercept = (cap * (p[0] - .02) + 5 * N * p[1] + (N // 50) * p[2]
                 + region * fsum(p[3:7])
                 + fsum(v[0]*cap + region*fsum(v[1:]) for v in soft))
    rent = {}
    for row in offers:
        margin = (row.gain + (.02 - p[0] - p[3 + row.region]) * row.capital
                  - p[1] * row.el - p[2] * row.review
                  - fsum(k * (v[0] + v[1 + row.region]) for v, k in zip(soft, row.states)))
        rent[row.ident] = max(rent.get(row.ident, 0.), margin)
    ub = intercept + fsum(rent.values())
    _same(cert["plan_bound_k"], ub, "wrong dual bound")
    return ub


def _calculate(method, js, offers):
    _require(type(js) is list and len(js) <= N, "invalid decision list")
    _require(all(type(j) is int and 0 <= j < len(offers) for j in js), "invalid offer")
    chosen = [offers[j] for j in js]
    _require(len({row.ident for row in chosen}) == len(js), "duplicate customer")
    _require(js == sorted(js), "noncanonical order")
    c, r = 55 * N, .31 * 55 * N
    share = .95 if method == "reference" else 1.
    reviews = sum(row.review for row in chosen)
    cap, el, net = (fsum(row[k] for row in chosen) for k in (3, 4, 5))
    groups = [[row for row in chosen if row.region == i] for i in range(4)]
    regional = [fsum(x.capital for x in group) for group in groups]
    _require(reviews <= N // 50, "review capacity")
    _require(el <= 5*N + EPS, "EL limit")
    _require(cap <= c*share + EPS, "capital limit")
    _require(max(regional) <= r*share + EPS, "regional limit")
    held = max(0., c-cap)
    expected = 0.
    for s, probability in enumerate(PROB):
        state = [fsum(x.states[s] for x in group) for group in groups]
        expected += probability * max(fsum(state) - c, fsum(max(k - r, 0.) for k in state))
    actual = [fsum(x.realized for x in group) for group in groups]
    usage = fsum(actual)
    local_gap = fsum(max(0., k-r) for k in actual)
    deficit = max(0., usage-c)
    penalty = max(deficit, local_gap)
    gain = fsum(x.outcome for x in chosen)
    loss = fsum(x.loss for x in chosen)
    return dict(score=gain - held/50 - penalty, violations=0, net_k=gain, fee_k=held/50,
                penalty_k=penalty, shortfall_k=penalty, excess_k=deficit,
                region_excess_k=local_gap, over_count=int(deficit > EPS),
                regions_over_count=sum(k-r > EPS for k in actual), el_excess_k=max(0., loss-5*N),
                capital_k=usage, el_k=loss, headroom_k=held, reserve_pct=held*100/c,
                reviews_count=reviews, increases_count=len(js)-reviews,
                plan_capital_k=cap, plan_el_k=el, plan_region_max_k=max(regional),
                plan_net_k=net, plan_score_k=net - held/50 - expected)


def audit(record: dict) -> list[str]:
    """Validate a deserialized record. Return errors, including malformed input."""
    errors = []
    try:
        _require(type(record) is dict, "record type")
        keys = {"seed", "scenario", "methods", "decisions", "input_hash", "explanation",
                "disclaimer", "unit", "version", "n", "certificate", "checksum"}
        _require(set(record) == keys, "record fields")
        _require(type(record["seed"]) is int and record["seed"] >= 0, "seed")
        _require(record["scenario"] in ("base", "shift"), "scenario")
        _same(record["n"], N, "population")
        _require((record["version"], record["unit"], record["disclaimer"], record["explanation"])
                 == (VERSION, UNIT, NOTICE, RULE), "metadata")
        for key in ("methods", "decisions"):
            _require(type(record[key]) is dict and set(record[key]) == set(NAMES), key)
        raw = _profiles(record["seed"], N)
        _require(record["input_hash"] == fingerprint(raw), "input hash")
        offers = _offers(raw, _hidden(record["seed"], N), 1.1 if record["scenario"] == "shift" else 1.)
        expected = {}
        for name in NAMES:
            actual = record["methods"][name]
            _require(type(actual) is dict, name)
            allowed = ("FEASIBLE",) if name == "tier" else ("FEASIBLE", "TIME_LIMIT_FEASIBLE")
            _require(actual["status"] in allowed, name + " status")
            check = _calculate(name, record["decisions"][name], offers)
            expected[name] = check
            check["net_delta_k"] = check["net_k"] - expected["baseline"]["net_k"]
            _require(set(actual) == set(check) | {"status"}, name + " fields")
            for k, v in check.items():
                _same(actual[k], v, name + " " + k)
        bound = _certificate(record["certificate"], offers,
                             record["methods"]["candidate"]["status"] == "TIME_LIMIT_FEASIBLE")
        val = expected["candidate"]["plan_score_k"]
        _require(val + EPS >= max(m["plan_score_k"] for m in expected.values()), "fallback dominance")
        _require(bound is None or val <= bound + EPS, "bound exceeded")
        _require(record["checksum"] == stamp({k: v for k, v in record.items() if k != "checksum"}),
                 "checksum")
    except (ValueError, KeyError, IndexError, TypeError, ArithmeticError, AttributeError) as exc:
        errors.append(f"invalid RDL-21: {exc}")
    return errors
