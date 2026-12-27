"""Post-hoc checks on public cases only. No changes to historical evaluators."""
from pathlib import Path

from quality.stream_scale_review import DEV, NOTICE, need
from quality.stream_scale_review.records import CASES

HERE = Path(__file__).resolve().parent
KEYS = DEV + CASES
REFERENCE = HERE / "windows.json"


def allowed(key):
    need(type(key) is tuple and all(type(x) is int for x in key) and key in KEYS,
         "outside the 15 public cases")
