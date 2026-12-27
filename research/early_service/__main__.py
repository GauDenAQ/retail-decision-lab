"""Read-only checks by default. Replaying the original development block can take several minutes."""

import argparse
import json
import time

from . import NOTICE, report, runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Tính lại đầy đủ 32 kỳ trước khi kiểm")
    parser.add_argument("--check", action="store_true", help="Đối chiếu bản ghi hiện có")
    args = parser.parse_args()
    start = time.process_time()
    print(NOTICE, flush=True)
    if args.replay:
        print(json.dumps(runner.run(False), ensure_ascii=False))
    print(json.dumps(dict(**report.verify(), cpu_s=time.process_time()-start), ensure_ascii=False))


if __name__ == "__main__":
    main()
