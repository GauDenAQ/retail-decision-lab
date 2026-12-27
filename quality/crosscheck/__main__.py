"""Read stored decisions from the original/replacement directories or a single ZIP."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from .review import inspect
from .storage import INITIAL, NOTICE, parse, require

SNAPSHOT = Path(__file__).with_name("verified.json")


def matches(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(matches(a[k], b[k]) for k in a)
    if type(a) is list:
        return len(a) == len(b) and all(matches(x, y) for x, y in zip(a, b, strict=True))
    if type(a) is float:
        return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-8)
    return a == b


def file_digest(path):
    h = sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Original run root or ZIP")
    parser.add_argument("--amended", type=Path, help="Replacement P03 run root")
    parser.add_argument("--plan", type=Path, help="Committed replacement plan")
    parser.add_argument("--archive-sha256", help="Optional external digest of the complete ZIP")
    parser.add_argument("--first-four", action="store_true", help="Original unaffected groups only")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check-latest", action="store_true")
    opts = parser.parse_args(argv)
    try:
        if opts.first_four:
            require(
                not (opts.write or opts.check_latest or opts.plan), "first four cannot be released"
            )
        else:
            require(opts.plan is not None, "--plan required")
        if opts.archive_sha256:
            require(file_digest(opts.source) == opts.archive_sha256, "archive digest")
        doc = inspect(opts.source, opts.plan or INITIAL, opts.amended, opts.first_four)
        if opts.archive_sha256:
            require(file_digest(opts.source) == opts.archive_sha256, "archive changed")
        if opts.write:
            with SNAPSHOT.open("xb") as stream:
                stream.write(
                    (
                        json.dumps(
                            doc, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2
                        )
                        + "\n"
                    ).encode()
                )
        if opts.write or opts.check_latest:
            require(matches(doc, parse(SNAPSHOT.read_bytes())), "snapshot differs")
        result = {
            k: doc[k]
            for k in (
                "disclaimer",
                "records",
                "clusters",
                "scores",
                "max_abs_score_error",
                "complete",
            )
        }
        result["studies"] = {
            k: {j: v[j]["mean"] for j in ("primary", "worst")} for k, v in doc["studies"].items()
        }
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except Exception as error:
        print(
            json.dumps(
                dict(disclaimer=NOTICE, verified=False, error=str(error)), ensure_ascii=False
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
