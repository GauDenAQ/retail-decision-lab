"""Inspect archived development claims without rerunning a simulator or optimizer."""

from __future__ import annotations

from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median

from . import DISCLAIMER, VERSION
from .reduction import need
from .verify import canonical, stamp, verify

HOME = Path(__file__).resolve().parent
ARCHIVE = HOME / "certificates.jsonl.gz"
RESULTS = HOME / "results.json"
PROFILES = ("smoke", "small", "standard")
METHODS = ("v0", "v3")
UNIT = "đồng dự báo trong 30 ngày"


def panel():
    for profile in PROFILES:
        for seed in range(7501, 7506):
            for phase in ("initial", "combined"):
                yield profile, seed, phase


def fingerprint(claim):
    return dict(schedule_sha256=stamp(claim["original"]), certificate_sha256=stamp(claim),
                bytes=len(canonical(claim)), method=claim["proof"]["method"], summary=claim["summary"])


def summarize(rows):
    result = {}
    for profile in ("all", *PROFILES):
        group = [r for r in rows if profile == "all" or r["profile"] == profile]
        profiles = result[profile] = {"paired": len(group)}
        for method in METHODS:
            records = [r[method] for r in group]
            detail = [c["summary"] for c in records]
            metrics = profiles[method] = dict(
                price_met=sum(s["original_score"] == s["original_upper"] for s in detail),
                certified=sum(s["certified_best"] for s in detail),
                optimal=sum(s["original_status"] == "optimal" for s in detail),
                beaten=sum(s["original_status"] == "beaten" for s in detail),
                open_original=sum(s["original_status"] == "open" for s in detail),
                max_open_gap=max(s["open_gap"] for s in detail),
                max_gain=max(s["gain"] for s in detail),
                max_affected=max(s["affected"] for s in detail),
                max_certificate_bytes=max(c["bytes"] for c in records),
            )
            for stage in ("planner", "proof", "check"):
                wall = [c["time"][stage + "_s"] for c in records]
                cpu = [c["time"][stage + "_cpu_s"] for c in records]
                metrics[stage] = dict(wall_s=round(sum(wall), 6), cpu_s=round(sum(cpu), 6),
                                      median_s=round(median(wall), 6), max_s=round(max(wall), 6))
        profiles["equal_best"] = sum(r["v0"]["summary"]["best_score"] ==
                                     r["v3"]["summary"]["best_score"] for r in group)
    return result


def paired(problem, certs):
    need(set(certs) == set(METHODS), "Missing paired evidence")
    summaries = [verify(problem, certs[x]["original"], certs[x]) for x in METHODS]
    need(max(s["best_score"] for s in summaries) <= min(s["upper"] for s in summaries),
         "Contradictory independent intervals")
    return summaries


def revision(p, prior, seed):
    """Check that combined applies exactly the same shock to the original planning book."""
    def priority(tag, n):
        return sorted(range(n), key=lambda i:
                      sha256(f"redispatch/{tag}/{seed}/{i}".encode("ascii")).digest())

    absent = priority("staff", len(p["staff"]))[0]
    blocked = sorted(priority("withdraw", p["n"])[:p["n"] * 6 // 100])
    staff = list(p["staff"])
    staff[absent] = dict(staff[absent], minutes=0)
    return dict(p, staff=staff, blocked=blocked, prior=prior, budget=p["budget"] * 80 // 100)

def check(manifest, packed):
    need(manifest["version"] == VERSION and manifest["unit"] == UNIT
         and manifest["disclaimer"] == DISCLAIMER and len(manifest["rows"]) == 30,
         "Unexpected manifest")
    need(sha256(packed).hexdigest() == manifest["archive_sha256"], "Changed evidence archive")
    need(canonical(manifest["summary"]) == canonical(summarize(manifest["rows"])),
         "Inconsistent published summary")
    expected = None
    with GzipFile(fileobj=io.BytesIO(packed), mode="rb") as source:
        for row, (profile, seed, phase) in zip(manifest["rows"], panel(), strict=True):
            need((row["profile"], row["seed"], row["phase"]) == (profile, seed, phase), "Bad panel")
            line = source.readline((16 << 20) + 1)
            need(0 < len(line) <= 16 << 20, "Missing or oversized record")
            case = json.loads(line)
            need(canonical(case) + b"\n" == line and set(case) == {"problem", "certificates"},
                 "Non-canonical archive member")
            p, pair = case["problem"], case["certificates"]
            need(stamp(p) == row["problem_sha256"] and p["n"] == row["n"]
                 and p["n"] == {"smoke": 80, "small": 1000, "standard": 10000}[profile],
                 "Unexpected problem digest or size")
            if phase == "initial":
                need(not p["prior"] and not p["blocked"], "Unexpected carryover")
                expected = revision(p, pair["v0"]["original"]["rows"], seed)
            else:
                need(canonical(p) == canonical(expected), "Wrong initial book or shock")
            paired(p, pair)
            for name in METHODS:
                for key, value in fingerprint(pair[name]).items():
                    need(canonical(row[name][key]) == canonical(value), "Mismatch: " + key)
        need(not source.read(1), "Extra evidence records")
    return manifest["summary"]


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=RESULTS)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args(argv)
    report = json.loads(args.manifest.read_bytes())
    summary = check(report, args.archive.read_bytes())
    print(DISCLAIMER)
    print(json.dumps(summary["all"], ensure_ascii=False))


if __name__ == "__main__":
    main()
