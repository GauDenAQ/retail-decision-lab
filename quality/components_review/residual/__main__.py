"""Measure or verify post-hoc certificates for the six originally open cases."""

# ruff: noqa: E402
import argparse
import json
import os
import platform
from time import perf_counter

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

import numpy
import scipy

from .. import NOTICE, market, panel
from ..certificate import stamp
from ..oracle import need
from .capture import BOOK, HERE, grid, key, subject
from .proof import verify
from .reduction import reduce

OUTPUT = HERE / "certificates.json"


def peak():
    if os.name == "nt":
        import psutil

        return round(psutil.Process().memory_info().peak_wset / 2**20, 4)
    import resource

    k = 2**20 if platform.system() == "Darwin" else 1024
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / k, 4)


def fingerprint():
    return {
        f.name: panel.digest(f)
        for f in [
            *sorted(HERE.glob("*.py")),
            BOOK,
            panel.HERE / "market.json",
            panel.HERE / "evidence.json",
            panel.REPORT,
        ]
    }


def run(saved=None):
    cases = grid()
    before = fingerprint()
    raw = panel.read(BOOK)
    names = {key(r) for r, _ in cases}
    need(
        set(raw) == {"cases", "disclaimer"}
        and set(raw["cases"]) == names
        and raw["disclaimer"] == NOTICE,
        "Capture mismatched",
    )
    if saved is not None:
        need(
            saved["source"] == before
            and saved["disclaimer"] == NOTICE
            and saved["unit"] == panel.UNITS
            and set(saved["proofs"]) == names
            and set(saved["checks"]) == names,
            "Record identity",
        )
    checks, proofs, timing = {}, {}, {}
    for r, base in cases:
        code = key(r)
        prior = raw["cases"][code]
        t = perf_counter()
        p, source = subject(r, prior["prior"], with_source=True)
        x = prior["plan"]
        need(stamp(x) == r["v3"]["plan_sha256"] and market.evaluate(p, x) == base, "Incumbent")
        prep = perf_counter() - t
        if saved is None:
            from .search import suggest

            t = perf_counter()
            proof = suggest(p, x, reduce(p, x))
            search = perf_counter() - t
        else:
            proof = saved["proofs"][code]
            search = None
        t = perf_counter()
        result = verify(p, x, proof, source=source)
        verification = perf_counter() - t
        if saved is not None:
            need(stamp(result) == stamp(saved["checks"][code]), "Unexpected calculation")
        proofs[code] = proof
        checks[code] = result
        item = dict(
            prepare_s=round(prep, 6),
            search_s=round(search, 6) if search is not None else None,
            verify_s=round(verification, 6),
            peak_mib=peak(),
        )
        timing[code] = item
        print(code, result["score"], result["delta"], result["changed"], item, flush=True)
    need(fingerprint() == before and grid() == cases, "Source changed")
    return dict(
        disclaimer=NOTICE,
        unit=panel.UNITS,
        source=before,
        checks=checks,
        proofs=proofs,
        versions=dict(
            python=platform.python_version(),
            numpy=numpy.__version__,
            scipy=scipy.__version__,
            os=platform.system(),
        ),
        timing=timing,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    for flag in ("write", "check", "rebuild"):
        mode.add_argument("--" + flag, action="store_true")
    args = cli.parse_args()
    print(NOTICE, flush=True)
    if args.write and OUTPUT.exists():
        raise FileExistsError("Post-hoc certificates already recorded")
    data = run(panel.read(OUTPUT) if args.check else None)
    if args.write:
        with OUTPUT.open("x", encoding="utf-8", newline="\n") as file:
            json.dump(
                data,
                file,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
            file.write("\n")


if __name__ == "__main__":
    main()
