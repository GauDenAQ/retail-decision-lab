"""Project public, checked summaries only. No scheduling code, trial I/O or hidden inputs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DRY = HERE.parent / "research/scale_trial/rehearsal.json"
REPORT = HERE.parent / "reports/scale_study/10m-status.json"
REPORT_SHA = "5d5a7e7bc2b64476a3e2b695e2e54bc07cd9e3d75fa2f68d0b4c4007382b6d96"
OUTPUT = HERE / "cases.js"
DRY_SHA = "ba83f255169f8e13157ffb69e42924e2f65add7eb6ce058da3b87ed163f0c40c"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SLOTS = ("100k", "1m", "10m")
DEV = (17, 42, 59)
SCHEDULES = ("v0", "pooled", "free")
PRICE = ("v0", "shared", "nested")
UNITS = dict(bounds="VND", money="VND", memory="MiB", disk="bytes", time="seconds",
             rows="profiles", capacity=["call", "sms", "app", "VND"])
ZERO = "0" * 64


def check(condition, label):
    if not condition:
        raise ValueError(label)


def canonical(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf8")


def same(actual, expected, label):
    check(canonical(actual) == canonical(expected), label)


def unique(items):
    out = dict(items)
    check(len(items) == len(out), "duplicate JSON field")
    return out


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hexid(value, size=64):
    check(type(value) is str and re.fullmatch("[0-9a-f]{%d}" % size, value)
          and len(set(value)) > 1, "invalid digest")
    return value


def read_pinned(path, pin):
    hexid(pin)
    path = Path(path)
    check(path.suffix.lower() == ".json" and not path.is_symlink() and
          "private" not in (s.lower() for s in path.resolve().parts)
          and path.is_file() and path.stat().st_size <= 8 * 2**20, "public JSON required")
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check(digest(raw) == pin, "source SHA-256 (LF) differs")
    data = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    canonical(data)  # reject non-finite numbers even outside the projection
    return data


def layout(dry):
    cases = ((1000, 250, 3), (20000, 10000, 3), (50000, 10000, 3)) if dry else (
        (100000, 10000, 30), (1000000, 10000, 3), (10000000, 10000, 1))
    return {k: dict(n=n, block=b, count=c, seconds=t, memory_mib=m, disk_mib=d)
            for k, (n, b, c), (t, m, d) in zip(
                SLOTS, cases, ((180, 512, 16), (600, 768, 32), (7200, 1024, 128)))}


def primary(rows, dry):
    check(len(rows) == (3 if dry else 30), "incomplete first stage")
    h = sum(row["hit"] for row in rows)
    data = dict(hits=h, zero=sum(row["g0"] == 0 for row in rows))
    if dry:
        return dict(data, inference=None, confirmed=False)
    half = 1 << 61
    numerator = sum(math.comb(half, k) * math.comb(half, 30-k) for k in range(h, 31))
    denominator = math.comb(2*half, 30)
    return dict(data, numerator=str(numerator), denominator=str(denominator),
                p_value=numerator / denominator, confirmed=h >= 20 and 20*numerator <= denominator)


def integer(x, low=0, high=2**53-1):
    check(type(x) is int and low <= x <= high, "invalid integer or unit")
    return x


def number(x):
    check(type(x) in (int, float) and math.isfinite(x) and 0 <= x < 2**53, "invalid measurement")
    return x


def capacity(n):
    return [n*p//100 for p in (6, 15, 22)] + [2500*n]


def vector(x, maxima):
    check(type(x) is list and len(x) == 4, "invalid vector")
    for v, limit in zip(x, maxima):
        integer(v, high=limit)
    check(x[3] % 50 == 0, "commitment quantum")


def metrics(m, n, block):
    blocks = n // block
    low, up = m["lower"], m["upper"]
    for values, names in ((low, SCHEDULES), (up, PRICE)):
        check(set(values) == set(names), "missing bounds")
        for value in values.values():
            integer(value, high=10_000_000*n)
    g0, g1 = up["v0"] - low["v0"], up["nested"] - low["pooled"]
    hit = g0 > 0 and 5*g1 <= 4*g0 and low["pooled"] >= low["v0"]
    same([m["g0"], m["g1"], m["hit"]], [g0, g1, hit], "raw test")
    plus = [low[k] - low["v0"] for k in ("pooled", "free")]
    cut = [up["v0"] - up[k] for k in ("nested", "shared")]
    same([m["gain"], m["tighten"]], [plus, cut], "change in objective or bound")
    violations = integer(m["free_blocks"], high=blocks-1)
    vector(m["free_max"], [x-y for x, y in zip(capacity(n), capacity(block))])
    check(bool(violations) == any(m["free_max"]), "prefix violation")
    for k in SCHEDULES:
        vector(m["slack"][k], capacity(n))
    check(set(m["slack"]) == set(SCHEDULES), "slack keys")
    # At most one proposal per profile, and a single channel per proposal.
    for k in SCHEDULES:
        contacts = sum(capacity(n)[:3])-sum(m["slack"][k][:3])
        check(0 <= contacts <= min(n, m["edges"]), "channel or edge count")
    check(all(excess <= budget-left for excess, budget, left in
              zip(m["free_max"], capacity(n), m["slack"]["free"])), "excess exceeds total used")

    def interval(name, schedules, prices):
        left = max(low[x] for x in schedules)
        right = min(up[x] for x in prices)
        winner = m[name]["winner"]
        # Integer VND hides differences below 1 VND. Do not manufacture a tie-break.
        check(winner in schedules and low[winner] == left and right >= left, "infeasible interval")
        same(m[name], dict(lower_vnd=left, upper_vnd=right, winner=winner, gap_vnd=right-left),
             "fallback interval")
        same(m["relative"][name], (right-left)/left if left else None, "relative gap")
        return left, right

    pl, pu = interval("prefix", SCHEDULES[:2] if violations else SCHEDULES, PRICE)
    fl, fu = interval("final", SCHEDULES, PRICE[:2])
    same(m["loss"], [max(0, fl-pu), fu-pl], "opportunity cost interval")
    check(set(m["search_codes"]) == set(SCHEDULES), "search keys")
    stops = {}
    for i, name, status, rounds in m["stopped"]:
        integer(i, 1, blocks)
        integer(status, 1, 2)
        integer(rounds, 0, 25)
        check(name in SCHEDULES and (i, name) not in stops, "duplicate or unknown stop")
        stops[i, name] = status
    for name in SCHEDULES:
        codes = m["search_codes"][name]
        check(len(codes) == 4 and sum(integer(v) for v in codes) == blocks, "search count")
        for status in (1, 2):
            check(codes[status] == sum(k == name and v == status for (_, k), v in stops.items()),
                  "stop count")
    integer(m["edges"], high=n*6*3)
    return {k: m[k] for k in ("lower", "upper", "g0", "g1", "hit", "prefix", "final", "loss",
                              "free_blocks", "free_max", "search_codes", "slack", "stopped", "edges")}


def project(row, review, cfg, pauses):
    same(row["steps"], 2*(cfg["n"]//cfg["block"])+3, "wrong case size")
    same(row["attempts"], len(pauses)+1, "attempt count")
    hexid(row["head"])
    hexid(row["plan"])
    stats = metrics(row["metrics"], cfg["n"], cfg["block"])
    stats["attempts"] = row["attempts"]
    stats["bytes"] = integer(row["bytes"], 1)
    stats["temp"] = integer(row["v0_temp_bytes"], 1)
    check(stats["bytes"]+stats["temp"] <= cfg["disk_mib"]*2**20, "disk limit")
    stats["elapsed"] = number(review["elapsed_s"])
    spent = number(row["elapsed_s"])
    parts = [number(row[k]) for k in ("last_build_s", "check_s", "v0_s")]
    extra = number(review["recheck_s"])
    check(0 < stats["elapsed"] <= cfg["seconds"] and abs(stats["elapsed"]-spent-extra) <= 1e-8
          and sum(parts) <= spent+1e-8 and number(review["replay_s"]) <= extra+1e-5
          and number(row["v0_build_s"])+number(row["v0_check_s"]) <= parts[2]+1e-5, "time components")
    stats["parts"] = parts+[extra, max(0, spent-sum(parts))]
    snapshots = [row, review]+pauses
    peaks = [number(item["peak_mib"]) for item in snapshots if item["peak_mib"] is not None]
    check(0 < number(row["peak_mib"]) and 0 < number(review["peak_mib"])
          and max(peaks) <= cfg["memory_mib"], "memory limit")
    stats["peak"] = max(peaks)
    stats["complete"] = len(peaks) == len(snapshots)
    stats["cpu"] = (sum(number(item["cpu_s"]) for item in snapshots)
                    if all(item["cpu_s"] is not None for item in snapshots) else None)
    return stats


def header(data, dry):
    check(data["dry"] is dry and data["ok"] is True and data["mode"] == "CHECKED"
          and data["failure"] is None and data["disclaimer"] == NOTICE, "unchecked or wrong mode")
    hexid(data["registration"])
    hexid(data["head"])


def group(cfg, rows):
    check(len(rows) == cfg["count"], "incomplete stage")
    return dict(n=cfg["n"], block=cfg["block"], rows=rows)


def development(data):
    header(data, True)
    cfg = layout(True)
    same(data["layout"], cfg, "development sizes")
    same(data["completed"], dict.fromkeys(SLOTS, 3), "development count")
    check(data["stage"] == SLOTS[-1] and len(data["interruptions"]) == 1, "rehearsal state")
    groups = []
    for slot in SLOTS:
        rows, times = data["cases"][slot], data["rechecks"][slot]
        check(len(rows) == len(times) == len(DEV), "rehearsal count")
        samples = []
        for i, (row, review) in enumerate(zip(rows, times)):
            pauses = data["interruptions"] if slot == SLOTS[0] and i == 0 else []
            samples.append(dict(project(row, review, cfg[slot], pauses), seed=DEV[i]))
        groups.append(group(cfg[slot], samples))
    same(data["primary"], primary(groups[0]["rows"], True), "dry must not infer")
    return dict(groups=groups, digest=DRY_SHA, command=number(data["command_s"]))


def reviewed(data, pin):
    """Accept a *public*, reviewed CHECKED status --details, never a seed file.

    Check event links and stage totals. The external review and consent to use
    the snapshot are supplied by the operator. No legitimacy follows from a hash alone.
    """
    header(data, False)
    cfg = layout(False)
    history = data["history"]
    same(data["events"], len(history), "event count")
    previous, commit, mode = ZERO, None, "ready"
    groups, rows, attempts, anchor, spent = [], [], [], ZERO, 0
    slot = result = None
    manifests, receipts = set(), set()
    for seq, event in enumerate(history):
        check(set(event) == set("seq kind data stage index prev registration time_ns disclaimer".split()),
              "event schema")
        same(event["seq"], seq, "event sequence")
        check(event["prev"] == previous and event["registration"] == data["registration"]
              and event["disclaimer"] == NOTICE, "broken event links")
        integer(event["time_ns"], 1, 2**63-1)  # never passed through JavaScript
        previous = digest(canonical(event))
        kind, detail = event["kind"], event["data"]
        if kind == "GATE":
            check(mode == "ready" and len(groups) < 3, "unapproved stage")
            slot, rows, mode = SLOTS[len(groups)], [], "open"
            hexid(detail["review"])
            check(commit is None or commit == detail["commit"], "revision drift")
            commit = hexid(detail["commit"], 40)
        check(slot is not None and event["stage"] == slot, "stage order")
        same(event["index"], len(rows), "case order")
        if kind == "GATE":
            continue
        if kind == "OPEN":
            check(mode == "open" and len(rows) < cfg[slot]["count"], "opening")
            same(detail, dict(attempt=len(attempts)+1, checkpoint=anchor), "checkpoint")
            mode = "running"
        elif kind == "PAUSE":
            check(mode == "running" and spent <= number(detail["spent"]), "pause")
            anchor, spent, mode = detail["head"], detail["spent"], "open"
            if anchor != ZERO:
                hexid(anchor)
            attempts.append(detail)
        elif kind == "DONE":
            check(mode == "running" and spent <= number(detail["elapsed_s"]), "missing attempt")
            check(detail["plan"] not in manifests and detail["head"] not in receipts, "duplicate receipt")
            manifests.add(detail["plan"])
            receipts.add(detail["head"])
            rows.append((detail, attempts))
            attempts, anchor, spent, mode = [], ZERO, 0, "open"
        elif kind == "VERIFY_OPEN":
            check(mode == "open" and len(rows) == cfg[slot]["count"], "incomplete verification")
            mode = "verifying"
        elif kind == "CHECKED":
            check(mode == "verifying" and len(detail["timing"]) == len(rows), "review count")
            samples = [project(row, timing, cfg[slot], pauses)
                       for (row, pauses), timing in zip(rows, detail["timing"])]
            groups.append(group(cfg[slot], samples))
            if len(groups) == 1:
                result = primary(samples, False)
            same(detail["primary"], result, "primary changed")
            mode = "ready"
        else:
            raise ValueError("unsupported or failed event")
    check(groups and mode == "ready" and previous == data["head"] and slot == data["stage"],
          "bad or unfinished review")
    same(data["completed"], {k: cfg[k]["count"] if i < len(groups) else 0
                             for i, k in enumerate(SLOTS)}, "wrong counts")
    same(data["primary"], result, "reported test")
    return dict(groups=groups, digest=hexid(pin), registration=data["registration"], head=previous,
                primary={k: result[k] for k in ("hits", "zero", "p_value", "confirmed")})


def render(public=None, pin=None):
    dev = development(read_pinned(DRY, DRY_SHA))
    check((public is None) == (pin is None), "--reviewed and --digest required together")
    evidence = reviewed(read_pinned(public, pin), pin) if public is not None else None
    if pin == REPORT_SHA:
        from .approved import enrich
        enrich(evidence)
    payload = dict(schema=1, units=UNITS, notice=NOTICE, development=dev, reviewed=evidence)
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    check("<" not in body and ">" not in body, "unsafe projection")
    return ("// " + NOTICE + "\n// python -B -m scale_view.build\nconst SCALE_DATA = " + body + ";\n").encode()


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--reviewed", type=Path, help="already reviewed public status --details JSON")
    parser.add_argument("--digest", help="approved SHA-256, UTF-8 and LF endings")
    a = parser.parse_args(args)
    try:
        if a.reviewed is None and a.digest is None:
            a.reviewed, a.digest = REPORT, REPORT_SHA
        target = render(a.reviewed, a.digest)
        check(not OUTPUT.is_symlink(), "linked output")
        if a.check:
            check(OUTPUT.read_bytes().replace(b"\r\n", b"\n") == target, "cases.js differs")
        else:
            OUTPUT.write_bytes(target)
        print(NOTICE)
        print(("Checked" if a.check else "Wrote"), "cases.js (LF)", digest(target))
        return 0
    except (ValueError, OSError, TypeError, KeyError, IndexError, ArithmeticError) as e:
        print("Cannot project evidence:", str(e) if type(e) is ValueError else type(e).__name__,
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
