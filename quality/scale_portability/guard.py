"""Keep the two-pass optimizer and every validator scan on observed inputs."""
from hashlib import sha256
import json
from unittest.mock import patch

from research.stream_bound import config, require, trial

import numpy as np


def observed_hash(block):
    """Digest every observed field, including dtype, shape and eligibility."""
    h = sha256()
    for name, value in sorted(block.items()):
        if isinstance(value, np.ndarray):
            require(not value.dtype.hasobject, "object array in observation")
            meta = [name, value.dtype.str, value.shape]
            raw = value.tobytes(order="C")
        else:
            meta = [name, type(value).__name__, value]
            raw = b""
        h.update(json.dumps(meta, ensure_ascii=True, allow_nan=False,
                            separators=(",", ":"), sort_keys=True).encode("ascii"))
        h.update(b"\0")
        h.update(raw)
    return h.hexdigest()


class Observed:
    """Never carry the second member of the original tuple."""

    __slots__ = "_data", "_refuse", "_read"

    def __init__(self, data, refuse, read):
        self._data, self._refuse, self._read = data, refuse, read

    def __getitem__(self, pos):
        if type(pos) is not int or pos != 0:
            self._refuse("latent access")
        self._read()
        return self._data


def guarded(key, passes, operation):
    """Run one operation with exactly the prescribed sequence of block reads."""
    config(*key)
    require(type(passes) is int and passes in (1, 2), "locked passes only")
    seed, n, block = key
    starts = [(k, min(n-k, block), seed, 50) for k in range(0, n, block)]
    expected = starts * passes
    opened, reads, digests, denied = [], [], [], []
    stream = trial.stream
    original = stream.build_block

    def refuse(reason):
        denied.append(reason)
        raise ValueError(reason)

    def no_score(*args, **kwargs):
        refuse("forbidden scorer")

    def watch(start, size, seed, products=50):
        index = len(opened)
        args = (start, size, seed, products)
        if index >= len(expected) or args != expected[index] or any(type(x) is not int for x in args):
            refuse("block order or count")
        opened.append(args)
        observed = original(*args)[0]
        digests.append(observed_hash(observed))
        return Observed(observed, refuse, lambda: reads.append(index))

    with patch.object(stream.model, "evaluate", no_score), patch.object(stream, "build_block", watch):
        result = operation()
    require(not denied, "attempted forbidden access")
    require(opened == expected and reads == list(range(len(expected))), "incomplete observed passes")
    first = digests[:len(starts)]
    require(digests == first * passes, "observed block drift between passes")
    return result, sha256("".join(first).encode("ascii")).hexdigest()
