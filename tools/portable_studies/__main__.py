"""Tạo hoặc kiểm bộ học ngoại tuyến của Retail Decision Lab."""
import argparse
import json
from pathlib import Path
import sys

from .build import build


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="Tệp ZIP bên ngoài docs/")
    cli.add_argument("--with-scale", action="store_true", help="Kèm P01 thử tải đã ghép trong docs/scale/")
    cli.add_argument("--check", action="store_true", help="Chỉ kiểm tệp đã có")
    args = cli.parse_args(argv)
    try:
        result = build(args.out, with_scale=args.with_scale, check=args.check)
    except (OSError, ValueError) as error:
        print("Không xác minh được gói.", error, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
