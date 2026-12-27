"""Release-specific lightweight verifier. Takes no paths or seeds from the user."""
from datetime import datetime
from hashlib import sha256
import json
from math import fsum, isfinite, isclose
import re

from . import ARMS, N, NOTICE, ROOT, require
from .diagnostics import summarize
from .ledger import FIELDS, read_panel

HISTORY = "reserve-execution.jsonl"
PINS = {
    "summary.json": "8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f",
    "manifest.json": "74b26899e2835dc63f50a66121d63f37dd2d3856b31d84208e6b4687bd7a1bf0",
    "scores.csv": "0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af",
    "reserve-plan.json": "723743b8962da20419514f1e281cb603f287913a7f879a7e3d82b9ed64dddaf7",
    HISTORY: "f088a29ab38448c685fadffe7b5bb6c75726957862bfc564f3e0a6c6c8c7bf4d",
}
TAIL = "acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430"
LOCK = "4db7ec217fe7aad23ad28ab77e67255cd31806116f86037b64b144b78f35ee8e"
VERSION = "RDL106/v1"
WARNING = "Paired t is approximate. Secondary outcomes are descriptive only."


def pinned(name, data):
    """Keep the archival CRLF log byte-for-byte. Accept uniform text checkouts elsewhere."""
    if name == HISTORY:
        require(data.count(b"\r\n") == 40 and data.count(b"\n") == 40, "execution CRLF")
    elif b"\r" in data:
        count = data.count(b"\r\n")
        require(count == data.count(b"\n") == data.count(b"\r"), "mixed endings "+name)
        data = data.replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == PINS[name], "SHA-256 "+name)
    return data.decode("utf8")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")) + "\n"


def check_plan(text, manifest):
    plan = json.loads(text)
    require(type(plan) is list and len(plan) == N and all(
        type(x) is int and 100_000_000 <= x < 2_100_000_000 for x in plan
    ) and len(set(plan)) == N, "distinct public seed plan")
    require(canonical(plan) == text and sha256(text.encode()).hexdigest()
            == manifest["plan_sha256"] == PINS["reserve-plan.json"], "ordered plan hash")
    require(manifest["version"] == VERSION and manifest["mode"] == "trial" and
            type(manifest["n"]) is int and manifest["n"] == N and
            manifest["disclaimer"] == NOTICE and manifest["lock_sha256"] == LOCK,
            "manifest")
    return plan


def execution(text):
    batches = [json.loads(line) for line in text.splitlines()]
    require(len(batches) == 40, "batch count")
    tails = set()
    last_size, timestamp = 0, None
    for i, row in enumerate(batches):
        end = (i+1)*25
        stop = end == N
        require(type(row["before"]) is int and type(row["committed"]) is int and
                row["before"] == end-25 and row["committed"] == end and
                row["complete"] is stop and row["disclaimer"] == NOTICE and row["mode"] == "trial",
                "batch order or completion")
        require(("summary_sha256" in row) == stop, "premature summary")
        tail = row["tail_sha256"]
        require(re.fullmatch("[0-9a-f]{64}", tail) and tail not in tails, "batch tail")
        tails.add(tail)
        require(row["records_bytes"] > last_size and
                row["process_peak_bytes"] >= row["current_rss_bytes"] > 0, "batch sizes")
        last_size = row["records_bytes"]
        stamp = row["captured"]
        require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{7}Z", stamp) and
                (timestamp is None or stamp > timestamp), "execution clock")
        datetime.fromisoformat(stamp[:-2])
        timestamp = stamp
        times = row["seed_times_s"]
        require(len(times) == 25 and all(type(x) in (int, float) and isfinite(x) and x > 0
                for x in [*times, row["cpu_s"], row["wall_s"]]) and
                fsum(times) <= row["wall_s"], "batch timing")
    last = batches[-1]
    require(last["tail_sha256"] == TAIL and last["summary_sha256"] == PINS["summary.json"],
            "final tail or summary")
    return dict(batches=len(batches), wall_s=fsum(x["wall_s"] for x in batches),
                cpu_s=fsum(x["cpu_s"] for x in batches),
                peak_bytes=max(x["process_peak_bytes"] for x in batches),
                records_bytes=last_size, tail_sha256=TAIL)


def compare(actual, saved, path=""):
    require(type(actual) is type(saved), "type "+path)
    if isinstance(actual, dict):
        require(actual.keys() == saved.keys(), "keys "+path)
        for key in actual:
            compare(actual[key], saved[key], path+"/"+key)
    elif isinstance(actual, list):
        require(len(actual) == len(saved), "length "+path)
        for i, (a, b) in enumerate(zip(actual, saved, strict=True)):
            compare(a, b, path+"/"+str(i))
    elif isinstance(actual, float):
        require(isfinite(actual) and isfinite(saved), "nonfinite "+path)
        # A zero substituted for a tiny p-value must never pass on absolute tolerance.
        if path.endswith(("/p", "/upper95")):
            require(isclose(actual, saved, abs_tol=0, rel_tol=1e-10), "tail "+path)
        else:
            require(abs(actual-saved) <= 1e-10, "numeric "+path)
    else:
        require(actual == saved, "value "+path)


def verify():
    # Pin before parsing. Each file is read once, with no unlisted inputs.
    texts = {name: pinned(name, (ROOT/name).read_bytes()) for name in PINS}
    manifest = json.loads(texts["manifest.json"])
    seeds = check_plan(texts["reserve-plan.json"], manifest)
    log = execution(texts[HISTORY])
    ledger, pairs, values = read_panel(texts["scores.csv"], seeds)
    full = dict(**ledger, manifest=manifest, tail_sha256=TAIL, disclaimer=NOTICE,
                version=VERSION, warning=WARNING)
    compare(full, json.loads(texts["summary.json"]))
    return dict(disclaimer=NOTICE, verified=True, portfolios=len(pairs), rows=N*len(ARMS),
                methods=len(ARMS), fields=len(FIELDS), summary_sha256=PINS["summary.json"],
                execution=log, gates=ledger["gates"], primary=ledger["primary"],
                paired=ledger["paired"], fallback_counts=ledger["fallback_counts"],
                post_hoc=summarize(pairs, values))
