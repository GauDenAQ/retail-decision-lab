"""Command line for the pre-registered P07 appointment experiment."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter, process_time

from . import COUNT, NOTICE
from . import registry


def main(argv=None):
    parser = argparse.ArgumentParser(description="P07 · thử nghiệm xác nhận trên ca giả lập")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("fingerprint", help="In dấu C của mã, giao thức và phụ thuộc")
    run = sub.add_parser("run", help="Đóng kế hoạch hoặc chấm lô đã chốt")
    verify = sub.add_parser("verify", help="Kiểm đủ từng bản ghi mà không giải")
    for cmd in (run, verify):
        cmd.add_argument("--sha256", required=True, help="H · SHA-256 byte kế hoạch")
        cmd.add_argument("--code", required=True, help="C · SHA-256 nguồn")
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--resume", action="store_true")
    run.add_argument("--limit", type=int, default=COUNT, help="Số ca mới tối đa trong pha")
    choice = run.add_mutually_exclusive_group(required=True)
    choice.add_argument("--plan-only", action="store_true", help="Chỉ lập và chốt lịch")
    choice.add_argument("--seal", help="B · dấu toàn bộ lô quyết định trước chấm")
    verify.add_argument("zip", type=Path)
    verify.add_argument("--seal", required=True)
    verify.add_argument("--zip-sha256", help="Dấu tệp ZIP công bố, nếu có")
    args = parser.parse_args(argv)
    try:
        if args.action == "fingerprint":
            print(registry.digest(registry.sources()))
            return 0
        print(NOTICE, flush=True)
        start, cpu = perf_counter(), process_time()
        registry.source_check(args.code)
        if args.action == "run":
            trial = registry.registration(args.plan, args.sha256, args.code)
            from .runner import run as execute
            code, result = execute(trial, args.out, resume=args.resume, plan_only=args.plan_only,
                                   seal=args.seal, limit=args.limit)
            if code == 0:
                result["zip_sha256"] = registry.archive_hash(args.out / "trial.zip")
        else:
            signature = registry.archive_hash(args.zip, args.zip_sha256)
            from .runner import verify as replay
            summary = replay(args.zip, args.sha256, args.code, args.seal)
            result = dict(stage="verified", completed=summary["count"], seal=args.seal,
                          primary=summary["primary"], zip_sha256=registry.archive_hash(args.zip, signature))
            code = 0
        result.update(elapsed_s=perf_counter() - start, cpu_s=process_time() - cpu,
                      peak_bytes=registry.peak_bytes(), notice=NOTICE)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)
        return code
    except (Exception, KeyboardInterrupt) as error:
        reason = str(error) if isinstance(error, ValueError) else type(error).__name__
        print(f"Dừng · {reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
