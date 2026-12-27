"""Export the three verified, integer-safe browser examples without proof internals."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from scheduling_app import verify
from scheduling_app.__main__ import _bundle, _read
from scheduling_app.rules import encode, need, reconstruct

FOLDER = Path(__file__).resolve().parent
EXAMPLES = ("exchange", "combined", "open")


def _safe(value):
    if type(value) is int:
        need(abs(value) <= (1 << 53) - 1, "Số vượt giới hạn chính xác của JavaScript.")
    elif type(value) is list:
        for item in value:
            _safe(item)
    elif type(value) is dict:
        for item in value.values():
            _safe(item)
    else:
        need(type(value) in (bool, str, type(None)))


def project(record):
    """The only local server response sent to the browser after running a recipe."""
    summary = verify(record)
    payload = record["payload"]
    problem, context = reconstruct(summary["recipe"], payload["source"], payload["initial"])
    need(encode(context) == encode(summary["context"]))
    screen = payload["screen_evidence"]["proposal"] or payload["v0"]
    plans = {"v0": payload["v0"]["rows"], "v3": payload["v3"]["rows"], "screen": screen["rows"]}
    view = {"summary": summary, "problem": problem, "plans": deepcopy(plans)}
    _safe(view)
    return view


def render():
    cases = {}
    for name in EXAMPLES:
        path = FOLDER.parent / "examples" / name / "result.json"
        view = project(_read(path))
        _bundle(path, view["summary"])
        cases[name] = view
    # Each case is one independent JSON line. No big integers from certificates.
    lines = [json.dumps(k) + ":" + encode(v).decode("utf-8") for k, v in cases.items()]
    data = ",\n".join(lines).replace("<", "\\u003c").replace(">", "\\u003e")
    return '"use strict";\nglobalThis.ScheduleCases = {\n' + data + "\n};\n"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Kiểm mẫu đã dựng, không ghi lại.")
    args = cli.parse_args(argv)
    target = FOLDER / "cases.js"
    output = render()
    if args.check:
        need(target.read_text(encoding="utf-8") == output, "Mẫu giao diện khác hồ sơ đã kiểm.")
    else:
        target.write_text(output, encoding="utf-8", newline="\n")
    print("cases.js khớp ba hồ sơ đã kiểm.")


if __name__ == "__main__":
    main()
