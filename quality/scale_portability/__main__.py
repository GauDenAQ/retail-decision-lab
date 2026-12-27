"""Read-only portability command. Select the math backend before starting Python."""
import argparse
import json
import sys

from .replay import diagnose


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--reference", action="store_true",
                        help="Yêu cầu OpenBLAS Haswell và hồ sơ giống bản lưu từng byte")
    args = parser.parse_args(argv)
    result = diagnose(args.reference)
    if result["warning"]:
        print(f'WARNING [{result["status"]}] {result["warning"]}', file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
    return int(not result["ok"])


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
