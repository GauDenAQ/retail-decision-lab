"""Closed service boundary. Only a synthetic request, never a user data object."""
from dataclasses import asdict
import json

from .engine import METHODS_IN_SCOPE, dispatch
from .gate import prepare
from .metrics import measure
from .source import NOTICE, Request
from .snapshot import freeze, read_only
from .verify import audit, check_actions, require, studio_match


def run(request: Request, compare: bool = False) -> dict:
    if type(request) is not Request or type(compare) is not bool:
        raise ValueError("closed interface")
    request = Request(**asdict(request))
    gate, normal, history, flags = prepare(request)
    record = freeze(dict(disclaimer=NOTICE, request=asdict(request), **gate))
    if gate["status"] != "READY" or not compare:
        return json.loads(record)
    # Keep an immutable, typed wire image. Never pass the accepted source to a policy
    # or scorer. Each method receives its own copy, including the history matrix.
    source = freeze(dict(jobs=normal["jobs"], staff=[p["skill"] for p in normal["staff"]],
                         history=history, rework_delay=12, long_wait=120))
    jobs = freeze(normal["jobs"])
    old_people, old_ledger = freeze(normal["staff"]), freeze(normal["visits"])
    verified = {}
    for method in METHODS_IN_SCOPE:
        data = json.loads(source)
        result = dispatch(data, flags.__getitem__, request.calendar, method)
        require(type(result) is tuple and len(result) == 3)
        people, ledger, actions = map(freeze, result)
        require(freeze(data) == source)
        if method == "baseline":
            require(people == old_people and ledger == old_ledger)
        # Never carry a mutable object from one consumer to another, including
        # the verifier. Flags are an immutable tuple of built-in booleans.
        m = read_only(measure, jobs, ledger)
        read_only(lambda q, p, v, s: audit(q, p, v, flags, s, method, request.calendar),
                  jobs, people, ledger, m)
        read_only(lambda q, p, v, a: check_actions(q, p, v, a, method),
                  jobs, people, ledger, actions)
        if request.calendar == "studio":
            read_only(lambda d, a, p, s: studio_match(d, flags, method, a, p, s),
                      source, actions, people, m)
        verified[method] = m
    metrics = {name: json.loads(blob) for name, blob in verified.items()}
    baseline = metrics["baseline"]["on_time"]
    for m in metrics.values():
        m["delta_cases"] = m["on_time"] - baseline
        m["delta_pp"] = round(100*m["delta_cases"]/750, 6)
    return dict(**json.loads(record), methods=metrics, matched_baseline=True,
                matched_studio=request.calendar == "studio")
