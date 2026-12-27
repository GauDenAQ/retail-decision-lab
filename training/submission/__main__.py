"""Run from the trusted repository root. Only grade --own-code executes learner code."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from zipfile import BadZipFile

from .course import NOTICE
from . import evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("new", "grade", "check", "pack", "duplicate"):
        p = sub.add_parser(name, allow_abbrev=False)
        p.add_argument("path")
        if name in ("grade", "check", "pack"):
            p.add_argument("--id", required=True, help="Mã bài từ lệnh new")
        if name == "grade":
            p.add_argument("--own-code", action="store_true", required=True,
                           help="Tôi tự viết, đã đọc và tin cậy student.py. Chỉ chạy trên máy mình.")
        if name in ("grade", "pack", "duplicate"):
            p.add_argument("--out", required=True)
        if name in ("check", "pack"):
            p.add_argument("--seal", required=True, help="Dấu SHA-256 đã giữ ngoài biên nhận")
            p.add_argument("--source", help="So với thư mục bài đang sửa")
    tokens = list(sys.argv[1:] if argv is None else argv)
    flags = [x.partition("=")[0] for x in tokens if x.startswith("--")]
    if len(set(flags)) != len(flags):
        parser.error("Không lặp tham số.")
    a = parser.parse_args(tokens)
    try:
        if a.command == "new":
            result = evidence.new(a.path)
        elif a.command == "grade":
            result = evidence.grade(a.path, a.id, a.out, own_code=a.own_code)
        elif a.command == "check":
            result = evidence.check(a.path, a.id, a.seal, source=a.source)
        elif a.command == "pack":
            result = evidence.pack(a.path, a.id, a.seal, a.out, source=a.source)
        else:
            result = evidence.duplicate(a.path, a.out)
    except (OSError, ValueError, BadZipFile, SyntaxError, RecursionError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"notice": NOTICE, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get("complete") is False)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
