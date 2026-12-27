"""Print arithmetic witnesses for six development LPs. Never write to the trial tree."""

import argparse
import json
import os
import platform
import re

import numpy as np
import scipy
from threadpoolctl import threadpool_info, threadpool_limits

from . import CASES, NOTICE
from .probe import run


def runtime():
    try:
        from numpy._core._multiarray_umath import __cpu_features__

        features = sorted(k for k, v in __cpu_features__.items() if v)
    except ImportError:
        features = ["unavailable"]
    blas = [
        {
            k: e.get(k)
            for k in (
                "internal_api",
                "version",
                "architecture",
                "num_threads",
                "threading_layer",
            )
        }
        for e in threadpool_info()
        if e["user_api"] == "blas"
    ]
    requested = os.environ.get("OPENBLAS_CORETYPE", "auto")
    return dict(
        system=platform.system(),
        arch=platform.machine(),
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        requested=requested
        if re.fullmatch("[a-zA-Z0-9_-]{1,32}", requested)
        else "custom",
        features=features,
        blas=blas,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="Include all alternate repair orders"
    )
    args = parser.parse_args()
    print(NOTICE, flush=True)
    with threadpool_limits(limits=1):
        print(json.dumps(runtime()), flush=True)
        for seed in CASES:
            bundle = run(seed)
            print(json.dumps(dict(seed=seed, history=bundle["history"])), flush=True)
            for row in bundle["cases"]:
                if not args.full:
                    row["tie"] = row["modes"]["support_tie"]
                    del row["modes"]
                print(
                    json.dumps(row, allow_nan=False, separators=(",", ":")), flush=True
                )


if __name__ == "__main__":
    main()
