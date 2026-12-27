"""Rebuild P07 slide inputs from the archived ledger and the separate review."""
import csv
import json
import statistics as stats
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from research.shift_assignment import api, market

R = ROOT / "research/shift_assignment"
D = R / "development"
Q = ROOT / "quality/shift_review"
W = ROOT / "docs/shift"
H = {}


def data(path):
    payload = path.read_bytes()
    if path.suffix != ".zip":
        payload = payload.replace(b"\r\n", b"\n")
    H[path.relative_to(ROOT).as_posix()] = sha256(payload).hexdigest()
    return payload


def get(path):
    return json.loads(data(path))


def table(path):
    return list(csv.DictReader(data(path).decode().splitlines()))


def main():
    for path in [R / f for f in ("PROTOCOL.md", "README.md", "METHODS.md", "CONTRACT.md",
                 "ANSWERS.md", "posthoc/README.md", "test_shift.py", "scoring.py", "market.py",
                 "reliability/README.md", "reliability/study.py", "validation.py", "plan.py",
                 "search.py", "nominal.py", "analysis.py", "trial.py")] + [
                 Q / f for f in ("README.md", "ledger.py", "test_review.py", "bound.py",
                                 "audit.py", "oracle.py", "local.py")] + [
                 W / "index.html", W / "model.js", ROOT / "docs/mark.svg"]:
        data(path)
    manifest = get(D / "manifest.json")
    for f, expected in manifest["files"].items():
        assert sha256(data(D / f)).hexdigest() == expected
    summary = get(D / "summary.json")
    results = get(Q / "findings.json")
    appointments = get(Q / "appointments.json")
    post = get(R / "posthoc/summary.json")
    study = get(R / "reliability/evidence.json")
    assert study["original"] == manifest["files"]["records.zip"]
    assert summary["primary"] == "absence"
    cases = json.loads(data(W / "cases.js").decode().split("=", 1)[1].strip().rstrip(";"))
    sample = json.loads(cases["spill"]) if isinstance(cases["spill"], str) else cases["spill"]
    assert not api.audit(sample)
    assert [sample["methods"][k]["score"] for k in ("reference", "candidate")] == [150000, 100000]
    assert [sample["decisions"][k]["expected"] for k in ("reference", "candidate")] == [130000, 137600]
    # Enumerate 25 equiprobable paths for the hand-worked example.
    def score(order, times):
        t, total = 0, 0
        for j in order:
            job = sample["problem"]["jobs"][j]
            if t + job["minutes"] + 5 > 60:
                continue
            t += times[j]
            total += job["value"] * (6 if t > job["due"] else 10) // 10
        return total
    for k in ("candidate", "reference"):
        plan = sample["decisions"][k]
        order = plan["routes"][0]
        assert sum(score(order, (a, b)) for a in (20, 25, 25, 25, 30)
                   for b in (25, 30, 30, 30, 35)) == 25 * plan["expected"]
        assert score(order, (30, 25)) == sample["methods"][k]["score"]
    obs = table(D / "observations.csv")
    assert len(obs) == results["counts"]["observations"] == 600
    assert all(int(x["n"]) == int(x["on_time"]) + int(x["late"]) + int(x["queued"]) == 144
               and int(x["score"]) == int(x["gross"]) - sum(int(x[q + "_fee"]) for q in
               ("late", "queue", "owner", "change")) and int(x["overtime"]) == int(x["violations"]) == 0
               for x in obs)
    seeds = range(19701, 19731)
    scenarios = {}
    for scene in ("absence", "base", "slowdown", "cluster"):
        rows = {(int(x["seed"]), x["policy"]): x for x in obs if x["scenario"] == scene}
        assert len(rows) == 150
        dif = [int(rows[i, "candidate"]["score"]) - int(rows[i, "reference"]["score"]) for i in seeds]
        paired = results["scenarios"][scene]["paired"]
        assert paired == summary["scenarios"][scene]["candidate_minus"]["reference"]
        assert round(stats.mean(dif), 6) == paired["mean"]
        assert [sum(d > 0 for d in dif), dif.count(0), sum(d < 0 for d in dif)] == [
            paired[k] for k in ("wins", "ties", "losses")]
        assert [round(stats.mean(dif) + sign*2.045229642132703*stats.stdev(dif)/30**.5, 6)
                for sign in (-1, 1)] == paired["descriptive_ci95"]
        scenarios[scene] = paired
    def total(k, field):
        return sum(int(x[field]) for x in obs if x["policy"] == k and x["scenario"] == "absence")
    def diff(field):
        return total("candidate", field) - total("reference", field)
    money = [diff("gross")] + [-diff(k+"_fee") for k in ("late", "owner", "change", "queue")]
    assert sum(money) == diff("score") == 596444 and diff("on_time") == 1
    means = {k: total(k, "score")/30 for k in ("baseline", "p07", "reference", "screen", "candidate")}
    ap = appointments["counts"]
    assert ap["score_gain"] == diff("score")
    csv_ap = table(R / "posthoc/appointments.csv")
    delay = {}
    for k in ("reference", "candidate"):
        subset = [r for r in csv_ap if r["policy"] == k]
        values = [sum(int(x[q]) for x in subset) for q in ("pending_booked", "cancelled",
                  "delayed_over_30", "later_or_cancelled")]
        assert values[0] == ap["original_slots"] and values[1]+values[2] == values[3]
        assert values[3] == post["appointments"][k]["sum_later_or_cancelled"]
        delay[k] = values
    assert delay["candidate"][3] - delay["reference"][3] == ap["newly_failed"] - ap["restored"] == 46
    assert delay["candidate"][2] - delay["reference"][2] == 49
    common = next(r for r in table(Q / "cluster.csv") if r["seed"] == "19721")
    assert results["cluster_post_hoc"]["reversals"] == post["correlated"]["flip_seeds"]
    with ZipFile(D / "records.zip") as z:
        assert len(z.namelist()) == 128
        records = {n[:-5]: json.loads(z.read(n)) for n in z.namelist()}
    match = [(int(x["seed"]), x["policy"], int(x["nominal"]), int(x["ceiling"]))
             for x in obs if x["scenario"] == "absence" and x["status"] == "BOUND_MET"]
    assert sorted(match) == [(19730, k, 2037058, 2037058) for k in ("reference", "screen")]
    hit = records["small-19730-absence"]
    assert hit["decisions"]["reference"] == hit["diagnostics"]["screen"]
    pairs = [v for k, v in records.items() if k.endswith("-cluster")]
    assert len(pairs) == 32
    for c in pairs:
        s = records[f"{c['profile']}-{c['seed']}-slowdown"]
        assert all(c[k] == s[k] for k in ("problem", "decisions", "proof", "diagnostics"))
    r = records["small-19727-absence"]
    ref, cand = [r["methods"][k] for k in ("reference", "candidate")]
    assert [a["id"] for a, b in zip(ref["items"], cand["items"]) if a["net"] != b["net"]] == [26]
    assert [122, 3, 115, None] in r["problem"]["locked"]
    assert cand["items"][29]["end"] == 340 and cand["items"][26]["reason"] == "guard"
    assert cand["items"][26]["net"] - ref["items"][26]["net"] == -71727
    assert len(study["rows"]) == 10 and all(a["mip"] == "limit" for a in study["rows"])
    assert [i for i, a in enumerate(study["rows"]) if not a["same"]] == [8]
    extra = study["rows"][8]
    assert extra["round"] == 4
    old = records["standard-19701-slowdown"]
    problem, hidden = market.prepare(19701, "slowdown", "standard")
    new = api.assemble(19701, "slowdown", "standard", problem, hidden, study["plans"][8])
    assert not api.audit(new) and new["decisions_hash"] == extra["decisions_hash"]
    scores = []
    for doc in (old, new):
        scores.append([doc["methods"][k]["score"] for k in ("reference", "candidate")])
        for k in ("reference", "candidate"):
            x = doc["decisions"][k]
            assert (x["ceiling"], x["nominal"]) == (10038402, 9918559 if k == "reference" else 9879942)
    for k in ("reference", "candidate"):
        routes = [e["decisions"][k]["routes"] for e in (old, new)]
        assert [j for j, (a, b) in enumerate(zip(*routes)) if a != b] == [3, 11]
        assert set(routes[0][3]) ^ set(routes[1][3]) == {77, 252}
    assert [b-a for a, b in scores] == [extra["original_slowdown"], extra["slowdown"]]
    assert extra["slowdown"] - extra["original_slowdown"] == -119723
    return dict(notice=results["notice"], sources_sha256_lf=H, scores=scores, mean=means, money=money,
                change=diff("score"), paired=scenarios, appointment=ap, delay=delay,
                common=common, repeat=extra, cluster=results["cluster_post_hoc"],
                bound_met_absence=match, t_975_df29=2.045229642132703,
                audit=results["counts"], main=results["scenarios"]["absence"])


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, allow_nan=False))
