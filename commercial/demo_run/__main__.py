"""Run or verify the ten-minute, local-only, synthetic demonstration."""

import argparse
from decimal import Decimal, InvalidOperation
import re
import sys

from .commands import NOTICE
from .receipt import create, verify
from .show import show


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"Chỉ nhận một {option_string} cho mỗi lần gọi.")
        setattr(namespace, self.dest, values)


def money(value):
    try:
        amount = Decimal(value)
    except InvalidOperation:
        amount = None
    if (amount is None or not amount.is_finite() or not 0 <= amount <= 20 or
            (amount and not float(amount))):
        raise argparse.ArgumentTypeError("Quỹ P01 từ 0 đến 20 nghìn đồng/hồ sơ, ví dụ 1.75.")
    return float(amount) if amount else 0.0


def main(args=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Trình diễn 5 lượt cục bộ. " + NOTICE, allow_abbrev=False)
    parser.add_argument("--seed", action=Once, type=int, help="Hạt dùng chung, mặc định 42 khi chạy mới.")
    parser.add_argument("--budget", action=Once, type=money, metavar="N",
                        help="Riêng P01, 0–20 nghìn đồng/hồ sơ. Mặc định 2.5.")
    parser.add_argument("--verify", action=Once, metavar="FILE", help="Kiểm đúng runs/<mã phiên>/receipt.json.")
    parser.add_argument("--sha256", action=Once, help="SHA-256 ghi riêng, chỉ dùng với --verify.")
    opts = parser.parse_args(args)
    if opts.sha256 is not None and (not opts.verify or not re.fullmatch("[0-9a-f]{64}", opts.sha256)):
        parser.error("--sha256 cần --verify và đúng 64 chữ số hex thường.")
    if opts.seed is not None and not 0 <= opts.seed < 2**64:
        parser.error("--seed phải là số nguyên từ 0 đến 18446744073709551615.")

    def progress(message):
        print(message, flush=True)

    progress(NOTICE)
    try:
        if opts.verify is not None:
            result = verify(opts.verify, progress, seed=opts.seed, budget=opts.budget,
                            sha256=opts.sha256)
        else:
            result = create(42 if opts.seed is None else opts.seed, opts.budget, progress)
        show(*result)
    except KeyboardInterrupt:
        print("Đã ngắt. Chưa hoàn tất kiểm tra.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"KHÔNG ĐẠT · {type(exc).__name__} · {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
