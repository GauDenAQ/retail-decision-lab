"""Reconcile the published P01 tables with the delivery and diagnostics, without solving."""

from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import product
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ARCHIVE = "e563d8471ba9454c662ef2681b544021d218913e47f7249ff4388b77919c57fb"
DELIVERY = "abadc411bbc13c654f6dfeed64e2ef51fc13e47fb17cf98e60aa65e2df0a24a0"
DATA = "reports/scale_study/"
QA = "quality/scale_claims/"
STAGES = ("100k", "1m", "10m")
SIZES = (100_000, 1_000_000, 10_000_000)
COUNT = dict(zip(STAGES, (30, 3, 1)))
LABELS = ("100.000", "1 triệu", "10 triệu")
PLANS = ("v0", "pooled", "free")
LIMIT = 2**62
MILLION = 10**6
SOURCES = {
    "delivery": DATA + "scale-10m.json",
    "status": DATA + "10m-status.json",
    "review": DATA + "10m-independent.json",
    "stats": QA + "extended_claims.json",
    "rows": QA + "extended_cases.csv",
    "protocol": "research/scale_trial/PROTOCOL.md",
    "method": "research/stream_bound/PROTOCOL.md",
    "input": "projects/P01/stream.py",
    "channel": "projects/P01/simulation.py",
    "schema": "research/stream_bound/SCHEMA.md",
    "trial": "research/scale_trial/kernel.py",
    "audit": QA + "report.py",
    "linux": "quality/scale_portability/linux-cases.json",
    "windows": "quality/scale_equivalence/windows-report.json",
    "layout": "reports/dispatch/word/layout.py",
    "verify": DATA + "word/evidence.py",
    "narrative": DATA + "word/content.py",
    "render": DATA + "word/build.py",
}


def require(ok, field):
    if not ok:
        raise ValueError("Sai bằng chứng P01 tại " + field)


def read(key):
    return (ROOT / SOURCES[key]).read_bytes().replace(b"\r\n", b"\n")


def fingerprint():
    return {path:sha256(read(k)).hexdigest() for k, path in SOURCES.items()}


def tail(k):
    # Upper tail of a sample without replacement, at the null boundary.
    m = LIMIT // 2
    terms = [math.comb(m, j)*math.comb(m, 30-j) for j in range(k, 31)]
    return sum(terms), math.comb(LIMIT, 30)


def p_value(k):
    top, bottom = tail(k)
    return top/bottom


def example():
    # Each proposal belongs to a different client. Units: thousand VND.
    table = (("A", 1, 10, 14), ("B", 1, 10, 13), ("C", 2, 10, 5), ("D", 2, 10, 4))
    feasible = {"P": [], "F": []}
    for bits in product([False, True], repeat=len(table)):
        choices = [r for r, x in zip(table, bits) if x]
        row = (sum(r[3] for r in choices), "".join(r[0] for r in choices))
        if sum(r[2] for r in choices) <= 20:
            feasible["F"].append(row)
            if sum(r[2] for r in choices if r[1] == 1) <= 10:
                feasible["P"].append(row)
    result = {}
    for key, tariffs in (("P", (13,4)), ("F", (5,5))):
        best, names = max(feasible[key])
        extra = [max(0, v-tariffs[b-1]) for _,b,_,v in table]
        require(best == sum(extra)+sum(tariffs), "giá trong bài tính tay " + key)
        result[key] = dict(score=best, chosen=names, prices=list(tariffs), residual=extra)
    return result


def numeric(field, value):
    if field in ("stage", "prefix_choice", "final_choice", "disclaimer"):
        return value
    try:
        return int(value)
    except ValueError:
        x = float(value)
        require(math.isfinite(x), field)
        return x


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-14, abs_tol=1e-10)


def check_unrounded(rows, expected, key):
    """Enclose the percentage before either direction of rounding is applied."""
    def total(name):
        return sum(r[name] for r in rows)

    v0 = total("v0_ticks")
    n0 = total("v0_contacts")
    delta = total("pooled_ticks") - v0
    endpoints = (delta - n0, delta + total("pooled_contacts"))
    for i, part in enumerate(("low", "high")):
        x = Fraction(100 * endpoints[i], v0 + n0 if i==0 else v0)
        round_out = math.floor if i==0 else math.ceil
        require(expected["model_delta_"+part+"_ticks"]==endpoints[i] and
                expected["model_delta_"+part+"_pct"]==round_out(x*10**9)/10**9,
                key+" cận "+part)


def check_record(row, case, control, cfg):
    key = row["stage"] + "/" + str(row["position"])
    require(row["disclaimer"] == NOTICE and row["position"]==1+case["index"]
            and row["n"]==case["n"]==cfg["n"]
            and row["blocks"]==case["blocks"]==cfg["n"]//10000, key)
    m, r = case["metrics"], case["resources"]
    for name in ("edges", "g0", "g1", "hit", "stopped", "prefix", "final", "free_blocks"):
        require(control[name]==m[name], key+" review "+name)
    lower, upper = m["lower"], m["upper"]
    require([row[c] for c in ("L0_vnd","Lpooled_vnd","Lfree_vnd","U0_vnd","Unested_vnd","Ushared_vnd")]
            == [*[lower[n] for n in PLANS], upper["v0"],upper["nested"],upper["shared"]], key+" bounds")
    g = upper["v0"] - lower["v0"]
    h = upper["nested"] - lower["pooled"]
    gain = lower["pooled"]-lower["v0"]
    drop = upper["v0"]-upper["nested"]
    require(g==m["g0"]==row["G0_vnd"] and h==m["g1"]==row["G1_vnd"] and
            g>0 and h>=0 and row["hit"]==int(5*h<=4*g and gain>=0)==int(m["hit"]) and
            row["lower_gain_vnd"]==gain and row["upper_drop_vnd"]==drop and
            g-h==gain+drop==sum(case["gap_saved_vnd_steps"])==row["gap_reduction_vnd"] and
            close(row["gap_reduction_pct"], 100*(g-h)/g) and
            close(row["lower_gain_pct"], 100*gain/lower["v0"]), key+" raw")
    for name in PLANS:
        require(row[name+"_ticks"]//MILLION==lower[name] and
                row[name+"_cash_vnd"]==row["n"]*2500-m["slack"][name][3] and
                row[name+"_contacts"]==43*row["n"]//100-sum(m["slack"][name][:3]) and
                row[name+"_min_cash_margin_vnd"]==case["min_signed_prefix_margin"][name][3] and
                row[name+"_code2"]==m["search_codes"][name][2] and
                row[name+"_code1"]==m["search_codes"][name][1]==0, key+" "+name)
    check_unrounded([row], row, key)
    require(row["edges"]==m["edges"] and
            row["required_violations"]==case["required_limit_violations"]==0 and
            row["free_over_blocks"]==m["free_blocks"]==case["over_prefix_blocks"]["free"] and
            row["free_max_cash_vnd"]==m["free_max"][3] and row["free_over_channel_events"]==0,
            key+" prefix")
    for domain in ("prefix","final"):
        u = min(upper.values()) if domain=="prefix" else min(upper["v0"],upper["shared"])
        options = PLANS if domain=="final" or m["free_blocks"]==0 else PLANS[:2]
        winner = max(options, key=lambda n: row[n+"_ticks"])
        x = m[domain]
        require(x["winner"]==row[domain+"_choice"]==winner and
                x["upper_vnd"]==row[domain+"_U_vnd"]==u and
                x["lower_vnd"]==row[domain+"_L_vnd"]==lower[winner] and
                x["gap_vnd"]==row[domain+"_gap_vnd"]==u-lower[winner]>=0 and
                close(row[domain+"_gap_pct"],100*x["gap_vnd"]/lower[winner]), key+" "+domain)
    require([row["cost_of_prefix_low_vnd"],row["cost_of_prefix_high_vnd"]]==m["loss"]==
            [max(0,row["final_L_vnd"]-row["prefix_U_vnd"]), row["final_U_vnd"]-row["prefix_L_vnd"]],
            key+" relaxation")
    require(close(row["seconds_charged"],row["seconds_done"]+row["seconds_recheck"]) and
            row["seconds_charged"]==r["charged_s"]<=cfg["seconds"] and
            row["seconds_done"]==r["done"]["elapsed_s"] and
            row["seconds_recheck"]==r["checked"]["recheck_s"] and
            row["peak_mib"]==r["recorded_peak_mib"]<=cfg["memory_mib"] and
            row["disk_bytes"]==r["disk_bytes"]==row["book_bytes"]+row["v0_temp_bytes"]<=cfg["disk_mib"]*2**20
            and r["lost_attempts"]==r["recorded_overruns"]==0 and not r["pauses"], key+" resources")
    for label, meter in (("seconds_v0","v0_s"),("seconds_last_build","last_build_s"),
                         ("seconds_check","check_s"),("book_bytes","bytes"),
                         ("v0_temp_bytes","v0_temp_bytes")):
        require(row[label]==r["done"][meter], key+" "+label)
    require(row["seconds_replay"]==r["checked"]["replay_s"] and row["cpu_s"]==r["recorded_cpu_s"]
            and row["lp_s"]==r["recorded_lp_s"], key+" resources detail")


def platform():
    linux = json.loads(read("linux"))
    windows = json.loads(read("windows"))
    exact = exact_blocks = blocks = 0
    large = []
    require(len(linux)==len(windows["cases"])==15, "số hồ sơ Linux")
    require(windows["status"]=="EXACT" and windows["ok"] and
            len({r["seed"] for r in linux})==3 and len({r["n"] for r in linux})==5 and
            sum(not r["ok"] for r in linux)==4, "nhóm phát triển")
    for a, b in zip(linux, windows["cases"], strict=True):
        for key in ("seed","n","block","ticks","bounds","edges","independent_sha256","prefix","final"):
            require(a[key]==b[key], "khác quyết định "+key)
        exact += int(a["exact_record"])
        blocks += len(a["observations"])
        exact_blocks += sum(x["live"]==x["saved"] for x in a["observations"])
        for change in a["float_changes"]:
            if change["ulp"] <= 64:
                continue
            require(change["unit"]=="ratio" and not change["within_budget"], "phân loại lệch giá")
            values = [math.ceil(MILLION*Fraction(change[k])) for k in ("saved","live")]
            require(values[0]==values[1], "giá Linux")
            large.append([a["n"],change["ulp"],values[0]])
    require([exact,exact_blocks,blocks,len(large),max(x[1] for x in large)]==[5,64,78,4,8803],
            "chẩn đoán Linux")
    return dict(exact_records=exact, exact_blocks=exact_blocks, total_blocks=blocks, over64=large)


def assemble():
    package, checks, status, stats = (json.loads(read(k)) for k in ("delivery","review","status","stats"))
    require(sha256(read("delivery")).hexdigest()==DELIVERY and
            package["zip"]["sha256"]==stats["zip_sha256"]==ARCHIVE and
            package["head"]==stats["head"]==status["head"] and
            package["registration"]==stats["registration"]==status["registration"], "phiên bản")
    require(status["completed"]==COUNT and status["stage"]=="10m" and
            status["mode"]=="CHECKED" and status["ok"] and not status["failure"] and
            checks["verified"] and not any(x["dry"] for x in (checks,status,package)) and
            all(x["disclaimer"]==NOTICE for x in (package,checks,stats,status)), "trạng thái mốc")
    primary = checks["primary"]
    require(primary==package["primary"]==status["primary"]==stats["primary"] and
            [primary["hits"],primary["zero"],primary["confirmed"]]==[30,0,True] and
            tail(30)==(int(primary["numerator"]),int(primary["denominator"])) and
            p_value(30)==primary["p_value"] and p_value(19)>.05>=p_value(20),
            "kiểm định siêu bội")
    source = csv.DictReader(StringIO(read("rows").decode("utf-8")))
    rows = [{k:numeric(k,v) for k,v in row.items()} for row in source]
    grouped = {s:[r for r in rows if r["stage"]==s] for s in STAGES}
    require(len(rows)==len(package["cases"])==len(checks["cases"])==34, "cỡ mẫu")
    for stage,n in zip(STAGES,SIZES,strict=True):
        group, values = grouped[stage], stats["stages"][stage]
        cfg = values["config"]
        require([r["position"] for r in group]==list(range(1,COUNT[stage]+1)) and
                cfg==package["stages"][stage]["config"] and cfg["n"]==n, "vị trí "+stage)
        for r in group:
            def match(cases):
                single, = [x for x in cases if x["stage"]==stage and x["index"]+1==r["position"]]
                return single
            check_record(r,match(package["cases"]),match(checks["cases"]),cfg)
        total = values["total"]
        check_unrounded(group,values["weighted"],stage)
        for k,v in total.items():
            require(close(math.fsum(x[k] for x in group),v),stage+" tổng "+k)
        for k,v in values["distribution"].items():
            a = [x[k] for x in group]
            require(close(math.fsum(a)/len(a),v["mean"]) and min(a)==v["low"] and max(a)==v["high"],
                    stage+" thống kê "+k)
            for field in ("low","high"):
                require([i for i,x in enumerate(a,1) if x==v[field]]==v[field+"_positions"],
                        stage+" cực trị "+k)
        require(values["prefix_winners"]==dict(Counter(x["prefix_choice"] for x in group))
                =={"pooled":len(group)} and values["final_winners"]==dict(Counter(x["final_choice"] for x in group))
                and values["free_over_any"]==sum(x["free_over_blocks"]>0 for x in group)
                and values["positive_cost_of_prefix_proved"]==sum(x["cost_of_prefix_low_vnd"]>0 for x in group)
                and values["positive_even_before_rounding"]==sum(x["model_delta_low_ticks"]>0 for x in group)
                and close(values["weighted"]["gap_reduction_pct"],100*total["gap_reduction_vnd"]/total["G0_vnd"]),
                stage+" áp dụng")
    count = stats["campaign"]
    require(count["sample_size"]==30 and count["cases"]==34 and
            count["distinct_positions"]==sum(x["n"]-10000*x["repeated_blocks"] for x in rows) and
            count["edges"]==checks["edges"]==sum(x["edges"] for x in rows) and
            count["distinct_edges"]==sum(x["edges"]-x["repeated_edges"] for x in rows) and
            count["records"]==package["inventory"]["records"] and
            count["members"]==package["inventory"]["files"] and count["bytes"]==package["zip"]["bytes"],
            "khối lồng")
    return package, stats, grouped


DELIVERED, STATS, GROUPS = assemble()
CAMPAIGN = STATS["campaign"]
FIRST = STATS["stages"]["100k"]
LAST = GROUPS["10m"][0]
MAIN = GROUPS["100k"]
TOY = example()
LINUX = platform()


if __name__ == "__main__":
    print(NOTICE)
    print("Khớp 34 hồ sơ, gồm", len(MAIN), "ca chính và 4 ca thử tải.")
    print("Xác suất đuôi có điều kiện", format(p_value(STATS["primary"]["hits"]), ".8g"))
    print("Ví dụ 4 khách, nghìn đồng", {k:v["score"] for k,v in TOY.items()})
