"""Recompute development JSON without rewriting the saved reference."""
import json

import lab  # noqa: F401
from threadpoolctl import threadpool_limits

from studies.capital.experiment import HERE, NOTICE, check, development
from studies.capital.checks.approximation import study


def replay():
    saved = json.loads((HERE / "development.json").read_text(encoding="utf8"))
    # Compare like with like: tuple names become arrays at the JSON boundary.
    fresh = json.loads(json.dumps(development(), allow_nan=False))
    check(set(fresh) == set(saved), "development schema")
    for key in saved:
        if key != "performance":
            check(fresh[key] == saved[key], f"development mismatch: {key}")
    check(fresh["performance"]["max_json_bytes"] == saved["performance"]["max_json_bytes"],
          "record size")
    check(study() == json.loads((HERE / "checks/bounds.json").read_text(encoding="utf8")),
          "approximation mismatch")
    return fresh["verified_records"]


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        print(NOTICE)
        print("Khớp số liệu phát triển và cận. Số bản ghi", replay())
