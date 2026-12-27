"""Read-only P09 cross-checker, no network and no optimizer dependencies."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from zipfile import BadZipFile

for env in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS",
            "BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[env] = "1"

from . import NOTICE, require
from .audit import (EVIDENCE, check_old, decode, exact, inputs, manifest, pin, review_days,
                    same, verify_plans)
from .report import diagnosis, mixture, rebuild, stress


def inspect():
    provenance = inputs()
    require({p.name for p in EVIDENCE.iterdir()} ==
            {"plans.json","days.csv","summary.json","manifest.json","traces.zip"},"evidence files")
    grid = exact()
    plans = verify_plans(grid,decode((EVIDENCE/"plans.json").read_bytes()))
    rows, limits, traces = review_days(plans)
    count = check_old(rows)
    summary = rebuild(rows,count,decode((EVIDENCE/"summary.json").read_bytes()))
    cert = manifest(traces,provenance)
    return dict(notice=NOTICE, scope="P09 development review", manifest_sha256_lf=pin(EVIDENCE/"manifest.json"),
                members_sha256=cert["members_sha256"], checks=dict(cases=len(rows),old_rows=count,
                generated_days=len(limits),paired_seeds=20), assignment=stress(grid,plans),
                sensitivity=summary["sensitivity"],mixture=mixture(rows),**diagnosis(rows,limits))


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--plan",action="store_true",help="Verify the mathematical plan only")
    choice.add_argument("--check",action="store_true",help="Also verify the committed review snapshot")
    parser.add_argument("--full", action="store_true",help="Print full verified evidence diagnostics")
    args = parser.parse_args(argv)
    if args.plan:
        grid = exact()
        out = dict(notice=NOTICE,vectors=grid["vectors"],balanced=grid["balanced"],rank=grid["rank"],
                   oracle_units=grid["optimum"],ties=grid["frontier"],maxima=grid["multiplicity"])
    else:
        out = inspect()
        if args.check:
            path = Path(__file__).with_name("review.json")
            same(decode(path.read_bytes()),out,"review snapshot")
        if not args.full:
            out = {k:out[k] for k in ("notice","manifest_sha256_lf","members_sha256","checks",
                                       "sensitivity","posthoc")}
    print(json.dumps(out,ensure_ascii=False,indent=2 if args.full else None,allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError,KeyError,IndexError,TypeError,OSError,EOFError,BadZipFile) as exc:
        raise SystemExit(f"P09 review failed: {exc}") from None
