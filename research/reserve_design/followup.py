"""Post hoc sensitivity only. Replay the original design before reporting this extension."""
import argparse
import json
from pathlib import Path
from statistics import fmean

from threadpoolctl import threadpool_limits

from .study import CASES, DEV, FILE, IDS, NOTICE, contrast, probe, summarize

EXTRA = Path(__file__).with_name("followup.json")


def run():
    original = json.loads(FILE.read_text(encoding="utf8"))
    rows = []
    with threadpool_limits(limits=1):
        for seed, archived in zip(DEV, original["rows"], strict=True):
            prior, extra = probe(seed, followup=True)
            if archived != prior:
                raise ValueError("original development replay mismatch")
            rows.append(extra)
    delta = {}
    for name in IDS:
        def average(row):
            return fmean(row["methods"][name]["worlds"][k]["score"] for k in CASES)
        delta[name] = contrast([average(a)-average(b) for a, b in zip(rows, original["rows"])])
    return dict(disclaimer=NOTICE, purpose="post hoc development, same draws",
                change=delta, summary=summarize(rows), rows=rows)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=NOTICE)
    args.add_argument("--save", action="store_true")
    opt = args.parse_args()
    report = run()
    if opt.save:
        with EXTRA.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(report, ensure_ascii=False, sort_keys=True, allow_nan=False,
                               separators=(",", ":")) + "\n")
    elif report != json.loads(EXTRA.read_text(encoding="utf8")):
        raise ValueError("follow-up replay mismatch")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, ensure_ascii=False))
