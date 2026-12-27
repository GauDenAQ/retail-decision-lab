"""Supplementary analysis after the main run, without refitting to target outcomes."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import fsum

import numpy as np

from pilots.pricing.design import NOTICE, population
from quality.menu import oracle
from . import audit
from .decision import plan
from .experiment import ROOT, protocol_check, seal
from .market import SCENES, SEEDS, generate, history_ids, learn, nominal_only

GROUPS = ("watch", "other")
METRICS = ("uptake", "high_fee", "lost_waiver")
POLICIES = ("none", "nominal", "immediate", "option")


def once(target, history):
    dist = learn(target, history)
    policy = plan(dist, target.nominal.values)
    audit.check_plan(dist, target.nominal.values, policy, policy.terms)
    return dist, policy


def tickets(prior, policy):
    """Given the prior and its precommitted option, explain every possible count."""
    rule = policy.rules["option"]
    m = rule.m
    t = policy.terms
    signal = (1 - t.error)*prior.prob + t.error*(1 - prior.prob)
    joint = audit.likelihood(m, signal) * prior.weight
    mass = joint.sum(axis=1)
    audit.require((mass > 0).all(), "Explanation needs positive mass")
    posterior = (joint / mass[:, None]).astype(float)
    annual = posterior @ prior.values
    for k, a in enumerate(rule.actions):
        row = annual[k]
        launch = 1 + int(np.where(row[1:] >= row[1:].max()-1e-9)[0][0])
        audit.require(a == (launch if row[launch] > 1e-9 else 0), "Wrong exercise decision")
        conditional = float(row[launch] * t.factor(m))
        yield dict(
            k=k, m=m, menu=a-1, best_if_mandatory=launch-1,
            probability=float(mass[k]), conditional_launch_advantage=conditional,
            loss_if_launched=float(posterior[k] @ (prior.values[:, launch] < 0)),
            sunk=t.fee(m), net_if_cancel=-t.fee(m),
            net_if_launch=conditional - t.fee(m),
            conditional_net=float(t.factor(m) * row[a] - t.fee(m)),
        )


def explain(seed, count):
    """Read historical outcomes and target nominal data only. Does not read result files."""
    history = tuple(generate(s) for s in history_ids("split", seed))
    target = nominal_only(seed)
    prior, policy = once(target, history)
    policy.rules["option"].choose(count)  # strict validation before indexing
    evidence = seal("split", seed, target, history, policy)
    return dict(notice=NOTICE, seed=seed, table_hash=evidence["table_hash"],
                unit="nghìn đồng", **list(tickets(prior, policy))[count])


def exposure(seed, index, policy):
    x, _ = population(seed)
    book = oracle.Book(x, oracle.CASES[SCENES[index]], oracle.make_future(seed, 1000))
    pilot = book.detail(676)
    p = (pilot["new_customers"] - pilot["waived"]) / 1000
    by_menu = {-1: np.zeros((2, 3))}
    results = {}
    for name in POLICIES:
        r = policy.rules[name]
        counts = audit.likelihood(r.m, p).ravel().astype(float)
        totals = np.zeros((2, 3))
        for code in set(r.menu_codes()):
            if code not in by_menu:
                d = book.detail(code)
                by_menu[code] = np.asarray([
                    [d[g+"_uptake_pct"], d[g+"_high_fee_pct"], d[g+"_lost_waiver"]*100/d[g+"_mass"]]
                    for g in GROUPS
                ])
            w = counts[np.array(r.menu_codes()) == code].sum()
            totals += by_menu[code]*w
        audit.require((totals >= 0).all() and (totals <= 100).all()
                      and (totals[:, 0, None] + 1e-9 >= totals[:, 1:]).all(),
                      "Inconsistent group denominators")
        results[name] = totals
    return np.stack(list(results.values()))


def threshold(scenes):
    gain = {s: scenes[s]["paired"]["option_minus_immediate"]["mean"] for s in SCENES}
    rest = (gain["base"] + gain["reversal"]) / 2
    slope = gain["shift"] - rest
    audit.require(rest < 0 < gain["shift"], "No interior threshold")
    return dict(shift_break_even=-rest / slope, intercept=rest, slope=slope,
                gain_at_equal=rest+slope/3, gain_at_10pct_shift=rest+.1*slope,
                gain_at_50pct_shift=rest+.5*slope)


def supplement():
    protocol_check()
    summary = json.loads((ROOT/"summary.json").read_text(encoding="utf-8"))["split"]
    main = json.loads((ROOT/"tables.json").read_text(encoding="utf-8"))["records"]
    history = tuple(generate(s) for s in SEEDS[:18])
    result = dict(
        notice=NOTICE, kind="Bổ sung sau phân tích chính, không thay quy tắc",
        fixed_policy_weights=threshold(summary["scenes"]), percentages={},
    )
    exposures = []
    for seed in SEEDS[18:]:
        target = nominal_only(seed)
        prior, policy = once(target, history)
        sealed = seal("split", seed, target, history, policy)
        audit.require(sealed in main, "Changed decisions")
        if seed == 4625:
            t = list(tickets(prior, policy))
            audit.close(fsum(x["probability"]*x["conditional_net"] for x in t),
                        policy.budget(t[0]["m"])["net"], "Incorrect posterior total")
            result["example"] = dict(seed=seed, table_hash=sealed["table_hash"], tickets=t)
        exposures.append(np.stack([exposure(seed, j, policy) for j in range(3)]))
    per_scene = np.mean(exposures, axis=0)
    for s, matrix in zip((*SCENES, "equal"), (*per_scene, per_scene.mean(axis=0))):
        result["percentages"][s] = {
            name: {
                group: {metric: float(v) for metric, v in zip(METRICS, vector)}
                for group, vector in zip(GROUPS, rows)
            } for name, rows in zip(POLICIES, matrix)
        }
    return result


def report(obj):
    # Preserve rare positive tail probabilities while rounding monetary values.
    def precision(node):
        if type(node) is list:
            return [precision(x) for x in node]
        if type(node) is dict:
            return {k: precision(x) for k, x in node.items()}
        return float(format(node, ".12g")) if type(node) is float else node

    return json.dumps(precision(obj), allow_nan=False, indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--seed", type=int, help="Explain one target from 4619 through 4630")
    modes.add_argument("--write", action="store_true")
    modes.add_argument("--check", action="store_true")
    parser.add_argument("--count", type=int)
    args = parser.parse_args()
    if (args.seed is None) != (args.count is None):
        parser.error("Provide both --seed and --count for a ticket")
    if args.seed is not None:
        print(report(explain(args.seed, args.count)))
        return
    result = supplement()
    payload = report(result)
    target = ROOT / "diagnostics.json"
    if args.write:
        target.write_text(payload, encoding="utf-8", newline="\n")
    audit.require(target.read_text(encoding="utf-8") == payload, "Diagnostics differ")
    print(NOTICE)
    print("diagnostics.json", sha256(payload.encode()).hexdigest())


if __name__ == "__main__":
    main()
