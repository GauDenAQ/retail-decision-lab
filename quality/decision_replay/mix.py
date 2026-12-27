"""P01 descriptive partition at fixed outreach schedules. No customer identifiers in output."""
from __future__ import annotations

from math import fsum

from .economics import close, effects, p01_score
from .evidence import COMMIT, NOTICE, SEEDS, require, same

METHODS = ("solve", "greedy")
GROUPS = ("unchanged", "changed", "solve_only", "greedy_only")


def partition(actions):
    """The same customer identifier is comparable only within one seed."""
    books = {}
    for name in METHODS:
        rows = actions[name]["rows"]
        books[name] = {row["id"]: row for row in rows}
        require(len(rows) == len(books[name]), "partition repeated customer")
    new, other = books["solve"], books["greedy"]
    common = new.keys() & other.keys()
    same_offer = {i for i in common if new[i]["offer"] == other[i]["offer"]}
    parts = {
        "unchanged": same_offer,
        "changed": common - same_offer,
        "solve_only": new.keys() - other.keys(),
        "greedy_only": other.keys() - new.keys(),
    }
    require(sum(map(len, parts.values())) == len(new.keys() | other.keys()), "partition size")
    return books, parts


def analyze(case, checked):
    """Input has passed contact checks and primary scoring before any grouping."""
    books, parts = partition(case["decisions"])
    data = case["data"]
    draws = effects(data["n"], case["seed"])
    groups = {}
    for label, ids in parts.items():
        group = {"customers": len(ids)}
        for name in METHODS:
            book = books[name]
            rows = [book[i] for i in sorted(ids) if i in book]
            m, extras = p01_score(data, {"rows": rows}, draws, {})
            group[name] = dict(kpi_k=m["kpi"], contacts=len(rows), harmful=m["harmful"],
                               fees_k=extras["fees_k"], expected_gifts_k=extras["expected_gifts_k"])
        group["delta_k"] = group["solve"]["kpi_k"] - group["greedy"]["kpi_k"]
        groups[label] = group
    same(groups["unchanged"]["solve"], groups["unchanged"]["greedy"], "unchanged partition")
    for name in METHODS:
        for key in ("kpi", "fees_k", "expected_gifts_k", "contacts", "harmful"):
            field = "kpi_k" if key == "kpi" else key
            total = fsum(part[name][field] for part in groups.values())
            close(total, checked[name][key], "partition " + key)
    comparison = checked["solve"]["kpi"] - checked["greedy"]["kpi"]
    close(fsum(g["delta_k"] for g in groups.values()), comparison, "partition total")
    return dict(seed=case["seed"], groups=groups, all_delta_k=comparison)


def report(rows):
    same([r["seed"] for r in rows], list(SEEDS), "all P01 checks")
    by_group = {}
    for label in GROUPS:
        records = [r["groups"][label] for r in rows]
        total = dict(customers=sum(g["customers"] for g in records),
                     mean_delta_k=fsum(g["delta_k"] for g in records) / len(rows))
        for name in METHODS:
            total[name] = dict(
                contacts=sum(g[name]["contacts"] for g in records),
                harmful=sum(g[name]["harmful"] for g in records),
                mean_kpi_k=fsum(g[name]["kpi_k"] for g in records) / len(rows),
                mean_fees_k=fsum(g[name]["fees_k"] for g in records) / len(rows),
                mean_expected_gifts_k=fsum(g[name]["expected_gifts_k"] for g in records) / len(rows),
            )
        by_group[label] = total
    common = by_group["changed"]["mean_delta_k"] + by_group["unchanged"]["mean_delta_k"]
    other = by_group["solve_only"]["mean_delta_k"] + by_group["greedy_only"]["mean_delta_k"]
    overall = fsum(r["all_delta_k"] for r in rows) / len(rows)
    close(common + other, overall, "total contrast")
    return dict(notice=NOTICE, source_commit=COMMIT, project="P01", cases=rows,
                interpretation="post_hoc_fixed_schedules", groups=by_group,
                common_mean_delta_k=common, different_reach_mean_delta_k=other, all_mean_delta_k=overall,
                common_negative_pairs=sum(r["groups"]["changed"]["delta_k"] < 0 for r in rows))
