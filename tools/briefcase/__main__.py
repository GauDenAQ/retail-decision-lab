"""Tạo hoặc kiểm bộ thuyết trình Retail Decision Lab từ bản nguồn đã công bố."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

from .build import build


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", required=True, type=Path, help="Tệp ZIP ngoài docs/")
    parser.add_argument("--check", action="store_true", help="Chỉ kiểm tệp ZIP đã có")
    args = parser.parse_args(argv)
    try:
        info = build(args.out, check=args.check)
    except (ValueError, OSError, KeyError, TypeError, BadZipFile) as exc:
        print("Không xác minh được bộ thuyết trình.", exc, file=sys.stderr)
        return 1
    print(json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
