"""Check the public P07 extracts without running a planner or regenerating a shift."""

from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
from statistics import stdev, variance

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
N = 1024
T = Fraction("1.6463444953385555")
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
C = "8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0"
H = "18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5"
B = "538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2"
ZIP = "c9bff1c00cb85abfb3292a761e38689c641dfef3d0396d11595f17351c34de9b"
OLD_H = "a6db2d7df2b83af560deab0921b21e8c2178ab330326171d2da3f2cc15555a4e"
PIN = {
    "manifest": "501074b6ba5c69fd78609b26eef060beee39092f9ebc3b09a9b79ad7d3983d6f",
    "review": "64d8ccef9500cc6c62811b1ac5a47cff37e7168273148b348758268dbaf0d3b8",
    "plan": H,
    "excluded": OLD_H,
}
PACKAGE = "reports/appointment/"
TRIAL = PACKAGE + "trial/"
METHOD = "research/appointment_trial/"
QA = "quality/appointment_review/"
SOURCES = {
    "summary": TRIAL + "summary.json",
    "plan": TRIAL + "plan.json",
    "manifest": TRIAL + "manifest.json",
    "rows": TRIAL + "observations.csv",
    "review": TRIAL + "independent.json",
    "incident": PACKAGE + "incident/README.md",
    "excluded": PACKAGE + "incident/PLAN.json",
    "protocol": METHOD + "PROTOCOL.md",
    "schema": METHOD + "README.md",
    "diagnostic": METHOD + "diagnostic.json",
    "statistics": METHOD + "statistics.py",
    "solver": METHOD + "solver.py",
    "audit": QA + "README.md",
    "ledger": QA + "replay.py",
    "guide": QA + "solver_log.py",
    "layout": "reports/dispatch/word/layout.py",
    "arithmetic": PACKAGE + "word/evidence.py",
    "checks": PACKAGE + "word/checks.py",
    "narrative": PACKAGE + "word/content.py",
    "build": PACKAGE + "word/build.py",
}
POLICIES = {"R30": (30, 14000), "candidate": (30, 14000), "R0": (30, 0), "R60": (60, 14000)}
METHODS = ("reference", "candidate", "p07", "baseline")
FIELDS = ("index seed policy selected delay fee cohort score cancelled delayed bad utility "
          "ref_score ref_cancelled ref_delayed ref_bad ref_utility d_score d_bad d_utility "
          "timeout notice").split()
METRICS = ("d_score", "d_utility", "d_bad")
VALUES = ("score", "cancelled", "delayed", "bad", "utility")


def require(value, label):
    if not value:
        raise ValueError("Sai bằng chứng P07 • " + label)


def read(name):
    return (ROOT / SOURCES[name]).read_bytes().replace(b"\r\n", b"\n")


def fingerprint():
    return {path: sha256(read(k)).hexdigest() for k, path in SOURCES.items()}


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(data.encode("utf-8")).hexdigest()


def verify_header():
    for name, expected in PIN.items():
        require(sha256(read(name)).hexdigest() == expected, name)
    reg, summary, independent = [
        json.loads(read(name)) for name in ("manifest", "summary", "review")
    ]
    for x in (reg, summary, independent):
        require(x["schema"] == "p07-appointments/2" and x["notice"] == NOTICE and
                (x["code_sha256"], x["plan_sha256"], x["seal"], x["count"]) == (C, H, B, N),
                "định danh các tệp trích")
    for key, item in summary.items():
        require(digest(item) == digest(independent[key]), "đọc chéo " + key)
    require(independent["verified"] is True and independent["unit"] == "đồng mô phỏng / ca",
            "phạm vi kiểm")
    require(sha256(read("rows")).hexdigest() == reg["files"]["observations.csv"] and
            sha256(read("summary")).hexdigest() == reg["files"]["summary.json"] and
            reg["files"]["plan.json"] == H, "tệp dẫn xuất")
    require(set(reg["files"]) == ({"plan.json", "observations.csv", "summary.json"} |
                                 {f"records/{i:04d}.json" for i in range(N)}),
            "danh sách bản ghi")
    require(digest(reg["sources"]) == C, "dấu C trên danh mục khai báo")
    for key, filename in SOURCES.items():
        if filename.startswith(METHOD):
            require(sha256(read(key)).hexdigest() == reg["sources"][filename], filename)
    plan, old = [json.loads(read(key)) for key in ("plan", "excluded")]
    for seeds in (plan, old):
        require(type(seeds) is list and len(seeds) == len(set(seeds)) == N and
                all(type(v) is int and 10**6 <= v < 2**31 for v in seeds), "kế hoạch")
    require(set(plan).isdisjoint(old), "giao với lô dừng")
    return reg, summary, independent, plan


def parse_rows(data, plan):
    reader = csv.DictReader(StringIO(data.decode("utf-8"), newline=""))
    require(reader.fieldnames == FIELDS, "tiêu đề CSV")
    groups = {p: [] for p in POLICIES}
    for number, fields in enumerate(reader):
        i, slot = divmod(number, len(POLICIES))
        label = f"dòng {number + 2}"
        r = {}
        require(None not in fields and None not in fields.values(), label)
        for name, v in fields.items():
            if name in ("notice", "policy", "selected"):
                r[name] = v
            else:
                r[name] = int(v)
                require(str(r[name]) == v, label + " kiểu " + name)
        name = tuple(POLICIES)[slot]
        require(i < N and r["index"] == i and r["seed"] == plan[i] and
                r["notice"] == NOTICE and r["policy"] == name and
                (r["delay"], r["fee"]) == POLICIES[name] and r["timeout"] in (0, 1) and
                r["selected"] in METHODS and 0 <= r["cohort"] <= 144 and
                (name != "candidate" or r["selected"] == name), label + " nhận diện")
        for prefix in ("", "ref_"):
            bad = r[prefix+"bad"]
            require(0 <= r[prefix+"cancelled"] <= bad <= r["cohort"] and
                    bad == r[prefix+"delayed"] + r[prefix+"cancelled"] and
                    r[prefix+"utility"] == r[prefix+"score"] - r["fee"] * bad,
                    label + " hủy, trễ, điểm")
        for field in ("score", "utility", "bad"):
            require(r["d_"+field] == r[field] - r["ref_"+field], label + " hiệu " + field)
        groups[name].append(r)
    require(all(len(v) == N for v in groups.values()), "thiếu cặp")
    for i in range(N):
        a, b, c, d = [group[i] for group in groups.values()]
        for k in ("seed", "timeout", "cohort", "ref_score", "ref_cancelled"):
            require(len({r[k] for r in (a,b,c,d)}) == 1, f"ca {i} • {k}")
        require(a["ref_delayed"] == b["ref_delayed"] == c["ref_delayed"] >= d["ref_delayed"],
                f"ca {i} • quan hệ ngưỡng")
        # When two policies picked the same schedule, they must have the same S
        # and cancellations, even when h or c changes.
        routes = {m: [] for m in METHODS}
        for r in (a,b,c,d):
            routes["reference"].append((r["delay"],r["ref_score"],r["ref_cancelled"],r["ref_delayed"]))
            routes[r["selected"]].append((r["delay"],r["score"],r["cancelled"],r["delayed"]))
        for points in routes.values():
            for h, score, cancel, late in points:
                for h2, score2, cancel2, late2 in points:
                    require(score == score2 and cancel == cancel2 and (h > h2 or late >= late2),
                            f"ca {i} • lịch chốt không khớp")
    return groups


def close(actual, expected, field):
    if isinstance(expected, float):
        ok = type(actual) is float and math.isclose(actual, expected, abs_tol=1e-14, rel_tol=5e-15)
    else:
        ok = type(actual) is type(expected) and actual == expected
    require(ok, "thống kê " + field)


def check_summary(group, source, name):
    frequency = Counter(r["selected"] for r in group)
    require(source["n"] == N and (source["delay"], source["fee"]) == POLICIES[name] and
            source["selected"] == {k: frequency[k] for k in METHODS} and
            source["selected_rate"] == {k: frequency[k]/N for k in METHODS},
            name + " lịch chọn")
    for field in METRICS:
        values = [r[field] for r in group]
        s = source[field]
        lowest = min(values)
        highest = max(values)
        better = -1 if field == "d_bad" else 1
        expected = dict(
            min=lowest, max=highest, sum=sum(values), mean=sum(values)/N, sd=stdev(values),
            min_seed=group[values.index(lowest)]["seed"],
            max_seed=group[values.index(highest)]["seed"],
            wins=sum(v * better > 0 for v in values), ties=values.count(0),
            losses=sum(v * better < 0 for v in values),
        )
        for key, result in expected.items():
            close(s[key], result, name + " " + field + "." + key)
    for prefix, label in (("", "chosen"), ("ref_", "reference")):
        v = source[label]
        for field in VALUES:
            total = sum(r[prefix+field] for r in group)
            close(v["totals"][field], total, name+" "+prefix+field)
            close(v["means"][field], total/N, name+" "+prefix+field+" bình quân")
        denominator = sum(r["cohort"] for r in group)
        rates = [Fraction(r[prefix+"bad"],r["cohort"]) for r in group if r["cohort"]]
        require(v["cohort"] == denominator and v["shifts_with_bookings"] == len(rates) == N,
                name + " số hẹn")
        close(v["mean_bad_rate"], float(sum(rates)/len(rates)), name+" trung bình các tỷ lệ")
        close(v["pooled_bad_rate"], v["totals"]["bad"]/denominator, name+" tỷ lệ gộp")
    for field, score in (("gain_but_more_bad", "d_utility"), ("score_up_but_more_bad", "d_score")):
        close(source[field],sum(r[score]>0 and r["d_bad"]>0 for r in group),name+" "+field)


def gate(groups, primary):
    a = groups["R30"]
    require(len(a)==N and primary["policy"] == "R30" and primary["reference"] == "reference" and
            primary["confidence"] == 0.95 and primary["df"] == N-1 and
            primary["critical"] == float(T), "ngưỡng cố định")
    passed = {}
    for metric, sign, bound in (("utility",1,"lower_utility"), ("bad",-1,"upper_bad")):
        x = [Fraction(sign*r["d_"+metric]) for r in a]
        avg = sum(x) / N
        se2 = variance(x) / N
        # Change the sign of the appointment endpoint before comparing with zero.
        # Keep both the first-moment sign and the exact squared inequality.
        margin = avg**2 - T**2 * se2
        yes = (avg > 0 and margin > 0) if metric == "utility" else (avg >= 0 and margin >= 0)
        rounded = sign * (float(avg) - math.sqrt(float(T**2 * se2)))
        close(primary[bound], rounded, bound)
        require(primary["degenerate_"+metric] is (se2 == 0) and
                primary[metric+"_ok"] is yes, "dấu cận "+metric)
        passed[metric] = yes
    require(primary["promising"] is all(passed.values()), "kết luận đồng thời")


def verify_extras(summary, independent, rows, registry):
    v = independent["audited"]
    require(v == dict(shifts=N, jobs=N*144, method_ledgers=N*4, method_items=N*4*144,
                      selections=N*3, rows=N*4, regions=N*4, status4_regions=1),
            "độ phủ sổ")
    only, = independent["status4"]
    require(only == dict(index=528, region=0, nodes=160, columns=63, chosen=17,
                         source="mip", max_error=0.0) and
            [r["index"] for r in rows if r["timeout"]] == [only["index"]],
            "giới hạn theo ca")
    resources = summary["resources"]
    timing = resources["stages_ns"]
    require(resources["limits"] == dict(any=1, p07=0, lp=0, mip=1) and
            set(timing) == {s+"_ns" for s in ("prepare","solve","choose","rebuild","score",
                                              "audit","plan_cpu","grade_cpu")} and
            all(type(v) is int and v>0 for v in timing.values()) and
            resources["elapsed_ns"] == sum(v for k,v in timing.items() if "cpu" not in k) and
            resources["cpu_ns"] == timing["plan_cpu_ns"] + timing["grade_cpu_ns"] and
            0 < resources["max_shift_ns"] <= resources["elapsed_ns"] and
            resources["process_peak_bytes"] > 0,
            "kế toán thời gian")
    env = registry["environment"]
    require(env["solver_threads"] == 1 and all(x[1]==1 for x in env["pools"]) and
            env["versions"]["scipy"] == "1.15.3" and env["system"] == "Windows",
            "máy ghi nhận")
    diag = json.loads(read("diagnostic"))
    proposal = diag["frozen"]["solver"]["regions"][1]
    require(digest(diag["frozen"]) == diag["commitment"] and diag["frozen"]["seed"] == 220950
            and proposal["region"] == 1 and proposal["status"] == 4 and proposal["nodes"] == 160
            and proposal["source"] == "mip" and len(proposal["x"]) == 42
            and len(proposal["chosen"]) == sum(round(x) for x in proposal["x"]) == 14
            and max(abs(x-round(x)) for x in proposal["x"])<=1e-6,
            "chẩn đoán 220950")


def example():
    # Illustrate the two different clocks. No active reassignment or takeover.
    rows = []
    for start, end in ((180,210),(181,201),(None,None)):
        value = 100000
        score = -6000 - 8000 if start is None else value - (value*2//5 if end>205 else 0)
        bad = int(start is None or start>150+30)
        rows.append((start,end,score,bad,score-14000*bad))
    require([r[-1] for r in rows] == [60000,86000,-28000], "ví dụ hai đồng hồ")
    return rows


def sign(x):
    return int(x>0) - int(x<0)


def assemble():
    registry, summary, review, plan = verify_header()
    groups = parse_rows(read("rows"), plan)
    for key, sample in groups.items():
        check_summary(sample, summary["policies"][key], key)
    gate(groups, summary["primary"])
    verify_extras(summary, review, groups["R30"], registry)
    return registry, summary, review, groups


REG, SUMMARY, REVIEW, SAMPLES = assemble()
GATE = SUMMARY["primary"]
ALL = SUMMARY["policies"]
MAIN = ALL["R30"]
A = SAMPLES["R30"]
MATRIX = Counter((sign(r["d_utility"]),sign(r["d_bad"])) for r in A)
TAIL = Counter(r["d_bad"] for r in A)
EXAMPLE = example()

if __name__ == "__main__":
    print(NOTICE)
    print("Ca",len(A),"• dòng",sum(map(len,SAMPLES.values())),"• bốn cặp đã đối chiếu.")
    print("R30", GATE["lower_utility"], GATE["upper_bad"], GATE["promising"])
    print("Tăng U và tăng N", MATRIX[1,1])
