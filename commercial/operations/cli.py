"""Offline synthetic workshop. Reject unrecognized input without echoing values."""
import lab  # noqa: F401  -- single-thread defaults and project import path

import json
import re
import sys

from .api import run
from .source import NOTICE, Request
from .report import HERE, render
from .summary import certificate
from .verify import require


class Usage(Exception):
    pass


def parse(args):
    if not args or args[0] not in ("check", "compare", "report", "verify", "suite"):
        raise Usage()
    command = args[0]
    if command in ("report", "verify", "suite"):
        if len(args) != 1:
            raise Usage()
        return command, None
    fields = {}
    i = 1
    while i < len(args):
        option, eq, value = args[i].partition("=")
        if option not in ("--seed", "--calendar", "--scenario", "--fixture") or option[2:] in fields:
            raise Usage()
        if not eq:
            i += 1
            if i >= len(args):
                raise Usage()
            value = args[i]
        if option == "--seed":
            if not re.fullmatch("[0-9]{4}", value):
                raise Usage()
            value = int(value)
        fields[option[2:]] = value
        i += 1
    try:
        return command, Request(**fields)
    except ValueError:
        raise Usage() from None


def emit(body):
    print(json.dumps({**body, "disclaimer": NOTICE}, ensure_ascii=False, allow_nan=False,
                     sort_keys=True))


def main(argv=None):
    try:
        command, request = parse(sys.argv[1:] if argv is None else argv)
        if command == "report":
            print(render(), end="")
        elif command == "verify":
            require((HERE/"REPORT.md").read_text(encoding="utf8") == render())
            emit(dict(status="REPORT_MATCH"))
        elif command == "suite":
            cert = certificate()
            require(json.loads((HERE/"CHECKS.json").read_bytes()) == cert)
            emit(dict(status="SUITE_MATCH", **cert))
        else:
            response = run(request, compare=command == "compare")
            emit(response)
            return 0 if response["status"] == "READY" else 1
        return 0
    except Usage:
        emit(dict(status="INVALID_REQUEST",
                  feedback="Chỉ dùng check hoặc compare với --fixture clean|dirty|overload, "
                  "--scenario base|shift, --calendar night|studio, --seed 3401..3430. "
                  "Các lệnh report, verify và suite không nhận tham số."))
        return 2
    except Exception:
        # No traceback, paths or raw exception text on either output stream.
        emit(dict(status="STOP", feedback="Không thể đối soát. Dừng và kiểm tra bản cài đặt."))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
