"""Portable reference for platform-dependent transcendental functions.

Exact source checks and original Windows raw hashes remain separate.
This is a compatibility oracle written after observing divergent Linux runs.
"""

from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).parent
DEN = 2**32
PAD = 2**-46


def digest(data):
    return sha256(
        json.dumps(
            data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def stable(value):
    if type(value) is float:
        return ["number", round(value * DEN)]
    if type(value) in (list, tuple):
        return [stable(v) for v in value]
    if type(value) is dict:
        return {str(k): stable(v) for k, v in value.items()}
    return value


def journey(data, record):
    remaining = {
        k: v for k, v in record.items() if k not in ("world_hash", "public_hash", "input_hash")
    }
    return dict(inputs=digest(stable(data[:2])), decisions=digest(stable(remaining)))


def noise(seed):
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(57, 0)))
    return rng.standard_normal((10_000, 3, 12))


def project(x, edges):
    flat = x.ravel()
    if flat.size != 360000 or not np.isfinite(x).all():
        raise ValueError("Noise tensor")
    # Values very close to rounding boundaries are checked directly and separately.
    y = np.rint(flat * DEN)
    for index, v in edges:
        if abs(flat[index] - v) > PAD:
            raise ValueError("Noise near boundary")
        y[index] = 0
    return sha256(y.astype("<i8").tobytes()).hexdigest()


def vector(x):
    near = np.abs(x.ravel() * DEN % 1 - 0.5) <= PAD * DEN
    edges = [[int(i), float(x.ravel()[i])] for i in np.where(near)[0]]
    return dict(
        edges=edges, units=project(x, edges), raw=sha256(x.astype("<f8").tobytes()).hexdigest()
    )


def reference():
    return json.loads((HERE / "values.json").read_bytes())


def check_noise(seed, x, saved):
    sample = reference()["noise"][str(seed)]
    if sample["raw"] != saved or project(x, sample["edges"]) != sample["units"]:
        raise ValueError("Original or portable noise fingerprint mismatch")
    return sample["raw"]


def require_exact():
    return sys.platform == "win32"


def create(path):
    from quality.customer_review.shared import J_CASES, journey_ids, J, indexed
    from quality.customer_review.journey_replay import inputs
    from research.journey import api
    from quality.trial_review import panel

    if not require_exact():
        raise ValueError("Generate only on the original platform")
    doc = dict(noise={}, journey={}, notice=panel.NOTICE)
    for i, r in zip(panel.SEEDS, panel.read()["traces"], strict=True):
        exact = vector(noise(i))
        if r["noise_hash"] != exact["raw"]:
            raise ValueError("Windows source noise fingerprint differs")
        doc["noise"][i] = exact
    for phase in ("develop", "confirm"):
        header = indexed(J / phase / "days.csv", "index", "scenario")
        for i, s in enumerate(journey_ids(phase)):
            data = inputs(s)
            result = {}
            for scenario in J_CASES:
                record = api.run(s, scenario)
                raw = header[str(i), scenario]
                if (disk := digest(record)) != raw["record_hash"] or any(
                    raw[k] != record[k] for k in ("world_hash", "input_hash", "public_hash")
                ):
                    raise ValueError(f"Windows journey differs for {s}")
                result[scenario] = dict(
                    **journey(data, record),
                    record=disk,
                    **{k: record[k] for k in ("world_hash", "input_hash", "public_hash")},
                )
            doc["journey"][str(s)] = result
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(doc, f, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(panel.NOTICE)
    print("Windows raw fingerprints validated.", path)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    create(p.parse_args().output)
