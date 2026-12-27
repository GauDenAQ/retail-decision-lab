"""Read the public, pinned dry chain. Never walk a trial directory."""
from __future__ import annotations

import argparse
from hashlib import sha256
import gzip
import json
import math
from pathlib import Path
import re
from statistics import fmean, median, stdev
import sys

HERE = Path(__file__).resolve().parent
DRY = HERE.parent / "research" / "reserve_trial" / "dry"
FILE = HERE / "data.js"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SUMMARY = "d7315b454c32fc6e43771e3c38aaebb7abdce65bae9922d34c19014c7f318dce"
TAIL = "cb975b5581168402d18f801ca402c35e03c3eed098a6b740eeec97c728c03a48"
VERSION = "RDL106/v1"
FAMILIES = ("conditional", "scalar")
LEVELS = ("02", "03", "04", "05")
ARMS = (*FAMILIES, "reference", "baseline", "fixed_10", "candidate", "scenario_v2",
        "saturation", "keep", *(f"{k}_{a}" for k in FAMILIES for a in LEVELS[:3]))
SCENES = ("base", "shift", "reversal")
CAP, REGION, EL, AUX, EPS = 165000, 51150, 15000, 2048, 1e-7
T95 = 1.646380345427535  # one-sided t, df 999
METRICS = ("plan_capital_k", "plan_el_k", "reviews_count", "increases_count", "reserve_pct",
           "fee_k", "avg_net_k", "avg_shortfall_k", "score", "event", "fallback",
           "aux_union", "aux_es95_k", "aux_shortfall_k", "aux_el_over", "aux_double_hot",
           "aux_correlated", "aux_lower_caps", "aux_more_use",
           *(s + tail for s in SCENES for tail in ("", "_net_k", "_shortfall_k")))
PLAN_KEYS = ("saturation", *(f"b={(36-i)/200:.3f}" for i in range(21)),
             *(f"d={(30-i)/100:.2f}" for i in range(21)))


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(x):
    need(type(x) in (float, int) and math.isfinite(x), "Giá trị không hữu hạn hoặc sai kiểu")
    return x


def integer(x, high):
    need(type(x) is int and 0 <= x <= high, "Số đếm ngoài giới hạn")
    return x


def equal(a, b, label, tol=EPS):
    need(abs(number(a) - number(b)) <= tol, label)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"),
                      sort_keys=True).encode("utf8")


def digest(v):
    return sha256(canonical(v)).hexdigest()


def document(raw):
    doc = json.loads(raw)
    need(canonical(doc) + b"\n" == raw, "JSON không đúng dạng chuẩn UTF-8 LF")
    return doc


def cutoff(n, pct, inverse):
    total = 0
    limit = 100**n
    for k in range(n + 1):
        total += math.comb(n, k) * pct**k * (100-pct)**(n-k)
        if total * inverse > limit:
            return k-1
    raise ValueError("Không tìm thấy ngưỡng")


CUT = {k: cutoff(1024, int(k), 40) for k in LEVELS}
RISK_CUT = cutoff(1000, 5, 20)


def t_tail(t):
    # Integrate cos(theta)^998 by reduction with theta = atan(t / sqrt(999)).
    theta = math.atan(t / math.sqrt(999))
    c = math.cos(theta)
    v, half = theta, math.pi / 2
    for n in range(2, 999, 2):
        v = (math.sin(theta) * c**(n-1) + (n-1)*v) / n
        half *= (n-1) / n
    return max(0., min(1., .5 - v / (2*half)))


def binomial(k, p):
    if k == 1000:
        return 1.
    need(0 < p < 1, "Xác suất kiểm không hợp lệ")
    return math.fsum(math.exp(math.lgamma(1001) - math.lgamma(i+1) - math.lgamma(1001-i)
                              + i*math.log(p) + (1000-i)*math.log1p(-p)) for i in range(k+1))


def path_data(body):
    plans, selected = body["plans"], body["selected"]
    need(digest(plans) == body["plans_hash"] and digest(selected) == body["selected_hash"],
         "Dấu danh sách sai")
    need(set(selected) == set(body["methods"]) == set(ARMS), "Sai tập phương án")
    need(selected["keep"] == [] and selected["saturation"] == plans[0]["picks"], "Sai phương án lùi")
    values = []
    for key, item in zip(PLAN_KEYS, plans, strict=True):
        v, bound = number(item["plan_value_k"]), number(item["upper_k"])
        need(item["key"] == key and item["status"] == "FEASIBLE" and v <= bound + EPS,
             "Danh sách hoặc cận sai")
        need(len(item["prices"]) == 15 and all(number(x) >= 0 for x in item["prices"]),
             "Giá đối ngẫu sai")
        values.append(dict(key=key, value=v, upper=bound))
    traces = {}
    for family, start in zip(FAMILIES, (22, 1)):
        seq = plans[start:start+21]
        counts = body["calibration"]["05"][family]["counts"]
        need(1 <= len(counts) <= 21, "Dãy đếm trống hoặc quá dài")
        for x in counts:
            integer(x, 1024)
        traces[family] = {}
        for level in LEVELS:
            c = CUT[level]
            n = next((i for i, x in enumerate(counts) if x > c), len(counts))
            need(n < len(counts) or n == 21, "Thiếu lần trượt đầu")
            best = max([*seq[:n], plans[0]], key=lambda a: a["plan_value_k"])
            trace = dict(counts=counts[:n+1], cutoff=c, passed=n, selected=best["key"])
            arm = family if level == "05" else family + "_" + level
            need(canonical(body["calibration"][level][family]) == canonical(trace)
                 and selected[arm] == best["picks"], "Chọn ngoài tiền tố hoặc khóa sai")
            traces[family][level] = trace
    return dict(plans=values, traces=traces)


def reduce_method(m, fallback):
    first = m["worlds"]["base"]
    reserve = CAP - number(first["plan_capital_k"])
    need(-EPS <= reserve <= CAP and 0 <= number(first["plan_el_k"]) <= EL+EPS,
         "Vốn hoặc EL dự báo vượt trần")
    v = dict(event=integer(m["event"], 1), fallback=fallback,
             reserve_pct=100*reserve/CAP, fee_k=.02*reserve,
             plan_capital_k=first["plan_capital_k"], plan_el_k=first["plan_el_k"],
             reviews_count=integer(first["reviews_count"], 60),
             increases_count=integer(first["increases_count"], 3000))
    for sc in SCENES:
        w = m["worlds"][sc]
        for k in ("fee_k", "plan_capital_k", "plan_el_k", "reviews_count", "increases_count"):
            equal(v[k], w[k], "Kế hoạch thay đổi theo thế giới")
        y = w["regions_k"]
        need(len(y) == 4 and all(number(k) >= 0 for k in y), "Vốn vùng")
        total = math.fsum(y)
        equal(total, w["capital_k"], "Tổng vốn sai")
        e = max(total-CAP, math.fsum(max(0., r-REGION) for r in y))
        equal(e, w["shortfall_k"], "Thiếu vốn bị tính sai")
        equal(w["score"], w["net_k"] - v["fee_k"] - e, "Sai phép trừ điểm")
        for k in ("score", "net_k", "shortfall_k"):
            v[sc if k == "score" else sc+"_"+k] = w[k]
    for k, suffix in (("score", ""), ("avg_net_k", "_net_k"), ("avg_shortfall_k", "_shortfall_k")):
        v[k] = fmean(v[s+suffix] for s in SCENES)
    d = m["diagnostic"]
    for k in ("union", "el_over", "double_hot", "correlated", "lower_caps", "more_use"):
        v["aux_"+k] = integer(d[k], AUX) / AUX
    for k in ("shortfall_k", "es95_k"):
        v["aux_"+k] = number(d[k])
    need(0 <= d["shortfall_k"] <= d["es95_k"] + EPS, "Đuôi nhỏ hơn trung bình")
    return v


def gates(report):
    g = report["gates"]
    if report["manifest"]["mode"] == "dry":
        need(g == {"risk": {"status": "DISABLED"}, "economic": {"status": "DISABLED"}},
             "Không được mở cổng khi diễn tập")
        return g
    arms = {}
    for key in FAMILIES:
        a = g["risk"]["arms"][key]
        k = integer(a["events"], 1000)
        equal(k/1000, report["methods"][key]["event"], "Biến cố chính")
        equal(binomial(k, .05), a["p"], "Đuôi trái", 1e-10)
        up = number(a["upper95"])
        if k == 1000:
            need(up == 1, "Cận trên")
        else:
            equal(binomial(k, up), .05, "Cận trên một phía", 1e-10)
        need(a["threshold_met"] is (k <= RISK_CUT), "Ngưỡng kiểm định")
        arms[key] = {k: a[k] for k in ("events", "p", "upper95", "threshold_met")}
    opened = all(a["threshold_met"] for a in arms.values())
    status = "PASS" if opened else "FAIL"
    need(g["risk"]["status"] == status, "Sai cổng 1")
    m = report["primary"]
    money = g["economic"]
    if not opened or m["se"] == 0:
        result = "ZERO_VARIANCE" if opened else "NOT_OPENED"
        need(money["lower95"] is None and money["p"] is None, "Kiểm điểm ngoài thứ tự")
    else:
        lo = m["mean"] - T95*m["se"]
        equal(lo, money["lower95"], "Cận dưới một phía")
        equal(t_tail(m["mean"]/m["se"]), money["p"], "Phép kiểm t", 1e-10)
        result = "PASS" if lo > 0 else "FAIL"
    need(money["status"] == result and g["passed"] is (result == "PASS"), "Sai cổng 2")
    return dict(risk=dict(status=status, arms=arms),
                economic={k: money[k] for k in ("status", "lower95", "p")})


def summary(raw, tag, tail, mode):
    need(re.fullmatch("[0-9a-f]{64}", tail) and sha256(raw).hexdigest() == tag, "Sai SHA-256")
    doc = document(raw)
    n = {"dry": 10, "trial": 1000}[mode]
    need(doc["version"] == VERSION and doc["manifest"]["version"] == VERSION
         and doc["disclaimer"] == doc["manifest"]["disclaimer"] == NOTICE
         and doc["manifest"]["mode"] == mode and doc["manifest"]["n"] == n
         and doc["tail_sha256"] == tail and set(doc["methods"]) == set(ARMS),
         "Sai giao thức, số danh mục hoặc dấu đuôi")
    methods = {}
    for arm in ARMS:
        v = {k: number(doc["methods"][arm][k]) for k in METRICS}
        for k in ("event", "fallback", "aux_union", "aux_correlated", "aux_more_use",
                  "aux_double_hot", "aux_lower_caps", "aux_el_over"):
            need(0 <= v[k] <= 1, "Tỷ lệ ngoài [0,1]")
        need(0 <= v["plan_el_k"] <= EL + EPS and 0 <= v["plan_capital_k"] <= CAP + EPS
             and 0 <= v["reviews_count"] <= 60 and 0 <= v["increases_count"] <= 3000
             and 0 <= v["aux_shortfall_k"] <= v["aux_es95_k"] + EPS,
             "Chỉ tiêu tóm tắt ngoài miền")
        equal(v["fee_k"], .02 * (CAP - v["plan_capital_k"]), "Phí giữ vốn")
        equal(v["reserve_pct"], 100*(CAP-v["plan_capital_k"])/CAP, "Tỷ lệ dự phòng")
        for sc in SCENES:
            equal(v[sc], v[sc+"_net_k"] - v["fee_k"] - v[sc+"_shortfall_k"], "Điểm thế giới")
        for k, suffix in (("score", ""), ("avg_net_k", "_net_k"), ("avg_shortfall_k", "_shortfall_k")):
            equal(v[k], fmean(v[s+suffix] for s in SCENES), "Trung bình ba thế giới")
        methods[arm] = v
    m = {k: number(doc["primary"][k]) for k in
         ("n", "mean", "se", "sd", "median", "p10", "wins", "losses", "ties", "trimmed_mean")}
    need(m["n"] == n and sum(integer(m[k], n) for k in ("wins", "ties", "losses")) == n
         and m["se"] >= 0 and m["sd"] >= 0, "Sai mẫu ghép cặp")
    equal(m["se"], m["sd"]/math.sqrt(n), "Sai số chuẩn")
    equal(m["mean"], methods["conditional"]["score"] - methods["scalar"]["score"], "Hiệu chính")
    for k in METRICS:
        equal(doc["paired"][k]["mean"], methods["conditional"][k] - methods["scalar"][k],
              "Hiệu chẩn đoán")
        need(number(doc["paired"][k]["se"]) >= 0, "Sai số chuẩn phụ")
    for k in FAMILIES:
        equal(integer(doc["fallback_counts"][k], n), methods[k]["fallback"]*n, "Tần số lùi")
    return dict(mode=mode, n=n, hash=tag, tail=tail, methods=methods, primary=m, gates=gates(doc))


def rehearsal():
    panel = summary((DRY / "summary.json").read_bytes(), SUMMARY, TAIL, "dry")
    manifest = document((DRY / "manifest.json").read_bytes())
    need(manifest["mode"] == "dry" and manifest["n"] == 10, "Chỉ đọc diễn tập")
    prev, cases, changes = digest(manifest), [], []
    for i in range(1, 11):
        raw = gzip.decompress((DRY / "records" / f"{i:04d}.json.gz").read_bytes())
        saved = document(raw)
        r = saved["body"]
        need(r["previous"] == prev and r["version"] == VERSION and r["index"] == i
             and r["disclaimer"] == NOTICE and saved["sha256"] == digest(r), "Chuỗi diễn tập")
        prev = saved["sha256"]
        case = path_data(r)
        metrics = {}
        for name in ARMS:
            family, _, level = name.partition("_")
            trace = case["traces"][family][level or "05"] if family in FAMILIES else None
            metrics[name] = reduce_method(r["methods"][name],
                                          int(bool(trace and trace["selected"] == "saturation")))
        cases.append(dict(case, methods=metrics))
        changes.append(fmean(metrics["conditional"][s] - metrics["scalar"][s] for s in SCENES))
    need(prev == TAIL, "Dấu cuối khác biên bản")
    for name in ARMS:
        for k in METRICS:
            equal(panel["methods"][name][k], fmean(case["methods"][name][k] for case in cases),
                  "Tổng hợp sai " + name + " " + k)
    ordered = sorted(changes)
    expected = dict(mean=fmean(changes), se=stdev(changes)/math.sqrt(10), sd=stdev(changes),
                    p10=.1*ordered[0]+.9*ordered[1], median=median(changes), trimmed_mean=fmean(changes),
                    wins=sum(v > 1e-8 for v in changes), losses=sum(v < -1e-8 for v in changes),
                    ties=sum(abs(v) <= 1e-8 for v in changes))
    for k, v in expected.items():
        equal(panel["primary"][k], v, "Thống kê chính " + k)
    return dict(panel, cases=cases)


def project(approved=None, summary_sha=None, tail_sha=None):
    optional = (approved, summary_sha, tail_sha)
    need(all(optional) or not any(optional), "Cần đủ tệp đã duyệt, SHA tổng hợp và dấu đuôi")
    dry = rehearsal()
    trial = None
    if approved:
        need(approved.is_file() and not approved.is_symlink() and approved.stat().st_size <= 100000,
             "Chỉ chấp nhận tệp tổng hợp nhỏ")
        trial = summary(approved.read_bytes(), summary_sha, tail_sha, "trial")
    return dict(notice=NOTICE, version=VERSION, dry=dry, approved=trial,
                rules=dict(cutoff=CUT, risk=RISK_CUT, t=T95, cap=CAP, regional=REGION, el=EL))


def javascript(data):
    return b"const RESERVE_DATA = " + canonical(data) + b";\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Đối chiếu bản web P04 với bằng chứng công khai.",
                                allow_abbrev=False)
    p.add_argument("--write", action="store_true", help="Ghi data.js sau khi kiểm.")
    p.add_argument("--approved-summary", type=Path)
    p.add_argument("--summary-sha256")
    p.add_argument("--tail-sha256")
    opt = p.parse_args(argv)
    print(NOTICE)
    try:
        data = project(opt.approved_summary, opt.summary_sha256, opt.tail_sha256)
        expected = javascript(data)
        if opt.write:
            if FILE.is_file() and not opt.approved_summary:
                need(b'"approved":null,' in FILE.read_bytes(), "Giữ nguyên bản đã bổ sung kết quả")
            FILE.write_bytes(expected)
        need(FILE.is_file() and FILE.read_bytes() == expected, "data.js không khớp")
    except (ValueError, TypeError, OSError, KeyError, OverflowError) as exc:
        print(f"Không xuất dữ liệu. {exc}", file=sys.stderr)
        return 1
    print("Khớp mười sổ diễn tập. " + ("Có bản tổng hợp đã chỉ định." if data["approved"]
                                      else "Chưa nạp bản xác nhận."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
