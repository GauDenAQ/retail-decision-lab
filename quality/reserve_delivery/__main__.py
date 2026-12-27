"""Create or validate one local ZIP. No publication and no extraction."""

import argparse
import json
from pathlib import Path
import sys

from . import NOTICE, InvalidDelivery, Pins
from .archive import build, check


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    create = modes.add_parser("build", help="Đóng gói vào tệp mới và kiểm lại")
    create.add_argument("--folder", required=True, type=Path)
    create.add_argument("--out", required=True, type=Path)
    verify = modes.add_parser("check", help="Đọc trực tiếp ZIP")
    verify.add_argument("--archive", required=True, type=Path)
    verify.add_argument("--archive-sha256", help="Kiểm thêm dấu ZIP đã lưu riêng")
    for op in (create, verify):
        for key in ("plan", "lock", "tail", "summary"):
            op.add_argument(f"--{key}-sha256", required=True)
    opts = parser.parse_args(args)
    try:
        pins = Pins(opts.plan_sha256, opts.lock_sha256, opts.tail_sha256, opts.summary_sha256)
        if opts.command == "build":
            result = build(opts.folder, opts.out, pins)
        else:
            result = check(opts.archive, pins, archive_sha256=opts.archive_sha256)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as error:
        # Avoid echoing paths, arbitrary source content and untrusted member names.
        message = str(error) if isinstance(error, InvalidDelivery) else type(error).__name__
        print(json.dumps(dict(disclaimer=NOTICE, error=message), ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
