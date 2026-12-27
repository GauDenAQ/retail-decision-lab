"""Audit public rows, a pre-outcome rehearsal and a small exhaustive certificate."""
from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from itertools import product
import json
from math import atan, cos, isclose, pi, sin, sqrt
from statistics import mean, median, stdev, quantiles
from layout import ROOT, require, DISCLAIMER

PINNED = {
    "dispatch/evidence/observations.csv": "f365a626ca657dd97f73e74cc9595f5c85073f6903c8eb61604286c2a2baea99",
    "dispatch/evidence/summary.json": "86fa02501a846490ed310d7459f510416ddc14685aee21740ce08a6d27560419",
    "dispatch/evidence/seeds.json": "963ebd3e2ea1dd5b3d617f88846183453a22577144e2885c5b31eaaba9007611",
    "docs/desk/examples/3701-combined.json": "e571680655e133cf552d53413538fc142551e294c28e6e905a8ad5542c674d44",
    "docs/desk/examples/3701-combined-outcomes.json": "5ba11e8343a611167485030f9b3570a35cea8098fabb484812302009736cdbdb",
}
METHODS = dict(protect="Giữ lịch", value="Theo giá trị", incremental="Theo phần tăng",
               density="Theo tỷ suất", rebuild="Lập từ đầu", candidate="Tính phí khi xếp")
SCENES = dict(absence="Vắng người", withdrawals="Chặn liên hệ", contraction="Quỹ còn 75%",
              combined="Kết hợp")
EVENTS = dict(dropped="Bỏ chủ động", changed="Đổi đề xuất", moved="Đổi người",
              withdrawn="Hủy bắt buộc", added="Thêm mới", kept="Giữ nguyên")
FEES = dict(zip(EVENTS, (600, 200, 50, 0, 0, 0)))
CONTROL = tuple(METHODS)[:-1]
WORLD = "0a0edb12fb67788eeabc11394a95f2939a239c1fe9623cdaf662732b1679ff4e"
CONSENT = "25cd4df1bce10a5a52c66bedd01011e1cef70e128c5ef620fd4fe3df0be175f2"


def inputs():
    for path, digest in PINNED.items():
        raw = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == digest, f"Review modified input {path}")
        yield list(DictReader(StringIO(raw.decode()))) if path.endswith("csv") else json.loads(raw)


def near(a, b):
    require(isclose(a, b, rel_tol=1e-12, abs_tol=1e-11), (a, b))


def select(plans):
    ref = max(CONTROL, key=lambda k: plans[k]["score"])
    return ref, ("candidate" if plans["candidate"]["score"] > plans[ref]["score"] else ref)


def fee(counts):
    return sum(counts[name]*price for name, price in FEES.items())


def consent_groups(case):
    """Recreate pre-change consent for the public rehearsal, without reading outcome labels."""
    path = ROOT / "src/retail_lab/world.py"
    require(sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == WORLD, "World source")
    spec = spec_from_file_location("dispatch_word_world", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    n, seed = case["n"], case["recipe"]["seed"]
    require((n, seed, case["recipe"]["scenario"]) == (1000,3701,"combined"), "Case")
    world, _ = module.make_world(n,seed)
    require(sha256(bytes(world["consent"])).hexdigest() == CONSENT, "Initial consent")
    allowed = {int(i) for i,flag in zip(world["id"],world["consent"],strict=True) if flag}
    # The draw is over the whole population, including people who never agreed.
    priority = lambda i: sha256(f"redispatch/withdraw/{seed}/{i}".encode("ascii")).digest()
    draw = sorted(range(n), key=priority)[:n*6//100]
    ids = case["change"]["blocked"]
    require(all(type(i) is int for i in ids) and ids == sorted(draw), "Blocked IDs")
    blocked = set(ids)
    old = {row[0] for row in case["original"]["rows"]}
    require(old <= allowed and len(old) == len(case["original"]["rows"]), "Initial roster")
    counts = dict(blocked=len(blocked), agreed=len(blocked & allowed), never=len(blocked - allowed),
                  cancelled=len(blocked & old), unscheduled=len(blocked - old),
                  unscheduled_agreed=len((blocked - old) & allowed))
    require(counts == dict(blocked=60,agreed=52,never=8,cancelled=16,unscheduled=44,
                           unscheduled_agreed=36), "Consent cross-tab")
    return counts, allowed - blocked


def audit_rehearsal(x, y):
    require(x["recipe"] == {"seed": 3701, "scenario": "combined"} and x["n"] == 1000, "Scope")
    require(x["notice"] == DISCLAIMER and x["change"]["absent"] == [6], "Case identity")
    require(x["budget"] == x["original_budget"] * 80 // 100 and x["penalties"] == [600,200,50],
            "Budget or penalties")
    require(set(x["plans"]) == set(y) == set(METHODS), "Missing rehearsal")
    old = {r[0]:r for r in x["original"]["rows"]}
    split, permitted = consent_groups(x)
    blocked = set(x["change"]["blocked"])
    require(len(old) == x["original"]["contacts"] and len(blocked) == 60, "Old roster")
    samples = {}
    for key, plan in x["plans"].items():
        rows = plan["rows"]
        new = {r[0]:r for r in rows}
        require(len(new) == len(rows) == plan["contacts"] and not (new.keys() & blocked), "Consent")
        require(new.keys() <= permitted, "No initial consent")
        require(plan["changes"]["withdrawn"] == split["cancelled"], "Forced cancellations")
        loads = [0]*len(x["staff"])
        uses = [0]*3
        for i, p, region, c, a, t, gain, reserve in rows:
            require(0 <= i < x["n"] and p in (0,1,2) and c in (0,1,2), "Domain")
            uses[c] += 1
            if c == 0:
                person = x["staff"][a]
                require(person["region"] == region and p in person["skills"], "Skill")
                require(t == (12,16,20)[p], "Minutes")
                loads[a] += t
            else:
                require(a is None and t == 0 and p != 2, "Automatic channel")
        require(plan["usage"] == uses and plan["loads"] == loads, "Headroom")
        require(all(a <= b for a,b in zip(uses, x["capacity"], strict=True)), "Capacity")
        require(all(a <= b["minutes"] for a,b in zip(loads, x["staff"], strict=True)), "Time")
        counts = dict.fromkeys(EVENTS, 0)
        for i in sorted(old.keys() | new.keys()):
            before, after = old.get(i), new.get(i)
            action = ("withdrawn" if i in blocked else "added" if before is None else
                      "dropped" if after is None else "changed" if before[1:4] != after[1:4] else
                      "moved" if before[4] != after[4] else "kept")
            counts[action] += 1
            if key == "candidate":
                samples.setdefault(action, (i, before, after))
        require(counts == plan["changes"] and fee(counts) == plan["friction"], "Change cost")
        require(sum(r[6] for r in rows) == plan["score"] + fee(counts) == plan["gain"], "Plan")
        require(sum(r[7] for r in rows) == plan["reserve"] <= x["budget"], "Budget")
    require(select(x["plans"]) == (x["reference"], x["recommendation"]) == ("rebuild","candidate"),
            "Prior decision")
    for k, a in y.items():
        b = x["plans"][k]
        require(a["spend"] <= b["reserve"] and
                a["gross"]-a["spend"]-b["friction"] == a["realized"], "Realized")
    return samples


def t_tail(t, df=99):
    """Two-sided Student probability via integral of cos(theta) ** (df-1)."""
    def integral(angle):
        result = angle
        for k in range(2, df, 2):
            result = ((k-1)*result + sin(angle)*cos(angle)**(k-1))/k
        return result
    return 1 - integral(atan(abs(t)/sqrt(df))) / integral(pi/2)


def describe(values, target):
    stats = dict(wins=sum(a>0 for a in values), losses=sum(a<0 for a in values),
                 ties=values.count(0), mean=mean(values), n=len(values), median=median(values),
                 p10=quantiles(values, n=10, method="inclusive")[0],
                 lowest=min(values), highest=max(values))
    for k, v in stats.items():
        near(v, target[k])


def audit_cohort(raw, summary, seeds):
    require(len(raw) == summary["rows"] == 2400 and len(set(seeds)) == len(seeds) == 100,
            "Sample size")
    require(3701 not in seeds and summary["notice"] == DISCLAIMER and
            summary["table_sha256"] == next(iter(PINNED.values())), "Independent holdout")
    stats = summary["statistics"]
    groups = defaultdict(dict)
    for row in raw:
        seed, event, k = int(row["seed"]), row["scenario"], row["method"]
        group = groups[seed, event]
        require(seed in seeds and k in METHODS and event in SCENES and k not in group, "Duplicate")
        a = {key: (val if key in ("scenario","method","reference","recommendation","strategy",
                                  "input_hash","rows_hash") else int(val)) for key,val in row.items()}
        require(a["score"] == a["gain"] - fee(a) <= a["bound"] and a["friction"] == fee(a),
                "Planning ledger")
        require(a["realized"] == a["gross"] - a["spend"] - a["friction"], "Outcome ledger")
        pct = dict(absence=100, withdrawals=100, contraction=75, combined=80)[event]
        require(0 <= a["spend"] <= a["reserve"] <= 16500*pct, "Spending limit")
        require(a["calls"] + a["sms"] + a["app"] == a["contacts"] ==
                sum(a[c] for c in ("kept","added","changed","moved")), "Contacts")
        require(a["calls"]<=100 and a["sms"]<=150 and a["app"]<=170, "Channel capacity")
        group[k] = a
    require(len(groups) == summary["scenarios"] == 400, "Pairs")
    pairs = {}
    for index, group in groups.items():
        require(set(group) == set(METHODS), "Missing method")
        ref, recommended = select(group)
        for m in group.values():
            require((m["reference"], m["recommendation"]) == (ref, recommended), "Lookahead")
        require(len({r["input_hash"] for r in group.values()}) == 1, "Unpaired plans")
        a, b = group["candidate"], group[ref]
        diff = {k:a[k]-b[k] for k in ("score","realized","gross","spend","friction")}
        pairs[index] = dict(diff, reference=ref, gap=a["bound"]-a["score"])
    for seed in seeds:
        sizes = {a["contacts"]-a["added"]+a["dropped"]+a["withdrawn"]
                 for case in SCENES for a in groups[seed,case].values()}
        require(len(sizes) == 1, "Different initial schedule sizes")
    for case in SCENES:
        rows = [pairs[s, case] for s in seeds]
        d = stats["scenarios"][case]
        describe([r["score"] for r in rows], d["plan"])
        describe([r["realized"] for r in rows], d["delta"])
        require([s for s,r in zip(seeds, rows) if r["score"]>0>r["realized"]] == d["reversed"],
                "Reversals")
        require(Counter(r["reference"] for r in rows) == d["references"], "Selection frequency")
        near(sum(r["gap"]==0 for r in rows),d["reached"])
        near(max(r["gap"] for r in rows),d["max_gap"])
        near(mean(r["gap"] for r in rows),d["average_gap"])
        near(mean(r["realized"]+r["friction"] for r in rows),d["free"])
        near(mean(r["realized"]-r["friction"] for r in rows),d["double"])
        for k, indicators in d["indicators"].items():
            for name, v in indicators.items():
                near(mean(groups[s,case][k][name] for s in seeds),v)
            if k in CONTROL:
                describe([groups[s,case]["candidate"]["realized"]-groups[s,case][k]["realized"]
                          for s in seeds], d["vs"][k])
    effects = [mean(pairs[s, case]["realized"] for case in SCENES) for s in seeds]
    p = stats["primary"]
    describe(effects,p)
    near(stdev(effects),p["sd"])
    se = stdev(effects)/sqrt(len(effects))
    near(t_tail(mean(effects)/se),p["p_two_sided"])
    lo, hi = p["ci95"]
    near((lo+hi)/2,mean(effects))
    near(t_tail((hi-lo)/(2*se)),.05)
    return pairs, effects


def toy_case():
    source = (ROOT/"dispatch/CONTRACT.md").read_text(encoding="utf-8")
    x = json.loads(source.split("```json")[1].split("```")[0])
    require(x["n"] == 2 and x["prior"] == [[0,0]] and x["capacity"] == [1,1,0], "Toy case")
    choices = x["offers"]
    old, sms, review = choices
    require([r["gain"] for r in choices] == [4800,3100,5000] and x["penalties"] == [600,200,50],
            "Updated training example")
    scores = []
    for a,b in product((None,0,1), (None,2)):
        selected = [choices[i] for i in (a,b) if i is not None]
        if sum(t["channel"]==0 for t in selected)>1 or sum(t["reserve"] for t in selected)>x["budget"]:
            continue
        scores.append(sum(t["gain"] for t in selected)-{None:600,0:0,1:200}[a])
    price = 1900
    upper = price + max(-600,old["gain"]-price,sms["gain"]-200) + max(0,review["gain"]-price)
    require(upper == max(scores) == 7900 and sms["reserve"]+review["reserve"]==3700,
            "Training certificate")
    return choices


def verify():
    raw, summary, seeds, case, outcomes = inputs()
    require(case["code"] == summary["code"], "Code mismatch")
    samples = audit_rehearsal(case, outcomes)
    pairs, effects = audit_cohort(raw, summary, seeds)
    stats = summary["statistics"]
    require(stats["unit"] == "đồng / danh mục 1.000 khách trong 30 ngày", "Unit")
    return case, outcomes, samples, stats, pairs, effects, toy_case()


if __name__ == "__main__":
    c, _, s, _, pairs, _, _ = verify()
    print(DISCLAIMER)
    print("3701 combined", consent_groups(c)[0])
    print(f"{len(pairs)} matched comparisons, {len(s)} rehearsal events, 1 exact example")
