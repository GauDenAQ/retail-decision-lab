"""Adapter retaining the frozen Journey decisions and all unrelated metrics."""
from copy import deepcopy

import lab  # noqa: F401
from research.journey import api as old
from . import VERSION


def revised(original):
    record = deepcopy(original)
    decision = record["decisions"]["candidate"]
    tickets = {i for i,_ in decision["reserved"]}
    record["methods"]["candidate"]["reallocated"] = sum(
        i not in tickets for i,_,_ in decision["later"])
    record["revision"] = VERSION
    return record


def audit(record):
    """Check the changed metric first. Translate only that field for frozen validation."""
    try:
        if type(record) is not dict or record.get("revision") != VERSION:
            return ["revision"]
        candidate = record["decisions"]["candidate"]
        new = {r[0] for r in candidate["later"]} - {r[0] for r in candidate["reserved"]}
        given = record["methods"]["candidate"]["reallocated"]
        if type(given) is not int or given != len(new):
            return ["candidate.reallocated"]
        source = deepcopy(record)
        del source["revision"]
        if not candidate["reserved"]:
            source["methods"]["candidate"]["reallocated"] = 0
        return old.audit(source)
    except (ValueError, TypeError, ArithmeticError, IndexError, KeyError, AttributeError) as e:
        return [str(e)]


def run(seed, scenario, n=180, caps=(75,75)):
    record = revised(old.run(seed, scenario, n=n, caps=caps))
    errors = audit(record)
    if errors:
        raise ValueError(errors)
    return record

