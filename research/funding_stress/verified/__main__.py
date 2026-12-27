"""Offline application. UTF-8 JSON in and out. No writes and no solver calls."""
import json
import os
import sys

if __name__ == "__main__":
    for key in ("MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "BLIS_NUM_THREADS",
                "NUMEXPR_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[key] = "1"

from .. import NOTICE, SEEDS
from .api import BP, check_all, verify_case
from .contract import LIMIT, decode, published

USAGE = ("example HẠT PHÍ | export HẠT | verify PHÍ < hồ_sơ.json | check  "
         "(hạt 4501–4530, phí 0/25/100/250/500 điểm cơ bản)")


def run(args, stream):
    if args == ["check"]:
        return check_all()
    if args == ["--help"]:
        return dict(notice=NOTICE, usage=USAGE)
    if len(args) == 2 and args[0] == "export" and args[1] in map(str, SEEDS):
        return published(int(args[1]))
    if len(args) == 3 and args[0] == "example" and args[1] in map(str, SEEDS):
        if args[2] in map(str, BP):
            return verify_case(published(int(args[1])), int(args[2]))
    if len(args) == 2 and args[0] == "verify" and args[1] in map(str, BP):
        raw = stream.read(LIMIT+1)
        if len(raw) > LIMIT:
            raise ValueError("Hồ sơ vượt 128 KiB")
        return verify_case(decode(raw), int(args[1]))
    raise ValueError(USAGE)


def main():
    try:
        result = run(sys.argv[1:], sys.stdin.buffer)
        raw = json.dumps(result, allow_nan=False, ensure_ascii=False)
        code = 0
    except (ValueError, OSError, ArithmeticError, RecursionError, KeyError, TypeError) as error:
        raw = json.dumps(dict(notice=NOTICE, error=str(error)), ensure_ascii=False)
        code = 1
    sys.stdout.buffer.write((raw+"\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main())
