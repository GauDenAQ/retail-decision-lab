"""Reprice archived actions and inspect the effect of changing the scenario mix."""

import csv
import json
from collections import defaultdict
from fractions import Fraction
from statistics import fmean

from .__main__ import HERE, digest
from .experiment import HOLDOUT, NOTICE, SCENES


def reprice(row, tail=50, redo=50, option=240, move=1):
    """All fees in hundredths. Choices stay fixed, including the reserve purchase."""
    reserve = 0 if row["method"] == "baseline" else option
    exercise = 50 * int(row["moved_60"]) + 30 * int(row["moved_120"])
    fee = reserve + move * exercise + 25 * int(row["backlog"]) + tail * int(row["tail"])
    fee += int(row["repeat_min"]) + redo * int(row["repeat_pending"])
    return (100 * int(row["on_time"]) - fee) / 100


def read(path):
    expected = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    if digest(path.read_bytes()) != expected["csv_sha256_lf"]:
        raise ValueError("Confirmation table changed")
    with path.open(encoding="utf8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    if len(rows) != expected["audited"]:
        raise ValueError("Unexpected row count")
    return rows


def frontier(rows):
    """Intersect affine pairwise advantages over nonnegative repeat penalties."""
    records = defaultdict(list)
    for row in rows:
        records[row["method"]].append(row)
    lines = {}
    for name, sample in records.items():
        fee = Fraction(sum(int(r["repeat_pending"]) for r in sample), len(sample))
        value = sum(Fraction(r["score"]) for r in sample) / len(sample)
        lines[name] = (value + fee/2, fee)
    result = []
    for name, (a, b) in lines.items():
        if any(d == b and c > a for c, d in lines.values()):
            continue
        lower = max([Fraction(0)] + [(c-a)/(d-b) for c, d in lines.values() if d > b])
        upper = min(((c-a)/(d-b) for c, d in lines.values() if d < b), default=None)
        if upper is None or lower <= upper:
            result.append(dict(method=name, start=float(lower),
                               end=None if upper is None else float(upper)))
    return sorted(result, key=lambda r: r["start"])


def analyze():
    rows = read(HERE / "confirmation.csv")
    if any(reprice(r) != float(r["score"]) for r in rows):
        raise ValueError("Price mismatch")
    values = {(int(r["seed"]), r["scenario"], r["method"]): r for r in rows}
    if len(values) != len(rows):
        raise ValueError("Unexpected sample")
    output = {}
    for name in ("delayed", "guard110", "guard115", "old_candidate", "baseline"):
        def delta(seed, scene, **fees):
            return (reprice(values[seed, scene, "proposed"], **fees)
                    - reprice(values[seed, scene, name], **fees))

        by_scene = {k: fmean(delta(s, k) for s in HOLDOUT) for k in SCENES}
        x, y = by_scene["shift"], by_scene["reversal"]
        # Zero regular days. p is the share of true peaks among the two remaining regimes.
        threshold = y / (y - x) if x*y < 0 else None
        schedules = {"default": {}, "free_wait": dict(tail=0), "double_wait": dict(tail=100),
                     "fourfold_redo": dict(redo=200), "double_transfer": dict(option=480, move=2)}
        effect = {tag: round(fmean(delta(s, k, **fees) for s in HOLDOUT for k in SCENES), 6)
                  for tag, fees in schedules.items()}
        output[name] = dict(scenes=by_scene, weights=effect, shift_break_even=threshold)
    return dict(notice=NOTICE, effects=output, original=frontier(rows),
                follow_up=frontier(read(HERE/"repair_confirmation.csv")))


if __name__ == "__main__":
    print(json.dumps(analyze(), ensure_ascii=False, indent=2))
