"""Apply the shared pilot contract to existing development rows, without refitting."""

from pathlib import Path
import csv
import json
from statistics import fmean

from .development import SEEDS, paired
from . import population as p

HERE = Path(__file__).resolve().parent


def grouped(rows):
    if len(rows) != 3 * len(SEEDS):
        raise ValueError("Expected one row per scenario and seed")
    effects = []
    for seed in SEEDS:
        batch = [r for r in rows if int(r["seed"]) == seed]
        if len(batch) != 3 or set(p.SCENARIOS) != {r["scenario"] for r in batch}:
            raise ValueError("Incomplete scenarios")
        if len({(r["input_hash"], r["decisions_hash"]) for r in batch}) != 1:
            raise ValueError("Non-identical plans")
        left = [float(r["candidate"]) for r in batch]
        right = [float(r["reference"]) for r in batch]
        if any(
            abs(a - b - float(r["delta"])) > 1e-7 for a, b, r in zip(left, right, batch)
        ):
            raise ValueError("Unexpected delta")
        effects.append(
            dict(
                seed=seed,
                mean_delta=fmean(a - b for a, b in zip(left, right)),
                worst_delta=min(left) - min(right),
            )
        )
    return dict(
        disclaimer=p.DISCLAIMER,
        stage="development",
        unit=p.UNIT,
        paired={
            k: paired(r[k] for r in effects) for k in ("mean_delta", "worst_delta")
        },
        effects=effects,
    )


if __name__ == "__main__":
    with (HERE / "by_seed.csv").open(encoding="utf8", newline="") as f:
        result = grouped(list(csv.DictReader(f)))
    (HERE / "aggregate.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(p.DISCLAIMER)
    print(result["paired"])
