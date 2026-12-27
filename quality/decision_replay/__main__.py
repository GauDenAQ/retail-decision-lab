"""Read-only verification of 20 published scenario pairs in portfolio-100.zip."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from zipfile import BadZipFile

from .archive import ARCHIVE, portfolio, published
from .evidence import HERE, Invalid, NOTICE, decode, require, sha

PINS = {
    "results.json": "10182112c915f72c324cef19df84c7e7ccb295319f221113e6e55c38127e0d22",
    "composition.json": "dc24c9b27631820d52694ce1cf7cbe90f4ae56915652da6f18e9c64a564a2403",
}


def mismatch(expected, observed, path="$"):
    """Describe the first difference. Display only pinned keys and numerical values."""
    if type(expected) is not type(observed):
        return path + " type"
    if isinstance(expected, dict):
        if expected.keys() != observed.keys():
            return path + " fields"
        for key in sorted(expected):
            error = mismatch(expected[key], observed[key], path + "." + key)
            if error:
                return error
    elif isinstance(expected, list):
        if len(expected) != len(observed):
            return path + " length"
        for index, (a, b) in enumerate(zip(expected, observed, strict=True)):
            error = mismatch(a, b, f"{path}[{index}]")
            if error:
                return error
    elif type(expected) in (int, float):
        if expected != observed or (type(expected) is float and expected.hex() != observed.hex()):
            return f"{path} expected={expected!r} observed={observed!r}"
    elif expected != observed:
        return path
    return None


def validate(name, stored, recomputed):
    require(sha(stored) == PINS[name], name + " reference SHA-256")
    if stored != recomputed:
        where = mismatch(decode(stored), decode(recomputed)) or "serialization"
        raise Invalid(f"{name} differs from replay at {where}")


def verify(path, source_zip=None):
    # Delay NumPy import until after single-thread restrictions are in effect.
    for key in ("OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "MKL_NUM_THREADS",
                "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
        os.environ[key] = "1"
    from .check import evaluate, encode

    reference = published(source_zip)
    with portfolio(path) as source:
        result, mix = evaluate(reference, source)
    for name, record in (("results.json", result), ("composition.json", mix)):
        validate(name, (HERE / name).read_bytes(), encode(record))
    return {
        "notice": NOTICE,
        "status": "MATCH",
        "source_commit": result["source_commit"],
        "portfolio_sha256": ARCHIVE["sha256"],
        "verified": PINS,
        "pairs": result["pairs"],
        "total_published_pairs": result["total_published_pairs"],
        "scored": result["schedules"],
        "ledger_fields": result["ledger_fields"],
        "summary": {
            p: {
                "pairs": item["summary"]["pairs"],
                "unit": item["summary"]["unit"],
                "reference": item["summary"]["comparator"],
                "mean_delta_k": item["summary"]["paired_k"][item["summary"]["comparator"]]["mean"],
            }
            for p, item in result["projects"].items()
        },
        "p01_post_hoc_common_delta_k": mix["common_mean_delta_k"],
        "p01_post_hoc_different_reach_delta_k": mix["different_reach_mean_delta_k"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="Local copy of portfolio-100.zip v2.4.0")
    parser.add_argument("--source-zip", type=Path, help="Optional pinned git archive instead of this checkout")
    parser.add_argument("--check", action="store_true", required=True,
                        help="Verify published records and require both exact result files")
    args = parser.parse_args(argv)
    try:
        output = verify(args.archive, args.source_zip)
    except (Invalid, KeyError, OSError, BadZipFile, ValueError, ArithmeticError, ImportError) as err:
        reason = str(err) if isinstance(err, Invalid) else type(err).__name__
        print(json.dumps({"notice": NOTICE, "status": "FAILED", "reason": reason},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(output, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
