"""Exploratory retrospective decomposition, separate from dispatch and policy selection."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from pilots.refill import spec
from research.early_service import oracle, study

from . import NOTICE, SCENES, STAGES, report, runner, verify
from .ledger import check


METHODS = (report.CONTROL, report.SHARED, report.CARRY, report.BOTH)
CUTS = (4,7,10)
OUTPUT = Path(__file__).with_name("diagnostics.json")


def _bound(data, demand, plan, free):
    limit = int(demand.sum())//50
    estimates = [free] + [oracle.evaluate(data, demand, plan[:,:t]) for t in CUTS]
    remaining = np.asarray(data["initial"])
    day_loss = []
    for available, requests in zip(plan.T,demand.T):
        remaining = np.maximum(remaining,available)
        day_loss.append(int(np.maximum(requests-remaining,0).sum()))
        remaining = np.maximum(0,remaining-requests)
    loss = [x["best_lost"] for x in estimates] + [sum(day_loss)]
    check(loss == sorted(loss), "Inconsistent post-decision envelope")
    for t,x in zip(STAGES[:4],estimates):
        check(sum(day_loss[:t]) == x["lost"] and x["best_lost"] >= x["physical_lost"],
              "Invalid sunk deficit")
    failure = next((day for day,x in zip(STAGES,loss) if x>limit), None)
    return dict(required_loss_at_most=limit, minimum_lost=loss, first_unrecoverable_at=failure,
                least_total_visits=[x["least_total_visits"] for x in estimates],
                spent=[x["spent"] for x in estimates], physical_lost=[x["physical_lost"] for x in estimates])


def period(record, position):
    check(record["seed"] in study.dataset()[0], "Development sample only")
    data, rng = spec.public(record["seed"])
    observations = {}
    for scene in SCENES:
        demand = study.make_path(data,rng,scene)
        check(spec.digest(demand.tolist()) == record["path_hash"][scene], "Unregistered request path")
        free = oracle.evaluate(data,demand,np.empty((180,0),dtype=int))
        cases = {}
        for name in METHODS:
            card = record["panels"][name][scene]
            visits = record["schedules"][card["decision_hash"]]
            rows = [dict(id=i, day=t, target=y) for i,t,y in visits]
            result = _bound(data,demand,study.targets(data,rows),free)
            check(result["minimum_lost"][-1] == card["shortage_bundles"] and
                  (result["first_unrecoverable_at"] is None) == card["met"], "Settlement")
            cases[name] = result
        observations[scene] = cases
    return dict(position=position, seed=record["seed"], observations=observations)


def check_file(write=False):
    records = verify.read()
    periods = [period(r,i) for i,r in enumerate(records,1)]
    results = {}
    for scene in SCENES:
        results[scene] = {}
        for name in METHODS:
            values = [r["observations"][scene][name] for r in periods]
            failure_times = [x["first_unrecoverable_at"] for x in values]
            counts = [failure_times.count(day) for day in STAGES]
            survivors = [len(values)-sum(counts[:i+1]) for i in range(len(counts))]
            physical = [sum(x["least_total_visits"][i] is not None for x in values) for i in range(4)]
            results[scene][name] = dict(remaining_possible=survivors, first_failure=counts,
                                       possible_without_quota=physical)
    diagnosis = dict(notice=NOTICE, phase="development_posthoc", source_sha256=verify.DIGEST,
                    epochs=list(STAGES), counts=results, records=periods)
    raw = runner.canonical(diagnosis)+b"\n"
    if write:
        with OUTPUT.open("xb") as fp:
            fp.write(raw)
    check(OUTPUT.read_bytes().replace(b"\r\n",b"\n") == raw, "Changed retrospective analysis")
    return dict(notice=NOTICE, checks=len(records)*len(SCENES)*(1+len(METHODS)*len(CUTS)), counts=results)


if __name__ == "__main__":
    print(json.dumps(check_file(), ensure_ascii=False))
