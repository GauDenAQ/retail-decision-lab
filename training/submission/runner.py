"""Child process for the explicitly trusted author's local grade command only.

The subprocess keeps submissions out of the parent namespace. It is not a sandbox.
"""

import contextlib
from copy import deepcopy
import json
import os
import sys


def _observe(assign, case):
    before = case["values"]
    data = deepcopy(before)
    try:
        choice = assign(data, tuple(case["capacities"]))
    except Exception:
        return {"issue": "exception", "choice": None}
    unchanged = (
        len(before) == len(data) and
        all(type(row) is list and len(row) == 2 and all(type(x) is int for x in row)
            for row in data) and before == data
    )
    if not unchanged:
        return {"issue": "mutation", "choice": None}
    if (type(choice) is not list or len(choice) != len(data) or
            not all(type(x) is int and x in (-1, 0, 1) for x in choice)):
        return {"issue": "format", "choice": None}
    return {"issue": None, "choice": choice.copy()}


def main():
    if sys.argv[1:] != ["--own-code"]:
        raise SystemExit("Chỉ dùng qua training.submission grade cho mã của chính mình.")
    request = json.load(sys.stdin)
    scope = {"__name__": "__assignment__", "__file__": "student.py"}
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        # Only the precise source snapshot explicitly attested by its author is executed.
        # The parent's checks, archives and verification paths never call this worker.
        exec(compile(request["source"], "student.py", "exec"), scope)
        if not callable(scope.get("assign")):
            raise ValueError("Thiếu hàm assign.")
        results = [_observe(scope["assign"], case) for case in request["cases"]]
    print(json.dumps(results, allow_nan=False))


if __name__ == "__main__":
    main()
