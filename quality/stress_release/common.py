"""Read one checked LF-normalized snapshot, never call a study or generate data."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("base", "shift", "reversal")
FILES = {
    "research/menu_stress": ("scores.csv", "summary.json", "witnesses.json", "PROTOCOL.md",
                             "EXTENSION.md", "ERRATA.md"),
    "quality/menu_review": ("evidence.json", "README.md"),
    "research/funding_stress": ("development.csv", "summary.json", "menu/development.jsonl",
                                "menu/summary.json", "bridge/development.json", "PROTOCOL.md",
                                "menu/SCOPE.md", "bridge/SCOPE.md", "verified/README.md"),
    "quality/funding_review": ("evidence.json", "README.md"),
    "research/service_level": ("PROTOCOL.md", "LOCK.json", "cohort.json", "development.csv",
                               "development.json", "evaluation.csv", "evaluation.json",
                               "evaluation_days.csv", "evaluation_prefix.csv"),
    "quality/service_review": ("common.py", "README.md"),
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def snapshot():
    return {f"{folder}/{name}": (ROOT / folder / name).read_bytes().replace(b"\r\n", b"\n")
            for folder, names in FILES.items() for name in names}


def hashes(data):
    return {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}


def parse(raw):
    def unique(items):
        result = dict(items)
        require(len(result) == len(items), "Khóa JSON trùng")
        return result
    return json.loads(raw, object_pairs_hook=unique, parse_constant=number, parse_float=number)


def number(text):
    value = float(text)
    require(math.isfinite(value), "Số không hữu hạn")
    return value


def document(data, name):
    doc = parse(data[name])
    require(doc["notice"] == NOTICE, name)
    return doc


def records(raw, keys):
    reader = csv.DictReader(io.StringIO(raw.decode("utf8")))
    header = reader.fieldnames
    require(header and len(set(header)) == len(header), "Tiêu đề CSV")
    result = {}
    for row in reader:
        require(None not in row and None not in row.values() and row["notice"] == NOTICE,
                "Dòng CSV không đủ trường")
        if "seed" in row:
            row["seed"] = int(row["seed"])
        key = tuple(row[k] for k in keys)
        require(key not in result, f"Trùng {key}")
        result[key] = row
    return result


def near(a, b, label, tol=1e-6):
    require(type(a) in (float, int) and type(b) in (float, int) and abs(a-b) <= tol,
            f"{label} ({a} / {b})")


def paired(values, reference, *, reverse=False, eps=1e-7):
    """Two-sided Student 0.975 critical values for 11, 29 and 149 degrees of freedom."""
    n = len(values)
    critical = {12: 2.200985160082949, 30: 2.045229642132703, 150: 1.976013177679155}[n]
    avg, sd = mean(values), stdev(values)
    half = critical * sd / math.sqrt(n)
    interval = [avg-half, avg+half]
    sign = -1 if reverse else 1
    near(sign*avg, reference["mean"], "trung bình")
    near(sd, reference["sd"], "độ lệch chuẩn")
    bounds = reference["ci95"] if "ci95" in reference else [reference["low"],reference["high"]]
    for x,y in zip(interval, bounds[::sign], strict=True):
        near(x, sign*y, "khoảng t")
    above, below = sum(x > eps for x in values), sum(x < -eps for x in values)
    tie = n-above-below
    require((above,tie,below)[::sign] == tuple(reference[k] for k in ("wins","ties","losses")),
            "Dấu của hiệu")
    return dict(n=n, mean_k=avg, sd_k=sd, ci95_k=interval, positive=above, zero=tie, negative=below)


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k,v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return round(x, 8) if type(x) is float else x
