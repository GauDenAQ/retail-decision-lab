"""Counterexamples and business-rule changes. No modification to graded cases."""
from __future__ import annotations

from copy import deepcopy
import json
import sys

from ..domain import DISCLAIMER, make_case
from .solution import book, candidates


def isolated(case, menu):
    """Measure the error in adding separately evaluated SKUs."""
    chosen = [p for p in case["packages"] if p["code"] in menu.split("+")]
    outside = book(case, (), "base")[0]
    parts = {p["code"]: book(case, [p], "base")[0] - outside for p in chosen}
    joint = book(case, chosen, "base")[0] - outside
    clients = sum(g["count"] for g in case["groups"] if g["eligible"])
    duplicate_contacts = (len(chosen) - 1) * clients * case["scenarios"]["base"]["contact_k"] * 1000
    return dict(menu=menu, isolated_d=parts, sum_d=sum(parts.values()),
                corrected_for_contacts_d=sum(parts.values()) + duplicate_contacts, joint_d=joint)


def standalone(seed):
    c = make_case(seed)
    # This heuristic ignores competition for customers. Check the assembled plan.
    best = []
    for letter in "ABC":
        options = [p for p in c["packages"] if p["code"][0] == letter]
        v = max(options, key=lambda p: book(c, [p], "base")[0])
        best.append(v["code"])
    policy = "+".join(best)
    feasible = {k: base for k, base, _ in candidates(c)}
    return dict(seed=seed, independently_chosen=policy, feasible_base_d=feasible.get(policy),
                joint_best=max(feasible, key=feasible.get), joint_best_d=max(feasible.values()))


def scenarios():
    """The original case stays intact. Mutants are evaluated outside grade()."""
    base = make_case(42)
    yield "original", base
    for name, values in [
        ("price_sensitive", dict(weight_add=65)),
        ("rich_rewards", dict(redemption_add=65)),
        ("low_usage", dict(usage_pct=10, weight_add=80, redemption_add=90)),
    ]:
        c = deepcopy(base)
        c["scenarios"]["stress"].update(values)
        yield name, c
    c = deepcopy(base)
    c["budget_d"] = 90_000_000
    yield "larger_fund", c
    c = deepcopy(base)
    for p in c["packages"]:
        p["threshold_k"] //= 2
    yield "easier_waiver", c
    c = deepcopy(base)
    for g in c["groups"]:
        g["count"] *= 1000
    for p in c["packages"]:
        p["fixed_k"] *= 1000
    c["budget_d"] *= 1000
    yield "repeat_1000_identical_books", c


def frontier(case):
    options = list(candidates(case))
    base = max(options, key=lambda r: r[1])
    robust = max(options, key=lambda r: r[2])
    return dict(feasible=len(options), customers=sum(g["count"] for g in case["groups"]),
                base=base[0], best_base_d=base[1], floor_of_base_d=base[2],
                robust=robust[0], base_of_robust_d=robust[1], best_floor_d=robust[2])


def report():
    return dict(disclaimer=DISCLAIMER, unit="đồng dự báo tăng thêm trong 12 tháng",
                variants_seed_42={k: frontier(c) for k, c in scenarios()},
                standalone=[standalone(seed) for seed in (0, 42)],
                separate_42=[isolated(make_case(42), code)
                             for code in ("A1+B1", "A2+B1", "A3+B3+C3")])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report(), ensure_ascii=False, indent=2))
