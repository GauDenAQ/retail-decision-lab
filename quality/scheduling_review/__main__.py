"""python -B -m quality.scheduling_review {tiny,benchmark,example}"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import NOTICE
from .proof import require
from .replication import benchmark, digest, encode, source, summarize
from .tiny import challenge, check

HERE = Path(__file__).resolve().parent


def stripped(rows):
    return [{k:v for k,v in row.items() if k not in ("wall_s","cpu_s")} for row in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("tiny", "benchmark", "example"))
    parser.add_argument("--record", action="store_true", help="Create a missing reviewer file only")
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if args.task == "example":
        for exchange in (False, True):
            print(json.dumps(challenge(exchange), indent=2))
        return
    load = args.task == "benchmark"
    path = HERE / ("independent.json" if load else "small.json")
    saved = None
    if args.record:
        require(not path.exists(), "Record exists. Default mode re-runs the experiment.")
    else:
        saved = json.loads(path.read_bytes())
        require(saved["disclaimer"] == NOTICE, "Missing notice")
        if load:
            fresh = source()
            require(saved["summary"] == summarize(saved["rows"], fresh), "Review summary")
    observed = benchmark() if load else check()
    if saved is None:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(observed, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
    elif load:
        require(saved["development_sha256"] == observed["development_sha256"] and
                encode(stripped(saved["rows"])) == encode(stripped(observed["rows"])), "Replay mismatch")
    else:
        require(encode(observed) == encode(saved), "Small case mismatch")
    print("recorded" if args.record else "replayed", path.name)
    print(json.dumps(observed["summary" if load else "counts"], ensure_ascii=False, indent=2))
    print(observed["machine"] if load else digest(observed))


if __name__ == "__main__":
    main()

