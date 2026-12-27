"""Validate RDL-77 merchant records without changing the policy or the record format."""
from math import isfinite

import numpy as np

from research.merchant import METHODS, SCENES, audit as ledger, world
from ..merchant import compare, decide, planning_view
from ..verify import inspect as inspect_v1, require

__all__ = ["audit", "compare", "decide", "planning_view", "run"]
FLOWS = (("gross", "credits"), ("sales", "sales"),
         ("internal", "internal"), ("returned", "returns"))


def _amount(value, label):
    # JSON may encode an integer amount as 50.0. Do not round or truncate.
    require(type(value) in (int, float) and isfinite(value)
            and value >= 0 and value % 50 == 0, label)
    return int(value)


def _reconcile(totals, days, expected, label):
    for field, column in FLOWS:
        where = f"{label}.{field}"
        amount = _amount(totals[field], where)
        require(amount == expected[field], where + " differs from reconstructed flow")
        require(amount == sum(_amount(v, where) for v in days[column]),
                where + " differs from daily " + column)


def _check_totals(record):
    x, hidden = world.prepare(record["seed"])
    tape = world.reveal(x, hidden)
    for scene in SCENES:
        branch = record["worlds"][scene]
        raw = ledger._independent_tapes(tape, scene)
        active, _, _ = ledger._levels(x, raw, tape, scene)
        for name in (*METHODS, "perfect"):
            choice = branch["perfect"] if name == "perfect" else record["choices"][name]
            extra = active[np.arange(len(choice)), choice] & ~active[:, 0]
            # A loop is returned the next day. The last day has no loop
            # (guaranteed by _independent_tapes), so no return leaves the window.
            sales, internal, returned = (int(a[extra].sum(dtype=np.int64)) for a in raw)
            expected = dict(sales=sales, internal=internal, returned=returned,
                            gross=sales + internal + returned)
            _reconcile(branch["methods"][name], branch["daily"][name],
                       expected, f"{scene}.{name}")


def audit(record):
    """First validate the entire original witness, including daily order and shape."""
    errors = inspect_v1(record)
    if errors:
        return errors
    try:
        _check_totals(record)
    except (ValueError, ArithmeticError, KeyError, IndexError, TypeError, AttributeError) as exc:
        return [str(exc)]
    return []


def run(seed):
    record = compare(seed)[1]
    errors = audit(record)
    if errors:
        raise ValueError(errors)
    return record
