"""Print one JSON report. Exit nonzero if any live result cannot be explained."""
import json
import sys

from .check import run

if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("No custom cases. Public development only.")
    result = run()
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    raise SystemExit(0 if result["ok"] else 1)
