"""Link the six residual proofs to both submitted and substituted plans."""

from .examples import scenario, score, sha
from .measure import ROOT, read, require


def followup(paired, *, rebuild=False, root=ROOT):
    folder = "quality/components_review/residual/"
    before = read(folder + "incumbents.json", root)["cases"]
    after = read(folder + "certificates.json", root)
    results = {}
    for key, row in paired.items():
        if row["group"] != "campaign" or row["v3"]["certificate"] != "open":
            continue
        name = "-".join(map(str, key))
        base = before[name]["plan"]
        proof = after["proofs"][name]
        audit = after["checks"][name]
        candidate = dict(base, score=row["best"], rows=proof["rows"] or base["rows"], strategy="posthoc",
                         status="BOUND_MET" if row["best"] == base["ceiling"] else "FEASIBLE")
        require(sha(base) == row["v3"]["plan_sha256"] and sha(candidate) == audit["plan"] and
                (proof["rows"] is None) == (base["score"] == candidate["score"]), f"Lịch {name}")
        results[name] = dict(delta=candidate["score"]-base["score"], changed=audit["changed"])
        if rebuild:
            count = recount(key, before[name]["prior"], row["problem_sha256"], base, candidate, audit)
            require(count == audit["changed"], f"Số khách {name}")
    require(len(results) == 6 and results.keys() == before.keys() == after["proofs"].keys(), "Thiếu lịch")
    return results


def recount(key, prior, digest, base, candidate, audit):
    # Optional input reconstruction uses the source proposal generator only. No search.
    from dispatch.market import eligible

    profile, seed, phase = key
    source, _ = eligible(seed, profile)
    initial = None
    if phase == "combined":
        initial = dict(rows=prior, score=score(source, prior)["score"])
    p = scenario(dict(source=source, recipe=dict(seed=seed), initial=initial, problem_sha256=digest))
    customers = []
    for plan in (base, candidate):
        ledger = score(p, plan["rows"])
        require(ledger["score"] == plan["score"], f"Điểm {key}")
        customers.append({p["offers"][j]["client"]: (j, w) for j, w in plan["rows"]})
    require(ledger["reserve"] == audit["reserved"] and ledger["contacts"] == audit["contacts"] and
            ledger["minutes"] == audit["minutes"], f"Sử dụng hạn mức {key}")
    x, y = customers
    return sum(x.get(i) != y.get(i) for i in set(x) | set(y))
