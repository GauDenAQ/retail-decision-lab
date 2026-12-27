"""Single-thread CLI for the development-only P09 study."""
import argparse
import json
import os
import sys
import time
import zipfile

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

from threadpoolctl import threadpool_limits
from .experiment import DISCLAIMER, plan
from . import archive
from retail_lab.engine import resources


def run(argv=None):
    parser = argparse.ArgumentParser(description=DISCLAIMER, allow_abbrev=False)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--plan", action="store_true", help="Tính lịch từ dự báo và nhân sự")
    actions.add_argument("--check", action="store_true", help="Đối chiếu toàn bộ sổ đã lưu")
    actions.add_argument("--record", action="store_true", help="Ghi sổ một lần, không ghi đè")
    actions.add_argument("--case", nargs=3, metavar=("SEED", "DELTA", "POLICY"))
    parser.add_argument("--full", action="store_true", help="In cả lịch và nhật ký của --case")
    tokens = list(sys.argv[1:] if argv is None else argv)
    if any(tokens.count(x) > 1 for x in ("--plan", "--check", "--case", "--record", "--full")):
        parser.error("Không lặp tham số")
    args = parser.parse_args(tokens)
    if args.full and not args.case:
        parser.error("--full chỉ dùng với --case")
    start, cpu = time.perf_counter(), time.process_time()
    with threadpool_limits(limits=1):
        if args.plan:
            out = plan()
        elif args.case:
            seed, delta, label = args.case
            out = archive.one(int(seed), int(delta), label, full=args.full)
        else:
            summary = archive.record() if args.record else archive.panel(archive.OUT)
            out = dict(notice=DISCLAIMER, verified_traces=300, legacy_matches=summary["legacy"]["identical"],
                       unit=summary["unit"], sensitivity=summary["sensitivity"],
                       mean_by_delta={d: {k: p["mean"]["on_time"] for k, p in v["policies"].items()}
                                      for d, v in summary["scenarios"].items()})
    return dict(out, ok=True, wall_s=round(time.perf_counter()-start, 3),
                cpu_s=round(time.process_time()-cpu, 3), peak_mib=resources()["process_peak_MiB"])


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        output = run(argv)
    except (ValueError, ArithmeticError, OSError, LookupError, TypeError, RuntimeError,
            zipfile.BadZipFile) as exc:
        output = dict(notice=DISCLAIMER, ok=False, error=type(exc).__name__,
                      detail=str(exc) if isinstance(exc, ValueError) else "Không thể kiểm hồ sơ")
    print(json.dumps(output, ensure_ascii=False, allow_nan=False))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
