"""Check the closed JSON vocabulary and per-portfolio ledgers without solving."""

from math import fsum, isfinite
import re
import zlib

from quality.reserve_trial.gates import cutoff

from . import (ARMS, C, EPS, FAMILIES, LEVELS, NOTICE, R, SIZE, VERSION, WORLDS,
               canonical, digest, need, parse, valid_hash)

PATHS = ("saturation", *(f"b={(36-i)/200:.3f}" for i in range(21)),
         *(f"d={(30-i)/100:.2f}" for i in range(21)))
STREAMS = dict(public=[0], score=[2], calibration=[106, 1], event=[106, 2], diagnostic=[106, 3])
PRICES = ("plan_capital_k", "plan_el_k", "fee_k")
COUNTS = ("reviews_count", "increases_count")
MEASURES = ("score", "net_k", "shortfall_k", "capital_k", "el_k")
AUX_COUNTS = ("union", "total", "el_over", "double_hot", "correlated", "lower_caps", "more_use")
AUX_MONEY = ("shortfall_k", "es95_k", "slack_k")


def fields(obj, names, label):
    need(type(obj) is dict and obj.keys() == set(names), label)


def count(x, n):
    return type(x) is int and 0 <= x <= n


def amount(x):
    return type(x) in (int, float) and isfinite(x)


def manifest(raw, pins):
    m = parse(raw)
    fields(m, ("mode", "n", "version", "disclaimer", "plan_sha256", "lock_sha256", "runtime"),
           "Chỉ nhận manifest thí nghiệm")
    need(m["mode"] == "trial" and type(m["n"]) is int and m["n"] == SIZE and m["version"] == VERSION
         and m["disclaimer"] == NOTICE and m["plan_sha256"] == pins.plan_sha256 and
         m["lock_sha256"] == pins.lock_sha256, "Không khớp định danh hoặc chưa đủ lô")
    env = m["runtime"]
    fields(env, ("python", "implementation", "platform", "machine", "libraries"), "Môi trường lạ")
    need(re.fullmatch(r"3\.1[0-3]\.[0-9]{1,3}", env["python"]) and
         env["implementation"] == "CPython" and env["platform"] in ("win32", "darwin", "linux") and
         env["machine"] in ("x86_64", "AMD64", "ARM64", "arm64", "aarch64", "x86", "i686"),
         "Siêu dữ liệu máy chưa được phép")
    fields(env["libraries"], ("numpy", "scipy", "threadpoolctl", "psutil"), "Thư viện lạ")
    need(all(re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", v)
             for v in env["libraries"].values()), "Định dạng phiên bản thư viện")
    return m


def picks(items):
    need(type(items) is list and len(items) <= 3000 and
         all(count(i, 8999) for i in items) and all(i < j for i, j in zip(items, items[1:])),
         "Sai thứ tự hoặc miền chỉ số lựa chọn")


def policies(b):
    plans, decisions = b["plans"], b["selected"]
    fields(decisions, ARMS, "Thiếu phương án")
    need(type(plans) is list and len(plans) == len(PATHS) and
         digest(canonical(plans)) == b["plans_hash"] and
         digest(canonical(decisions)) == b["selected_hash"], "Dấu lựa chọn")
    for p, name in zip(plans, PATHS):
        fields(p, ("key", "plan_value_k", "prices", "picks", "upper_k", "status"), "Trường phương án")
        need(p["key"] == name and p["status"] == "FEASIBLE" and
             amount(p["plan_value_k"]) and amount(p["upper_k"]) and
             p["upper_k"] + EPS >= p["plan_value_k"] and type(p["prices"]) is list and
             len(p["prices"]) == 15 and all(amount(x) and x >= 0 for x in p["prices"]), "Giá hoặc cận")
        picks(p["picks"])
    for selected in decisions.values():
        picks(selected)
    need(decisions["keep"] == [] and decisions["saturation"] == plans[0]["picks"], "Phương án cố định")
    trace = b["calibration"]
    fields(trace, LEVELS, "Mức hiệu chỉnh")
    for trial in trace.values():
        fields(trial, FAMILIES, "Dãy hiệu chỉnh")
    for family, ladder in zip(FAMILIES, (plans[1:22], plans[22:])):
        observed = trace["05"][family]["counts"]
        need(type(observed) is list and 1 <= len(observed) <= 21 and
             all(count(x, 1024) for x in observed), "Đếm hiệu chỉnh")
        for level in LEVELS:
            limit = cutoff(1024, int(level)/100)
            n = next((i for i, x in enumerate(observed) if x > limit), len(observed))
            need(n < len(observed) or n == 21, "Thiếu lần dừng")
            best = max([*ladder[:n], plans[0]], key=lambda p: p["plan_value_k"])
            expected = dict(counts=observed[:n+1], passed=n, cutoff=limit, selected=best["key"])
            key = family if level == "05" else f"{family}_{level}"
            need(canonical(expected) == canonical(trace[level][family]) and
                 decisions[key] == best["picks"], "Sai dừng, chọn hoặc phá hòa")


def ledger(row, base, n):
    fields(row, (*PRICES, *COUNTS, *MEASURES, "regions_k"), "Trường sổ kinh tế")
    y = row["regions_k"]
    need(type(y) is list and len(y) == 4 and all(amount(v) and v >= 0 for v in y) and
         all(amount(row[k]) for k in (*PRICES, *MEASURES)), "Số liệu kinh tế không hữu hạn")
    need(all(base[k] == row[k] for k in (*PRICES, *COUNTS)) and
         count(row["reviews_count"], 60) and count(row["increases_count"], 3000) and
         row["reviews_count"] + row["increases_count"] == n, "Liên kết lựa chọn và số hành động")
    need(0 <= row["plan_capital_k"] <= C + EPS and 0 <= row["plan_el_k"] <= 15_000 + EPS and
         row["el_k"] >= 0, "Trần vốn hoặc EL")
    loss = max(row["capital_k"] - C, fsum(max(0., v-R) for v in y))
    need(abs(row["fee_k"] - .02*(C-row["plan_capital_k"])) <= EPS and
         abs(fsum(y)-row["capital_k"]) <= EPS and abs(row["shortfall_k"]-loss) <= EPS and
         abs(row["score"]-(row["net_k"]-row["fee_k"]-row["shortfall_k"])) <= EPS,
         "Sai sổ phí, vốn, mức thiếu hoặc điểm")
    if n == 0:
        need(all(row[k] == 0 for k in ("net_k", "capital_k", "el_k", "plan_el_k", "plan_capital_k")),
             "Sổ không hành động")


def methods(b):
    fields(b["methods"], ARMS, "Đầu ra phương pháp")
    previous = {}
    for key in ARMS:
        item, selected = b["methods"][key], tuple(b["selected"][key])
        fields(item, ("event", "worlds", "wide", "diagnostic"), "Trường kết quả")
        need(count(item["event"], 1) and (key not in ("keep", "saturation") or item["event"] == 0),
             "Biến cố chính")
        d = item["diagnostic"]
        fields(d, (*AUX_COUNTS, *AUX_MONEY, "regions"), "Trường chẩn đoán")
        need(type(d["regions"]) is list and len(d["regions"]) == 4 and
             all(count(x, 2048) for x in d["regions"]) and
             all(count(d[k], 2048) for k in AUX_COUNTS) and
             all(amount(d[k]) and d[k] >= -EPS for k in AUX_MONEY) and
             max(d["total"], *d["regions"]) <= d["union"] and d["shortfall_k"] <= d["es95_k"]+EPS,
             "Đơn vị hoặc số đếm chẩn đoán")
        for frame in ("worlds", "wide"):
            fields(item[frame], WORLDS, "Thế giới")
            for row in item[frame].values():
                ledger(row, item["worlds"]["base"], len(selected))
        if selected in previous:
            need(item == previous[selected], "Cùng lựa chọn phải cùng kết quả")
        previous[selected] = item


def checkpoint(blob, index, previous):
    # Locked writer uses gzip.compress(..., compresslevel=6, mtime=0), without optional fields.
    need(blob[:9] == b"\x1f\x8b\x08" + b"\x00"*6 and len(blob) > 18 and blob[9] in (0, 3, 255),
         "GZIP chứa siêu dữ liệu hoặc không đúng quy ước")
    d = zlib.decompressobj(wbits=31)
    data = d.decompress(blob, 1_000_001)
    need(d.eof and not d.unconsumed_tail and not d.unused_data and len(data) <= 1_000_000,
         "GZIP thừa dữ liệu, hỏng hoặc quá cỡ")
    envelope = parse(data)
    fields(envelope, ("body", "sha256"), "Lớp bao")
    b = envelope["body"]
    fields(b, ("version", "disclaimer", "index", "seed", "previous", "input_hash", "streams", "plans",
               "plans_hash", "calibration", "selected", "selected_hash", "methods"), "Trường bản ghi")
    need(b["previous"] == previous and type(b["index"]) is int and b["index"] == index and
         b["version"] == VERSION and b["disclaimer"] == NOTICE and
         type(b["seed"]) is int and 100_000_000 <= b["seed"] < 2_100_000_000 and
         valid_hash(b["input_hash"]) and canonical(b["streams"]) == canonical(STREAMS),
         "Đứt chuỗi, lệch thứ tự hoặc sai nhãn")
    link = digest(canonical(b))
    need(link == envelope["sha256"], "Sai dấu bản ghi")
    policies(b)
    methods(b)
    return b, link
