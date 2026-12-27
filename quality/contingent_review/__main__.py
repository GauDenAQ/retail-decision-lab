"""Review a single development archive without changing any file."""
import argparse
import json
import sys
import time

from . import NOTICE, audit, compare


def main():
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", help="Đối chiếu sổ và các báo cáo, mặc định")
    parser.add_argument("--solve", action="store_true", help="Thêm bước tự dựng lại mọi lịch mới")
    parser.add_argument("--verbose", action="store_true", help="Báo tiến độ từng kỳ qua stderr")
    args = parser.parse_args()
    start, cpu = time.perf_counter(), time.process_time()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    def progress(i, count, elapsed):
        if args.verbose:
            print(f"{i}/32 | {count} | {elapsed:.2f} s", file=sys.stderr, flush=True)
    try:
        records, count = audit.review(solve=args.solve, progress=progress)
        report = compare.check_public(records, audit.load())
        lines, facts = compare.diagnostic(records, report)
        compare.compare_files(lines, facts)
        result = dict(notice=NOTICE, verified=True, schedules=facts["schedules"],
                      machine_days=facts["schedules"]*180*14, trace_blocks=facts["schedules"]*4,
                      independently_solved=bool(args.solve), distinct_solves=count,
                      new_blocks_checked_by_solver=32*9*3*4 if args.solve else 0,
                      sha256=audit.PIN, ranking_first=facts["top"],
                      gate=facts["at_least_29_everywhere"])
    except Exception as err:
        result = dict(notice=NOTICE, verified=False, error=f"{type(err).__name__} {err}")
    result.update(seconds=round(time.perf_counter()-start, 3), cpu_s=round(time.process_time()-cpu, 3))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return int(not result["verified"])


if __name__ == "__main__":
    raise SystemExit(main())
