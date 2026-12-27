"""Recompute the portfolio numbers from saved data, without loading a solver."""
from collections import Counter
from csv import DictReader
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from math import comb, isclose
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PATHS = {
    "index": "publication/evidence/index.json",
    "record": "reports/extended/P13.json",
    "atmcode": "projects/P13/model.py",
    "incident": "reports/appointment/incident/README.md",
    "exclude": "reports/appointment/incident/PLAN.json",
    "protocol": "research/appointment_trial/PROTOCOL.md",
    "plan": "reports/appointment/trial/plan.json",
    "manifest": "reports/appointment/trial/manifest.json",
    "summary": "reports/appointment/trial/summary.json",
    "check": "reports/appointment/trial/independent.json",
    "shifts": "reports/appointment/trial/observations.csv",
    "scalerule": "research/scale_trial/PROTOCOL.md",
    "scale": "reports/scale_study/scale-10m.json",
    "claims": "quality/scale_claims/extended_claims.json",
    "rows": "quality/scale_claims/extended_cases.csv",
    "scalecheck": "reports/scale_study/10m-independent.json",
    "atm": "docs/refill/data/catalog.js",
    "pilot": "research/contingent_refill/PILOT.md",
    "pilotcheck": "quality/contingent_review/README.md",
    **{f"p{i:02}": f"docs/refill/data/p{i:02}.js" for i in range(1, 33)},
}


def verify(value, why):
    if not value:
        raise ValueError(why)


def read():
    contents, hashes = {}, {}
    for key, name in PATHS.items():
        raw = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = sha256(raw).hexdigest()
        if name.endswith(".json"):
            contents[key] = json.loads(raw)
        elif name.endswith(".csv"):
            contents[key] = list(DictReader(StringIO(raw.decode())))
        elif name.endswith(".js"):
            prefix, suffix = ("window.AtmCatalog = ", ";\n") if key == "atm" else ("window.AtmLoad(", ");\n")
            text = raw.decode()
            verify(text.startswith(prefix) and text.endswith(suffix), key)
            contents[key] = json.loads(text[len(prefix):-len(suffix)])
        else:
            contents[key] = raw.decode()
    return contents, hashes


def portfolio(d):
    index = d["index"]
    items = index["projects"]
    verify(index["notice"] == NOTICE and [v["project"] for v in items]
           == [f"P{i:02}" for i in range(1, 17)], "P01–P16")
    signs = [Counter(), Counter(), Counter()]
    pairs = choices = 0
    deltas = {}
    for item in items:
        name = item["project"]
        verify(item["technical"] == "PASS" and item["validation"] == "INDEPENDENT_PASS"
               and item["violations"] == 0, name)
        runs = item["runs"]
        verify([x["seed"] for x in runs] == item["seeds"]
               and len(set(item["seeds"])) == item["pairs"] == len(runs)
               and all(x["violations"] == 0 for x in runs), name)
        scores = [v["scores"] for v in runs]
        pairs += len(scores)
        choices += sum(map(len, scores))
        methods = set(item["means"]) - {"solve"}
        verify(all(set(v) == methods | {"solve"} for v in scores), name)
        avg = {m: mean(x[m] for x in scores) for m in item["means"]}
        best = max(avg[m] for m in methods)
        diffs = [avg["solve"] - avg["baseline"], avg["solve"] - best,
                 mean(x["solve"] - max(x[m] for m in methods) for x in scores)]
        verify(isclose(best, item["comparator_mean"], abs_tol=1e-8)
               and isclose(diffs[1], item["delta"], abs_tol=1e-8)
               and isclose(diffs[0], item["delta_baseline"], abs_tol=1e-8), name)
        deltas[name] = diffs
        for counts, value in zip(signs, diffs):
            counts[1 if value > 1e-8 else -1 if value < -1e-8 else 0] += 1
    totals = [[row[s] for s in (1, 0, -1)] for row in signs]
    verify(totals == [[15, 0, 1], [11, 2, 3], [10, 3, 3]] and (pairs, choices) == (100, 335),
           "Số đề tài theo đối chứng")
    atm = items[12]
    verify(d["record"]["seeds"] == atm["seeds"] and
           [{m: v["kpi"] for m, v in row["methods"].items()} for row in d["record"]["runs"]]
           == [row["scores"] for row in atm["runs"]], "P13 sổ gốc")
    verify(all(v["scores"]["baseline"] < v["scores"]["solve"] < v["scores"]["buffered"]
               for v in atm["runs"]), "P13")
    cost = [-mean(x["scores"][method] for x in atm["runs"])
            for method in ("baseline", "solve", "buffered")]
    verify(cost == [55268.6, 50885.2, 49062.4] and deltas["P14"][2] == 0
           and isclose(deltas["P14"][1], 0.8, abs_tol=1e-8)
           and items[13]["unit"] == "khách / ngày"
           and [len(v["seeds"]) for v in items] == [10] * 4 + [5] * 12, "P13/P14")
    return dict(signs=totals, pairs=pairs, choices=choices, cost=cost,
                diffs=[round(x, 1) for x in deltas["P13"]], seeds=atm["seeds"])


def appointments(d, hashes):
    trial, independent, plan = d["summary"], d["check"], d["plan"]
    verify(trial["count"] == 1024 and trial["notice"] == NOTICE and independent["verified"]
           and all(independent[k] == v for k, v in trial.items()), "P07 kiểm độc lập")
    verify("330 bản ghi" in d["incident"] and "**0** bản ghi chấm điểm" in d["incident"]
           and len(d["exclude"]) == len(set(d["exclude"])) == 1024 and len(set(plan)) == 1024
           and len(plan) == 1024 and not (set(plan) & set(d["exclude"])), "P07 hai đợt")
    verify(all(trial[k] == d["manifest"][k] for k in ("code_sha256", "plan_sha256", "seal"))
           and hashes[PATHS["plan"]] == trial["plan_sha256"], "P07 dấu kế hoạch")
    rows = d["shifts"]
    verify(len(rows) == 4096, "P07 số dòng")
    series, seen = [], set()
    for row in rows:
        i = int(row["index"])
        rule = row["policy"]
        verify(0 <= i < 1024 and (i, rule) not in seen and int(row["seed"]) == plan[i]
               and rule in trial["policies"] and row["notice"] == NOTICE, "P07 dòng")
        seen.add((i, rule))
        values = {k: int(v) for k, v in row.items() if k not in ("policy", "selected", "notice")}
        verify(values["fee"] == trial["policies"][rule]["fee"]
               and values["delay"] == trial["policies"][rule]["delay"], "P07 h, c")
        for pre in ("", "ref_"):
            bad = values[pre + "cancelled"] + values[pre + "delayed"]
            verify(0 <= bad == values[pre + "bad"] <= values["cohort"]
                   and values[pre + "utility"] == values[pre + "score"] - values["fee"] * bad,
                   "P07 tính lại điểm")
        for metric in ("bad", "score", "utility"):
            verify(values["d_" + metric] == values[metric] - values["ref_" + metric],
                   "P07 hiệu cùng ca")
        if rule == "R30":
            series.append(values)
    primary, outcomes = trial["primary"], trial["policies"]["R30"]
    verify(primary["critical"] == 1.6463444953385555 and primary["promising"]
           and primary["policy"] == "R30" and len(series) == 1024 and outcomes["fee"] == 14000
           and outcomes["delay"] == 30, "Điều kiện chính R30")
    diffs = [v["d_utility"] for v in series]
    extra = [v["d_bad"] for v in series]
    lo = mean(diffs) - primary["critical"] * stdev(diffs) / 32
    hi = mean(extra) + primary["critical"] * stdev(extra) / 32
    verify(lo > 0 >= hi and isclose(lo, primary["lower_utility"], abs_tol=1e-9)
           and isclose(hi, primary["upper_bad"], abs_tol=1e-9), "Hai cận một phía")
    bad_totals = [sum(v[k] for v in series) for k in ("cohort", "ref_bad", "bad")]
    groups = Counter((y > 0) - (y < 0) for x, y in zip(diffs, extra) if x > 0)
    counts = [groups[k] for k in (-1, 0, 1)]
    verify(counts == [218, 41, 54] and bad_totals == [66070, 26442, 26221]
           and diffs.count(0) == 546 and sum(x < 0 for x in diffs) == 165
           and sum(v["d_score"] > 0 and v["d_bad"] > 0 for v in series) == 71,
           "P07 ca tăng điểm nhưng hẹn xấu hơn")
    case = max((r for r in series if r["d_utility"] > 0), key=lambda x: (x["d_bad"], -x["index"]))
    verify([case[k] for k in ("index", "d_bad", "d_score", "d_utility")] == [824, 4, 102153, 46153]
           and case["cancelled"] == case["ref_cancelled"] and case["delayed"] - case["ref_delayed"] == 4
           and [x["index"] for x in independent["status4"]] == [528],
           "P07 ví dụ sau chấm")
    return dict(n=len(series), totals=bad_totals, bad=mean(extra), gain=mean(diffs), lo=lo, hi=hi,
                chart=counts, better=sum(counts), example=case)


def scale(d):
    saved, check, claims = d["scale"], d["scalecheck"], d["claims"]
    verify(saved["disclaimer"] == check["disclaimer"] == NOTICE and check["verified"]
           and saved["primary"] == check["primary"] == claims["primary"]
           and saved["registration"] == claims["registration"]
           and saved["head"] == claims["head"], "P01 xác nhận")
    waves = {"100k": (100000, 30), "1m": (1000000, 3), "10m": (10000000, 1)}
    verify(len(saved["cases"]) == len(check["cases"]) == len(d["rows"]) == 34, "P01 số ca")
    stages = []
    for key, (size, n) in waves.items():
        group = [row for row in d["rows"] if row["stage"] == key]
        sample = [row for row in saved["cases"] if row["stage"] == key]
        independent = [row for row in check["cases"] if row["stage"] == key]
        verify(len(group) == len(sample) == len(independent) == n, "P01 cỡ mẫu")
        gain_rates, gap_rates, hits = [], [], 0
        for i, (row, data, reviewed) in enumerate(zip(group, sample, independent)):
            m = data["metrics"]
            verify(data["index"] == reviewed["index"] == i == int(row["position"]) - 1
                   and data["n"] == reviewed["n"] == int(row["n"]) == size
                   and data["required_limit_violations"] == 0 and row["disclaimer"] == NOTICE,
                   "P01 ghép mẫu")
            lower, upper = m["lower"], m["upper"]
            l0, l1 = lower["v0"], lower["pooled"]
            g0, g1 = upper["v0"] - l0, upper["nested"] - l1
            hit = g0 > 0 and 5 * g1 <= 4 * g0 and l1 >= l0
            verify(g0 == m["g0"] == reviewed["g0"] == int(row["G0_vnd"])
                   and g1 == m["g1"] == reviewed["g1"] == int(row["G1_vnd"])
                   and hit == m["hit"] == reviewed["hit"] == bool(int(row["hit"]))
                   and l1 - l0 == int(row["lower_gain_vnd"])
                   and upper["v0"] - upper["nested"] == int(row["upper_drop_vnd"]),
                   "P01 chênh và cận")
            gain_rates.append(100 * (l1 - l0) / l0)
            gap_rates.append(100 * (g0 - g1) / g0)
            hits += hit
        stages.append(dict(n=n, size=size, gain=mean(gain_rates), gap=mean(gap_rates), hits=hits))
    p = Fraction(comb(2**61, 30), comb(2**62, 30))
    verify(stages[0]["hits"] == saved["primary"]["hits"] == 30
           and float(p) == saved["primary"]["p_value"], "P01 ngưỡng")
    blocks = data["blocks"]
    excess = data["over_prefix_blocks"]
    gap = lower["free"] - l1
    max_overrun = -data["min_signed_prefix_margin"]["free"][3]
    verify([l1 - l0, g0, g1, gap] == [905026, 989519, 58577, 9346]
           and blocks == 1000 and excess == {"free": 392, "pooled": 0, "v0": 0}
           and max_overrun == int(row["free_max_cash_vnd"]) == 6624350
           and sum(data["gap_saved_vnd_steps"]) == g0 - g1
           and m["prefix"]["winner"] == "pooled" and m["final"]["winner"] == "free", "P01 10m")
    return dict(stages=stages, l0=l0, l1=l1, u0=upper["v0"], u1=upper["nested"], g0=g0, g1=g1,
                gain=gap, excess=max_overrun, chart=[blocks - excess["free"], excess["free"]],
                charged=data["resources"]["charged_s"], peak=data["resources"]["checked"]["peak_mib"],
                p=float(p))


def refill(d):
    cat = d["atm"]
    methods = ["p180-w75-c0-s0", "p180-w75-c1-s1", "joint-180-150"]
    verify(cat["notice"] == NOTICE and len(cat["methods"]) == 23
           and (cat["periods"], cat["days"], cat["machines"], cat["visits"]) == (32, 14, 180, 604),
           "P13 kỳ phát triển")
    totals, low = [], 0
    for scene in ("base", "reversal", "shift"):
        hist = Counter()
        for i in range(1, 33):
            period = d[f"p{i:02}"]
            verify(period["position"] == i and period["hash"] == cat["hash"] and period["notice"] == NOTICE,
                   "P13 nhận dạng kỳ")
            data = period["scenes"][scene]
            demand = sum(map(sum, data["demand"]))
            verify(set(data["methods"]) == set(cat["methods"]), "P13 thiếu phương án")
            for name, record in data["methods"].items():
                score = record["score"]
                met = 50 * score["served_bundles"] >= 49 * demand
                verify(met == score["met"] and score["demand_bundles"] == demand, "P13 ngưỡng 98%")
                hist[name] += int(met)
                if scene == "reversal" and met and name == methods[1]:
                    low += score["below90"] > 0
        verify(all(hist[m] == cat["summary"][scene][m]["attained"] for m in cat["methods"]),
               "P13 tổng số kỳ")
        totals.append([hist[m] for m in methods])
    verify(totals == [[20, 26, 29], [20, 23, 12], [32, 32, 32]] and low == 23
           and not any(min(cat["summary"][s][m]["attained"] for s in cat["scenes"]) >= 29
                       for m in cat["methods"]), "P13 kết luận")
    period = d["p01"]
    data = period["scenes"]["reversal"]
    card = data["methods"][methods[1]]
    visits = period["schedules"][card["schedule"]]
    targets = {(i, day): goal for i, day, goal in visits}
    verify(card["schedule"] == 56 and len(targets) == len(visits) == 604, "P13 lịch")
    demand = served = below = 0
    ledger = []
    for i, needs in enumerate(data["demand"]):
        start = period["initial"][i]
        given = 0
        for day, requested in enumerate(needs):
            available = max(start, targets.get((i, day), 0))
            delivered = min(available, requested)
            given += delivered
            if i == 65:
                ledger.append([day, start, available - start, requested, delivered, available - delivered])
            start = available - delivered
        below += 10 * given < 9 * sum(needs)
        served += given
        demand += sum(needs)
    machine = [sum(row[k] for row in ledger) for k in (3, 4)]
    verify((demand, served, below, machine) == (11683, 11453, 5, [77, 57])
           and ledger[-2:] == [[12, 2, 0, 15, 2, 0], [13, 0, 0, 7, 0, 0]], "P13 máy 65")
    return dict(attained=totals, methods=methods, low=low, ledger=ledger, network=[demand, served],
                machine=machine, below=below)


def output():
    data, hashes = read()
    return dict(notice=NOTICE, paths=PATHS, normalized_sha256_lf=hashes, portfolio=portfolio(data),
                appointments=appointments(data, hashes), scale=scale(data), atm=refill(data))


if __name__ == "__main__":
    result = output()
    if sys.argv[1:] == ["--json"]:
        sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf8"))
    else:
        print(NOTICE)
        print("Đã tính lại danh mục gốc, lịch giữ hẹn, thử tải liên hệ và kỳ tiếp quỹ.")
