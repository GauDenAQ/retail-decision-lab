"""Test-only serialization, independent of application helpers."""
import json
import os
from pathlib import Path

import numpy as np


def _native(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x).__name__)


def plain(item):
    return json.loads(json.dumps(item, default=_native, allow_nan=False))


def persisted(tmp_path, name, item):
    destination = Path(os.getenv("RDL_REVIEW_OUT", tmp_path)) / name
    with destination.open("x", encoding="utf-8") as fh:
        json.dump(item, fh, ensure_ascii=False, allow_nan=False, default=_native)
    return json.loads(destination.read_text(encoding="utf-8"))


def config(module, profile="smoke"):
    n = getattr(module, "SIZES", {}).get(profile, {"tiny": 3, "smoke": 80}[profile])
    assert n <= 1000, "Reviewers only run small cases."
    cfg = dict(getattr(module, "DEFAULTS", {}))
    cfg.update({key: control[1] for key, control in module.CONTROLS.items()})
    cfg.update(profile=profile, n=n)
    return cfg
