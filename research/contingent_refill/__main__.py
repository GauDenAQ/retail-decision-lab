"""Read the development ledger, replay a single dispatch, or recompute the entire experiment."""

import argparse
import json
import time

from . import NOTICE, SCENES, report, runner, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Đọc và đối chiếu toàn bộ sổ phát triển")
    group.add_argument("--replay", action="store_true", help="Tính lại tất cả lịch, có thể cần vài phút")
    group.add_argument("--dispatch", type=int, choices=range(1,33), metavar="KỲ",
                       help="Tính lại lịch phải ghé cho một mốc ở kỳ 1–32")
    parser.add_argument("--scene", choices=SCENES, default="base")
    parser.add_argument("--day", type=int, choices=(0,4,7,10), default=0)
    parser.add_argument("--method", choices=verify.RULES, default=report.BOTH)
    args = parser.parse_args()
    started = time.process_time()
    if args.dispatch is not None:
        block = verify.dispatch(args.dispatch, args.scene, args.method, args.day)
        print(json.dumps(dict(notice=NOTICE, **block), ensure_ascii=False))
        return
    if args.replay:
        print(json.dumps(runner.run(), ensure_ascii=False))
    result = report.check_files()
    print(json.dumps(dict(**result, cpu_s=time.process_time()-started), ensure_ascii=False))


if __name__ == "__main__":
    main()
