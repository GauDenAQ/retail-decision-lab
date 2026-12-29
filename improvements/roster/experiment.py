"""Paired replays. Do not expose data, seeds, scenario or labels to the policies."""

from time import perf_counter_ns, process_time_ns

from pilots.shifts.events import simulate
from pilots.shifts.planning import METHODS, review
from pilots.shifts.world import NOTICE, generate
from studies.queueing.inputs import fingerprint, make_world

from . import policy
from .audit import check
from .engine import run

SCENES = ("base", "shift", "reversal")
DEVELOP = range(4301, 4331)
HOLDOUT = range(287000001, 287000081)


def delayed(counts, first):
    return review("delayed", counts, [], first)


def stream(seed, scenario, stress):
    data, hidden, _, signature = generate(seed, scenario)
    if stress:
        # Common random numbers: retain every original reveal. The extra 12 percentage
        # points are unannounced, so all planners retain their archived 16% forecast.
        _, truth = make_world(750, seed)
        hidden = tuple(bool(u < .28) for u in truth["u"])
        signature = fingerprint([data, hidden, "RDL-287.28"])
    return data, hidden, signature


CONTROLS = (*METHODS, "blend", "guard90", "guard110", "guard115")
ROUTES = {
    "blend": (delayed, policy.rescue),
    "guard90": (policy.transfer, policy.rescue),
    "guard110": (policy.transfer, policy.rescue110),
    "guard115": (policy.transfer, policy.rescue115),
    "proposed": (policy.transfer, policy.proposed),
    "gate_only": (policy.transfer, policy.edf),
    "rank_only": (delayed, policy.proposed),
    "earlier": (policy.earlier, policy.proposed),
    "guard120": (policy.transfer, policy.rescue120),
    "old_rank": (policy.transfer, policy.urgency),
    "no_credit": (policy.transfer, policy.no_credit),
}


def evaluate(name, data, hidden):
    if name in METHODS:
        return simulate(data, hidden.__getitem__, name)
    return run(data, hidden.__getitem__, *ROUTES[name])


def paired(seed, scenario, phase, timing):
    stress = phase == "stress"
    names = (*CONTROLS, "proposed")
    if phase == "development":
        names = (*METHODS, *ROUTES)
    if stress:
        names = ("delayed", "guard90", "guard110", "guard115", "proposed")
    data, hidden, signature = stream(seed, scenario, stress)
    # Counterbalance implementation order across seeds. Timing excludes validation.
    offset = seed % len(names)
    traces, outcomes = {}, {}
    for name in names[offset:] + names[:offset]:
        cpu0, wall0 = process_time_ns(), perf_counter_ns()
        log, metrics = evaluate(name, data, hidden)
        wall, cpu = perf_counter_ns() - wall0, process_time_ns() - cpu0
        timing.append((name, wall, cpu))
        outcomes[name] = check(data, hidden, name, log, metrics)
        traces[name] = log, metrics
    for name in names:
        log, m = traces[name]
        a, _, c = log["reviews"][1]["observed"]
        flags, winner = outcomes[name], outcomes["proposed"]
        long = [q["id"] for q in data["jobs"] if q["minutes"] > 30]
        yield dict(seed=seed, scenario=scenario, method=name, first=a, recent=c,
                   score=m["score"], on_time=m["on_time"], backlog=m["backlog"],
                   late=m["late_completed"], tail=m["long_wait_count"], p95=m["p95_wait_min"],
                   maximum=m["max_wait_min"], repeat_pending=m["repeat_pending"],
                   repeat_min=m["repeat_min"], moved_60=m["moved_60"], moved_120=m["moved_120"],
                   long=len(long), long_ok=sum(flags[i] for i in long),
                   gained=sum(x and not y for x, y in zip(winner, flags, strict=True)),
                   lost=sum(y and not x for x, y in zip(winner, flags, strict=True)),
                   input_hash=signature, log_hash=fingerprint(log), notice=NOTICE)
