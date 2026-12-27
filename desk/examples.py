"""Generate only public synthetic development examples. Outcomes stored separately."""

import argparse
from pathlib import Path
import json

from .service import PUBLIC_SEEDS, simulate, view, outcomes
from dispatch.engine import prepare
from dispatch.market import SCENARIO, canonical
from dispatch.trial import DISCLAIMER, require

FOLDER = Path(__file__).resolve().parents[1] / "docs" / "desk" / "examples"


def build(folder, create):
    folder = Path(folder)
    if create:
        folder.mkdir(parents=True, exist_ok=False)
    expected = set()
    for seed in PUBLIC_SEEDS:
        book = prepare(seed)
        for scenario in SCENARIO:
            data = simulate(dict(seed=seed, scenario=scenario), prepared=book)
            for suffix, value in (("", view(data)), ("-outcomes", outcomes(data))):
                target = folder / f"{seed}-{scenario}{suffix}.json"
                expected.add(target)
                if create:
                    with target.open("xb") as f:
                        f.write(canonical(value) + b"\n")
                require(
                    canonical(json.loads(target.read_bytes())) == canonical(value),
                    f"{target.name} differs",
                )
            print(seed, scenario, "OK", flush=True)
    require(set(folder.iterdir()) == expected, "Unexpected file list")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    p.add_argument("--folder", type=Path, default=FOLDER)
    print(DISCLAIMER)
    args = p.parse_args()
    build(args.folder, args.create)
