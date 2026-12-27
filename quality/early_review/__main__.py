"""Recompute from the original 32 development records. Never writes or draws new seeds."""

import argparse
import json
import time

from .review import HERE, check, equal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Kiểm độc lập 32 kỳ phát triển")
    parser.parse_args()
    started = time.process_time()
    result = check()
    equal(json.loads((HERE/"findings.json").read_text(encoding="utf-8")), result, "bảng cân bằng")
    print(json.dumps({k:v for k,v in result.items() if k != "across_periods"} | {
        "cpu_s":time.process_time()-started}, ensure_ascii=False))


if __name__ == "__main__":
    main()
