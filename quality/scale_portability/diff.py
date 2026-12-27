"""Explain differences after validating both records, with live minus saved signs."""
from hashlib import sha256
import json

from research.stream_bound import PRICES, SCHEDULES, require


def encode(record):
    """Exactly the UTF-8 archive writer's record format, excluding the line ending."""
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf8")


def _record(groups, name, path, before, after):
    if type(after) is type(before) and before == after:
        if type(before) is not float or before.hex() == after.hex():
            return
    entry = groups.setdefault(name, {"count": 0})
    example = {"path": path, "saved": before, "live": after}
    entry["count"] += 1
    entry.setdefault("first", example)
    if type(before) in (int, float) and type(after) in (int, float):
        delta = after - before
        example["delta"] = delta
        if delta < entry.get("most_negative", {}).get("delta", 0):
            entry["most_negative"] = example
        if delta > entry.get("most_positive", {}).get("delta", 0):
            entry["most_positive"] = example


def _walk(groups, name, path, old, live):
    if type(old) is dict:
        require(old.keys() == live.keys(), path + " fields")
        for key, before in old.items():
            _walk(groups, name, path+"."+key, before, live[key])
    elif type(old) is list:
        for j, (before, after) in enumerate(zip(old, live, strict=True)):
            _walk(groups, name, f"{path}[{j}]", before, after)
    else:
        _record(groups, name, path, old, live)


def compare(saved, live):
    """All changing payload fields. Compare offers by membership, not list position."""
    for key in ("seed", "n", "block", "scale", "products", "source_sha256", "schema", "disclaimer"):
        require(saved[key] == live[key], "different identity " + key)
    groups = {}
    for key in ("schedules", "v0_float_k", "bounds", "prefix", "final"):
        _walk(groups, key, key, saved[key], live[key])
    choices = {k: dict(removed=0, added=0) for k in SCHEDULES}
    for j, (a, b) in enumerate(zip(saved["blocks"], live["blocks"], strict=True)):
        for field in ("start", "size", "edges"):
            require(a[field] == b[field], "different offer map")
        for field in ("prices", "terms", "targets"):
            _walk(groups, field, f"blocks[{j}].{field}", a[field], b[field])
        for name, item in choices.items():
            left, right = set(a["picks"][name]), set(b["picks"][name])
            for key, delta in (("removed", left-right), ("added", right-left)):
                if delta:
                    item[key] += len(delta)
                    item.setdefault("first_"+key, {"start": a["start"], "offer": min(delta)})
            if left != right:
                _record(groups, "picks", f"blocks[{j}].picks.{name}",
                        dict(removed=len(left-right)), dict(added=len(right-left)))

    problems = {}
    for kind in ("prefix", "final"):
        a, b = saved[kind], live[kind]
        delta = {k: b[k]-a[k] for k in ("lower_vnd", "upper_vnd", "gap_vnd")}
        problems[kind] = dict(saved=a, live=b, delta=delta)
    old, fresh = encode(saved), encode(live)
    if old != fresh and not groups:
        groups["serialization"] = dict(count=1)
    return dict(seed=saved["seed"], n=saved["n"], block=saved["block"], blocks=len(saved["blocks"]),
                exact=old == fresh, saved_sha256=sha256(old).hexdigest(),
                live_sha256=sha256(fresh).hexdigest(), differences=groups,
                picks=choices, bounds_delta_vnd={k: live["bounds"][k]-saved["bounds"][k] for k in PRICES},
                **problems)
