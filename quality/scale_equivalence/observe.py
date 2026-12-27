"""Separate observed-input transport proof. No scoring or access to hidden outcomes."""
from __future__ import annotations

from hashlib import sha256

import numpy as np
from quality.stream_scale_review import offers
from quality.stream_scale_review.records import hash_of
from quality.stream_bound_review.review import stream
from research.stream_bound.integer import Block
from research.stream_scale.guard import fingerprint
from . import allowed, need


def raw(a):
    return sha256(np.ascontiguousarray(a).view(np.uint8)).hexdigest()


def grids(a):
    # A complete array must occupy the identical cells of one predeclared grid.
    # Multiplication by 2**32 is exact. Compare the fractional part to exact
    # dyadic cut points, without rounding a large floating-point offset sum.
    need(a.dtype == np.float64 and np.all((0 <= a) & (a <= 1)), "probability domain")
    scaled = np.ldexp(a, 32)
    floor = np.floor(scaled)
    remainder = scaled - floor
    whole = floor.astype("<i8")
    return [raw(whole + (remainder >= q)) for q in (1., .75, .5, .25)]


def signature(d):
    """Capture complete hashes, including unselected edges and all costs."""
    metadata, arrays = {}, {}
    for k, v in sorted(d.items()):
        if isinstance(v, np.ndarray):
            need(not v.dtype.hasobject, "object dtype")
            metadata[k] = [v.dtype.str, v.shape]
            arrays[k] = raw(v)
        else:
            metadata[k] = v
    b = Block.load(d)
    return dict(fingerprint=fingerprint(d), metadata=hash_of(metadata), arrays=arrays,
                cash=raw(b.cash), low=raw(b.low), high=raw(b.high),
                grids={k: grids(d[k]) for k in ("base", "response", "risk")})


def local(key, start):
    allowed(key)
    seed, n, width = key
    need(type(start) is int and 0 <= start <= n - width and start % width == 0, "block")
    d = stream.build_block(start, width, seed, 50)[0]
    sig = signature(d)
    other = offers.rebuild(start, width, seed)
    need(offers.fingerprint(other) == sig["fingerprint"], "local builders disagree")
    return sig


def compare(saved, live):
    """The full hash may change only with an identified, bounded real-valued field."""
    need(saved.keys() == live.keys(), "observation signature keys")
    for key in ("metadata", "low", "high", "cash"):
        need(saved[key] == live[key], "different observation " + key)
    need(saved["arrays"].keys() == live["arrays"].keys(), "array names")
    need(saved["grids"].keys() == live["grids"].keys() == {"risk", "base", "response"}, "grids")
    changed = []
    for name, before in saved["arrays"].items():
        if before != live["arrays"][name]:
            need(name in ("risk", "base", "response", "value"), "unexpected input drift " + name)
            changed.append(name)
    need(bool(changed) == (saved["fingerprint"] != live["fingerprint"]),
         "unexplained observation fingerprint")
    for name, old in saved["grids"].items():
        new = live["grids"][name]
        need(len(old) == len(new) == 4 and any(a == b for a, b in zip(old, new)),
             "no common probability grid " + name)
        need(name in changed or old == new, "unexplained probability grid change")
    return sorted(changed)
