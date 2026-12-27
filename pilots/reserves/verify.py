"""Independent audit. No imports of planning, optimization or scoring code."""
from __future__ import annotations

from math import floor, fsum

import numpy as np
from research.p04_audit.audit import _profiles, _hidden
from studies.capital.verify import _offers, _calculate, _same, _require, _number

from .contract import CASES, N, NAMES, NOTICE, RULE, UNIT, VERSION, fingerprint, stamp

EPS = 1e-7
C = 165000.
R = 51150.


def ledger(seed, scenario, tier_keys=None):
    """Reconstruct raw data and the affected region from the archived RNG specification."""
    raw = _profiles(seed, N)
    demand, sensitivity, default = _hidden(seed, N)
    if scenario != "base":
        rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(2,)))
        rng.standard_normal(1 + 3*N)
        affected = floor(rng.random()*4)
        factors = {"shift": (1.20, 1.45), "reversal": (.80, .55)}[scenario]
        demand = demand * np.choose((raw["region"] == affected).astype(int), factors)
    rows = _offers(raw, (demand, sensitivity, default), 1.)
    # Independent raw offer enumeration for the two capital states.
    stress = []
    for i, old in enumerate(raw["old"]):
        income, spend = float(raw["income"][i]), float(raw["spend"][i])
        if not old or income-spend < 2200 or raw["risk"][i] > .066:
            continue
        for bump in (.20, .55):
            delta = floor(float(old)*bump/100)*100
            if not 0 < delta <= min(2.6*income-old, 1.5*(income-spend)):
                continue
            u = min(.96, .17 + .59*float(raw["activity"][i]) + .10*bump)
            q = .27 + .37*spend/income
            def capital(multiplier):
                drawn = delta*q*min(1., multiplier*u)
                return .12*(drawn+.31*(delta-drawn))
            row = rows[len(stress)]
            _require(row.ident == i and not row.review, "offer order")
            _same(row.capital, capital(1.), "nominal capital")
            if tier_keys is not None:
                pd = float(raw["risk"][i]) * (1 + .9*bump)
                preferred = (bump == .55) == (pd < .037)
                tier_keys.append((not preferred, pd, -row.gain, len(stress)))
            stress.append((capital(1.16), capital(1.32)))
        _require(rows[len(stress)].review and rows[len(stress)].ident == i, "review order")
        if tier_keys is not None:
            tier_keys.append((True, 1., -rows[len(stress)].gain, len(stress)))
        stress.append((0., 0.))
    _require(len(rows) == len(stress), "missing actions")
    return fingerprint(raw), rows, stress


def replay_distance(real, low, high):
    """Value of the one-budget residual via the dual, not the primal greedy algorithm."""
    need = [max(0., y-b) for y, b in zip(real, low)]
    widths = [h-b for b, h in zip(low, high)]
    def residual(t):
        convertible = fsum(max(0., w-t)*min(1., n/w)
                           for w, n in zip(widths, need) if w > 0)
        return fsum(need)-t-convertible
    return max(0., max(residual(t) for t in [0., *widths]))


def compute(method, picks, rows, stress):
    values = _calculate(method, picks, rows)
    if method == "fixed_10":
        _require(values["plan_capital_k"] <= .90*C+EPS and
                 values["plan_region_max_k"] <= .90*R+EPS, "fixed ten reserve")
    values["scenario_value_k"] = values.pop("plan_score_k")
    values["plan_value_k"] = values["plan_net_k"] - values["fee_k"]
    groups = [[i for i in picks if rows[i].region == r] for r in range(4)]
    low = [fsum(stress[i][0] for i in g) for g in groups]
    high = [fsum(stress[i][1] for i in g) for g in groups]
    real = [fsum(rows[i].realized for i in g) for g in groups]
    worst_total = fsum(low) + max(h-b for h, b in zip(high, low))
    ordinary = [max(0., b-R) for b in low]
    worst_area = fsum(ordinary) + max(max(0., h-R)-z for h, z in zip(high, ordinary))
    worst = max(worst_total-C, worst_area)
    if method == "candidate":
        _require(max(high) <= R + EPS and worst_total <= C+EPS, "robust capital")
    dist = replay_distance(real, low, high)
    _require(values["shortfall_k"] <= worst+dist+EPS, "realized shortfall exceeds bound")
    values.update(robust_total_k=worst_total, robust_peak_k=max(high), worst_shortfall_k=worst,
                  distance_k=dist, outside_count=int(dist > EPS), region_peak_k=max(real))
    return values


def pack(rows, order, share, chosen=()):
    """Scalar P04 admission formula, also usable to check maximality of a saved pack."""
    taken = {rows[j].ident for j in chosen}
    area = [fsum(rows[j].capital for j in chosen if rows[j].region == r) for r in range(4)]
    capital = fsum(area)
    el = fsum(rows[j].el for j in chosen)
    reviews = sum(rows[j].review for j in chosen)
    additions = []
    # For maximality, only call an omission certain if there is numerical slack.
    guard = EPS if chosen else 0.
    for j in order:
        x = rows[j]
        if x.ident in taken or x.gain <= 0 or reviews + x.review > 60:
            continue
        if not x.review and (capital+x.capital > C*share-guard or
                             area[x.region]+x.capital > R*share-guard or
                             el+x.el > 15000.-guard):
            continue
        taken.add(x.ident)
        capital += x.capital
        area[x.region] += x.capital
        el += x.el
        reviews += x.review
        additions.append(j)
    return sorted(additions)


def candidate_pack(rows, stress, chosen=()):
    """Reconstruct greedy additions using regional sums, without the solver's LP matrix."""
    gains = [x.gain + x.capital/50 for x in rows]
    used = {rows[j].ident for j in chosen}
    el = fsum(rows[j].el for j in chosen)
    reviews = sum(rows[j].review for j in chosen)
    low = [fsum(stress[j][0] for j in chosen if rows[j].region == r) for r in range(4)]
    high = [fsum(stress[j][1] for j in chosen if rows[j].region == r) for r in range(4)]
    indices = range(len(rows))
    # The largest resource coefficient of one offer is its upper exposure, EL or review.
    # When testing a saved pack only existence of an improving addition matters.
    order = indices if chosen else sorted(
        indices, key=lambda j: (-gains[j]/max(1., stress[j][1], rows[j].el), j))
    additions = []
    for j in order:
        x = rows[j]
        if x.ident in used or gains[j] <= 0 or reviews + x.review > 60:
            continue
        r = x.region
        b, h = stress[j]
        if el+x.el > 15000.+EPS or high[r]+h > R+EPS:
            continue
        # One common shock everywhere, one additional regional peak at most.
        peak = max(high[k]-low[k] + (h-b if k == r else 0.) for k in range(4))
        if fsum(low)+b+peak > C+EPS:
            continue
        used.add(x.ident)
        el += x.el
        reviews += x.review
        low[r] += b
        high[r] += h
        additions.append(j)
    return sorted(additions)


def candidate_checks(rows, stress, picks, plan_value):
    greedy = candidate_pack(rows, stress)
    lower = fsum(rows[j].gain + rows[j].capital/50 for j in greedy) - C/50
    _require(plan_value + EPS >= lower, "candidate greedy floor")
    # The solver also compares each core against its own greedy completion.
    extra = candidate_pack(rows, stress, picks)
    _require(fsum(rows[j].gain + rows[j].capital/50 for j in extra) <= EPS,
             "candidate incomplete pack")


def policy_checks(rows, stress, tier_keys, choices, values):
    """Necessary rules of the frozen selectors, without re-solving their LPs."""
    indices = range(len(rows))
    tier = sorted(indices, key=tier_keys.__getitem__)
    density = sorted(indices, key=lambda j: (-rows[j].gain/max(50., rows[j].capital), j))
    full_tier = pack(rows, tier, 1.)
    for name, share in (("baseline", 1.), ("reference", .95), ("fixed_10", .90)):
        js = choices[name]
        # P04.solve takes the largest nominal gain of tier, density and repaired LP.
        alternatives = (full_tier if share == 1. else pack(rows, tier, share),
                        pack(rows, density, share))
        floor_net = max(fsum(rows[j].gain for j in alt) for alt in alternatives)
        _require(values[name]["plan_net_k"] + EPS >= floor_net, name + " fallback floor")
        _require(all(rows[j].gain > 0 for j in js), name + " nonpositive offer")
        _require(not pack(rows, indices, share, js), name + " incomplete pack")
    # RDL-21 also considers keeping all, full tier and both original P04 controls.
    floor_scenario = max(-C/50, _calculate("tier", full_tier, rows)["plan_score_k"],
                         values["baseline"]["scenario_value_k"],
                         values["reference"]["scenario_value_k"])
    _require(values["scenario_v2"]["scenario_value_k"] + EPS >= floor_scenario,
             "scenario_v2 fallback floor")
    candidate_checks(rows, stress, choices["candidate"], values["candidate"]["plan_value_k"])


def certificate(cert, rows, stress):
    _require(type(cert) is dict and set(cert) == {"prices", "upper_k"}, "certificate fields")
    prices = cert["prices"]
    _require(type(prices) is list and len(prices) == 10 and
             all(_number(p) and p >= 0 for p in prices), "invalid dual prices")
    total, area, el, review = prices[:4], prices[4:8], prices[8], prices[9]
    intercept = C*(fsum(total)-.02) + R*fsum(area) + 15000*el + 60*review
    rent = {}
    for row, (b, h) in zip(rows, stress):
        r = row.region
        cost = b*fsum(total)+(h-b)*total[r] + h*area[r] + row.el*el + row.review*review
        rent[row.ident] = max(rent.get(row.ident, 0.), row.gain + row.capital/50 - cost)
    upper = intercept + fsum(rent.values())
    _same(cert["upper_k"], upper, "dual upper bound")
    return upper


def audit(record: dict) -> list[str]:
    try:
        keys = {"version", "seed", "scenario", "n", "input_hash", "methods", "decisions",
                "checksum", "unit", "disclaimer", "explanation", "certificate"}
        _require(type(record) is dict and set(record) == keys, "record fields")
        _require(type(record["seed"]) is int and record["seed"] >= 0, "seed")
        _require(type(record["scenario"]) is str and record["scenario"] in CASES, "scenario")
        _require(type(record["n"]) is int and record["n"] == N == 3000, "population")
        _require((record["version"], record["unit"], record["disclaimer"], record["explanation"])
                 == (VERSION, UNIT, NOTICE, RULE), "metadata")
        for key in ("decisions", "methods"):
            _require(type(record[key]) is dict and set(record[key]) == set(NAMES), key)
        tier_keys = []
        digest, rows, stress = ledger(record["seed"], record["scenario"], tier_keys)
        _require(record["input_hash"] == digest, "input hash")
        recalculated = {}
        for name in NAMES:
            got = record["methods"][name]
            _require(type(got) is dict and got["status"] == "FEASIBLE",
                     name + " status")
            expected = compute(name, record["decisions"][name], rows, stress)
            recalculated[name] = expected
            _require(set(got) == set(expected) | {"status"}, name + " fields")
            for key, value in expected.items():
                _same(got[key], value, name + " " + key)
        policy_checks(rows, stress, tier_keys, record["decisions"], recalculated)
        upper = certificate(record["certificate"], rows, stress)
        _require(recalculated["candidate"]["plan_value_k"] <= upper+EPS, "primal exceeds upper")
        _require(record["checksum"] == stamp({k: v for k, v in record.items() if k != "checksum"}),
                 "checksum")
        return []
    except (TypeError, ValueError, KeyError, IndexError, ArithmeticError, AttributeError) as exc:
        return [f"invalid RDL-39: {exc}"]
