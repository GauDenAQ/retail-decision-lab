"""Derive P07 report numbers from stored assignments. No solver or random draws."""
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = "research/shift_assignment/"
Q = "quality/shift_review/"
D = R + "development/"
P = R + "posthoc/"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("absence", "base", "slowdown", "cluster")
SEEDS = range(19701, 19731)
N = len(SEEDS)
T975 = 2.045229642132703  # t(0.975, 29), used before rounding the displayed endpoints.
H, T = "reference", "candidate"
NOISE = ((-5, 1), (0, 3), (5, 1))


def need(condition, where):
    if not condition:
        raise ValueError(where)


def fingerprint(name):
    b = (ROOT / name).read_bytes()
    return sha256(b if name.endswith(".zip") else b.replace(b"\r\n", b"\n")).hexdigest()


def read(name):
    return json.loads((ROOT / name).read_bytes())


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def value(problem, route, staff, booked, noise=None):
    """Expected service gains relative to queueing. Condition on active duration first."""
    t = problem["cut"]
    clocks = {t: F(1)}
    jobs = problem["jobs"]
    for i, j, start, end in problem["locked"]:
        if j == staff and end is None:
            possible = {start + jobs[i]["minutes"] + e: w for e, w in NOISE}
            z = sum(w for u, w in possible.items() if u > t)
            clocks = {u: F(w, z) for u, w in possible.items() if u > t}
    result = F(0)
    for i in route:
        job = jobs[i]
        minutes = job["minutes"] + problem["extra"]
        gain = job["value"] + problem["queue_fee"]
        if booked.get(i) == staff:
            gain += problem["change_fee"]
        if job["previous"] not in (None, staff):
            gain -= job["switch"]
        after = defaultdict(F)
        for clock, prob in clocks.items():
            if clock + minutes + 5 > problem["horizon"]:
                after[clock] += prob
                continue
            for e, w in NOISE if noise is None else [(noise, 5)]:
                finish = clock + minutes + e
                share = prob * w / 5
                after[finish] += share
                cost = job["value"] * problem["late_pct"] // 100 if finish > job["due"] else 0
                result += share * (gain - cost)
        clocks = after
        need(sum(clocks.values()) == 1, "probability")
    return result


def expectation(r, key, common=False):
    # Linearity suffices for the mean with common shocks, not for the loss probability.
    p = r["problem"]
    booked = {i: j for j, ids in enumerate(p["prior"]) for i in ids}
    pending = set(range(r["n"])) - {q[0] for q in p["locked"]}
    x = F(-p["queue_fee"] * len(pending) - p["change_fee"] * len(pending & booked.keys()))
    for j, ids in enumerate(r["decisions"][key]["routes"]):
        if common:
            x += sum(w * value(p, ids, j, booked, e) for e, w in NOISE) / 5
        else:
            x += value(p, ids, j, booked)
    if not common:
        need(round(x) == r["decisions"][key]["expected"], "expected")
    return x


def spill_case():
    # Only parse JSON, do not execute any JavaScript.
    text = (ROOT / "docs/shift/cases.js").read_text(encoding="utf-8-sig")
    r = json.loads(text.split("=", 1)[1].strip().rstrip(";"))["spill"]
    if isinstance(r, str):
        r = json.loads(r)
    p = r["problem"]
    need(p["cut"] == p["change_fee"] == p["queue_fee"] == 0 and p["horizon"] == 60, "spill")
    need([(x["minutes"], x["due"], x["value"]) for x in p["jobs"]] ==
         [(25, 60, 100000), (30, 55, 50000)], "spill jobs")
    for key, order in [(H, [1, 0]), (T, [0, 1])]:
        a = r["decisions"][key]
        need(a["routes"] == [order], "spill route")

        def score(u, v):
            clock = gain = 0
            for i in order:
                job = p["jobs"][i]
                if clock + job["minutes"] + 5 <= 60:
                    clock += job["minutes"] + (u, v)[i]
                    gain += job["value"] * (6 if clock > job["due"] else 10) // 10
            return gain

        x = sum(score(u, v) * w * z for (u, w), (v, z) in product(NOISE, repeat=2))
        need(F(x, 25) == a["expected"] == expectation(r, key), "spill expected")
        need(score(0, 0) == a["nominal"] == a["ceiling"] == 150000, "spill nominal")
        need(score(5, -5) == r["methods"][key]["score"], "spill realized")
    return r


def check_archive():
    pack = read(D + "manifest.json")
    for name in ("records.zip", "observations.csv", "summary.json", "timings.csv"):
        need(fingerprint(D + name) == pack["files"][name], name)
    need(fingerprint(D + "manifest.json") == findings["manifest_sha256"], "reviewed version")
    with ZipFile(ROOT / D / "records.zip") as z:
        all_cases = {k[:-5]: json.loads(z.read(k)) for k in z.namelist()}
    need(len(all_cases) == pack["records"] == 128, "size")
    need(sum(k.endswith("-cluster") for k in all_cases) == 32, "paired cases")
    for k, r in all_cases.items():
        p = r["problem"]
        need((p["horizon"], p["cut"], p["change_fee"], p["queue_fee"], p["late_pct"]) ==
             (360, 125, 6000, 8000, 40), "rules")
        need({j["switch"] for j in p["jobs"]} == {18000}, "owner")
        need(p["absent"] == (list(range(4)) if k.endswith("-absence") else []), "staff")
        need(p["extra"] == (5 if k.endswith(("-cluster","-slowdown")) else 0), "extra")
        if k.startswith("small-"):
            need(len(p["staff"]) == 12 and len(p["jobs"]) == 144, "scale")
        if k.endswith("-cluster"):
            other = all_cases[k.replace("-cluster", "-slowdown")]
            for field in ("problem", "decisions", "proof", "input_hash", "decisions_hash"):
                need(r[field] == other[field], k + field)
        for m in r["methods"].values():
            need(m["overtime"] == m["violations"] == 0, k)
            need(sum(x["net"] for x in m["items"]) == m["score"], k)
        b = r["proof"]
        u = b["empty"] + (sum(b["prices"]) + sum(b["staff"])) // b["scale"]
        need(min(u, b["independent"]) == b["ceiling"], k + " bound")
    obs = rows(D + "observations.csv")
    need(len(obs) == 600, "observations")
    index = {}
    for row in obs:
        key = (row["scenario"], int(row["seed"]), row["policy"])
        sc, seed, method = key
        r = all_cases[f"small-{seed}-{sc}"]
        need(key not in index and r["n"] == 144 and r["notice"] == NOTICE, str(key))
        index[key] = row
        d = r["diagnostics"]["screen"] if method == "screen" else r["decisions"][method]
        for field in ("nominal", "expected", "ceiling", "gap", "status"):
            need(str(d[field]) == row[field], f"{key} {field}")
        need(d["ceiling"] == r["proof"]["ceiling"] == d["nominal"] + d["gap"], "ceiling")
        need(d["gap"] >= 0 and (d["gap"] == 0) == (d["status"] == "BOUND_MET"), "status")
        if method == "screen":
            continue
        a = r["methods"][method]
        for field in "score gross late_fee owner_fee change_fee queue_fee on_time late queued guarded moves cancelled".split():
            need(a[field] == int(row[field]), field)
        need(a["score"] == a["gross"] - sum(a[x] for x in FEES), "score")
    return all_cases, index


def case(seed, scene="absence"):
    return records[f"small-{seed}-{scene}"]


def total(method, key="score", scene="absence"):
    return sum(int(index[scene, seed, method][key]) for seed in SEEDS)


def compare(scene):
    out = findings["scenarios"][scene]
    vals, exps = [], []
    for seed in SEEDS:
        r = case(seed, scene)
        vals.append(r["methods"][T]["score"] - r["methods"][H]["score"])
        exps.append(expectation(r, T) - expectation(r, H))
    m, s = mean(vals), stdev(vals)
    h = T975 * s / sqrt(N)
    stats = dict(n=N, wins=sum(i > 0 for i in vals), losses=sum(i < 0 for i in vals),
                 ties=vals.count(0), mean=round(m, 6), sd=round(s, 6), min=min(vals), max=max(vals),
                 descriptive_ci95=[round(m - h, 6), round(m + h, 6)],
                 best_seed=SEEDS[vals.index(max(vals))], worst_seed=SEEDS[vals.index(min(vals))])
    need(stats == out["paired"] == summary["scenarios"][scene]["candidate_minus"][H], scene)
    for key, x in out["mean_minus"].items():
        need(round((total(T, scene=scene) - total(key, scene=scene)) / N, 6) == x, key)
    need(round(float(mean(exps)), 6) == out["expected_delta"], scene)
    need(round((total(T, "nominal", scene) - total(H, "nominal", scene)) / N, 6) ==
         out["nominal_delta"], scene)
    need(round((total("screen", scene=scene) - total(H, scene=scene)) / N, 6) ==
         out["from_screening"], scene)
    return dict(zip(SEEDS, exps))


def appointments():
    counts, wins = Counter(), 0
    table = {}
    for seed in SEEDS:
        m = case(seed)["methods"]
        outcome = []
        for key in (H, T):
            slots = {x["id"]: x for x in m[key]["items"]
                     if x["phase"] == "pending" and x["booked"] is not None}
            cancel = {i for i, x in slots.items() if x["start"] is None}
            late = {i for i, x in slots.items() if i not in cancel and x["start"] > x["appointment"] + 30}
            counts[key, "cancel"] += len(cancel)
            counts[key, "late"] += len(late)
            outcome.append((slots.keys(), cancel | late))
        (ix, old), (iy, new) = outcome
        need(ix == iy, "appointments")
        counts["original_slots"] += len(ix)
        counts["failed_both"] += len(old & new)
        counts["restored"] += len(old - new)
        counts["newly_failed"] += len(new - old)
        wins += int(len(new) > len(old) and m[T]["score"] > m[H]["score"])
    for key in (H, T):
        a, b = counts[key, "cancel"], counts[key, "late"]
        need(a == total(key, "cancelled") and b == slots_review[key + "_late"], key)
        need(a + b == post["appointments"][key]["sum_later_or_cancelled"], key)
        table[key] = [a, b, a + b]
    for name in ("original_slots", "failed_both", "restored", "newly_failed"):
        need(counts[name] == slots_review[name], name)
    need(wins == slots_review["wins_with_more"] and total(T)-total(H) == slots_review["score_gain"], "wins")
    return table


def common_law():
    rows_ = {int(r["seed"]): r for r in rows(P + "correlation.csv")}
    need(set(rows_) == set(SEEDS), "correlation panel")
    independent = {int(row["seed"]): row for row in rows(Q + "cluster.csv")}
    for seed, row in rows_.items():
        r = case(seed, "cluster")
        x = expectation(r, T, True) - expectation(r, H, True)
        y = expectations["cluster"][seed]
        for field, key in [("independent", "independent_mean"), ("common", "common_mean"),
                           ("loss", "p_loss"), ("realized", "cluster_realized")]:
            need(abs(F(row[field]) - F(independent[seed][key])) < F(1,10**6), "review " + key)
        need(x == F(row["common"]) and y == F(row["independent"]), "cluster")
        need(int(row["realized"]) == r["methods"][T]["score"] - r["methods"][H]["score"], "cluster score")
        need(sum(F(row[k]) for k in ("win", "tie", "loss")) == 1, "mass")
        if x < 0 < y:
            need(y/(y-x) == F(row["threshold"]), "mixture")
    need([k for k, v in rows_.items() if F(v["common"]) < 0 < F(v["independent"])] ==
         findings["cluster_post_hoc"]["reversals"] == post["correlated"]["flip_seeds"], "sign")
    need(round(float(mean(F(v["common"]) for v in rows_.values())), 6) ==
         findings["cluster_post_hoc"]["common_mean"], "common mean")
    return rows_


FEES = ("late_fee", "owner_fee", "change_fee", "queue_fee")
findings = read(Q + "findings.json")
summary = read(D + "summary.json")
post = read(P + "summary.json")
slots_review = read(Q + "appointments.json")["counts"]
records, index = check_archive()
expectations = {k: compare(k) for k in SCENES}
slots = appointments()
correlated = common_law()
spill = spill_case()

# Check the small integers used explicitly to explain the arithmetic in the text.
def prose_guards():
    for key, diff in dict(on_time=1, late=2, moves=7, cancelled=-3, queued=-3).items():
        need(total(T, key) - total(H, key) == diff, "example " + key)
    need(read(Q + "appointments.json")["extra"] == slots[T][2]-slots[H][2] == 46, "events")
    need(slots[T][1]-slots[H][1] == 49, "served")
    matched = {(seed, k) for (sc, seed, k), row in index.items()
               if sc == "absence" and row["status"] == "BOUND_MET"}
    need(matched == {(19730, H), (19730, "screen")}, "absence bound hits")
    common = case(19730)["diagnostics"]["screen"]
    need(common == case(19730)["decisions"][H] and common["nominal"] == 2037058,
         "19730 same nominal schedule")
    scores = [case(s)["methods"][T]["score"] - case(s)["methods"][H]["score"] for s in SEEDS]
    def lower(t):
        return round(mean(scores) - t * stdev(scores) / sqrt(N), 2)
    need((lower(T975), lower(round(T975, 5))) == (-40.45, -40.46), "t precision")
    r = case(19727)
    h, t = [r["methods"][k]["items"][26] for k in (H, T)]
    need((h["appointment"], h["due"], h["minutes"], h["scheduled"], t["scheduled"]) ==
         (230, 480, 20, 11, 11), "handoff 26")
    need(r["decisions"][H]["nominal"] == r["decisions"][T]["nominal"], "19727 nominal")
    need(r["decisions"][T]["routes"][11][-2:] == [29, 26], "tail order")
    need(spill["decisions"][T]["expected"] - spill["decisions"][H]["expected"] == 7600, "AB")


prose_guards()
