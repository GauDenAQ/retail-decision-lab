"""Per-call snapshots. No shared state or filesystem access."""
import json
from math import isfinite

from .verify import require


def _shape(x):
    # Check exact Python types before JSON can coerce tuples, booleans or object keys.
    kind = type(x)
    if kind is list:
        for item in x:
            _shape(item)
    elif kind is dict:
        for key, value in x.items():
            require(type(key) is str)
            _shape(value)
    elif kind is float:
        require(isfinite(x))
    else:
        require(x is None or kind is int or kind is str or kind is bool)


def freeze(obj):
    _shape(obj)
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("utf8")


def read_only(fn, *images):
    """Each consumer gets fresh objects and cannot change another consumer's input.

    Check every supplied argument *after* the call, including the last checker.
    Capture the result immediately so no retained reference can change the output.
    """
    values = [json.loads(image) for image in images]
    output = freeze(fn(*values))
    for value, image in zip(values, images, strict=True):
        require(freeze(value) == image)
    return output
