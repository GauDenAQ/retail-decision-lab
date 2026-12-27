"""A development example and three rerunnable checks, separate from confirmation."""

import os
from datetime import datetime

from . import lf, read, require
from .dispatch import ORDER
from .challenge import challenge

EXAMPLE = "docs/desk/examples/3701-combined"
OPS = "commercial/operations/"
FIXTURES = {
    "clean": ("READY", 750, 68, 850, (0, 0, 0), 20270, 23460),
    "dirty": ("BLOCK_DATA", 749, 68, 850, (8, 3, 46), None, None),
    "overload": ("BLOCK_LOAD", 750, 34, 811, (0, 0, 0), 20270, 11730),
}


def desk():
    x = read(EXAMPLE + ".json")
    y = read(EXAMPLE + "-outcomes.json")
    require(
        x["recipe"] == {"seed": 3701, "scenario": "combined"}
        and x["n"] == 1000
        and set(x["plans"]) == set(y) == set(ORDER),
        "desk example",
    )
    old = {r[0]: r for r in x["original"]["rows"]}
    blocked = set(x["change"]["blocked"])
    withdrawn = old.keys() & blocked
    require(
        len(old) == len(x["original"]["rows"]) == 335
        and len(blocked) == len(x["change"]["blocked"]) == 60
        and len(withdrawn) == 16,
        "blocked vs removed",
    )
    require(
        x["change"]["absent"] == [6]
        and x["original_budget"] == 1650000
        and x["budget"] == 1320000
        and x["penalties"] == [600, 200, 50],
        "exercise inputs",
    )
    scores = {}
    for name, plan in x["plans"].items():
        new = {r[0]: r for r in plan["rows"]}
        common = old.keys() & new.keys()
        require(
            not blocked.intersection(new)
            and len(new) == len(plan["rows"]) == plan["contacts"]
            and all(r[4] != 6 for r in new.values()),
            "schedule exclusions",
        )
        change = sum(old[i][1:4] != new[i][1:4] for i in common)
        moved = sum(
            old[i][1:4] == new[i][1:4] and old[i][4] != new[i][4] for i in common
        )
        dropped = len(old.keys() - new.keys() - blocked)
        added = len(new.keys() - old.keys())
        require(
            plan["changes"]
            == dict(
                changed=change,
                moved=moved,
                dropped=dropped,
                added=added,
                kept=len(common) - change - moved,
                withdrawn=len(withdrawn),
            ),
            "schedule changes",
        )
        fee = 600 * dropped + 200 * change + 50 * moved
        gain = sum(r[6] for r in new.values())
        reserve = sum(r[7] for r in new.values())
        outcome = y[name]
        require(
            fee == plan["friction"]
            and gain == plan["gain"]
            and gain - fee == plan["score"] <= x["ceiling"]
            and 0 <= outcome["spend"] <= reserve == plan["reserve"] <= x["budget"]
            and outcome["gross"] - outcome["spend"] - fee == outcome["realized"],
            "example totals",
        )
        scores[name] = gain - fee
    best = max(ORDER[:-1], key=scores.get)
    plan = scores["candidate"] - scores[best]
    realized = y["candidate"]["realized"] - y[best]["realized"]
    require(
        best == x["reference"] == "rebuild"
        and x["recommendation"] == "candidate"
        and plan == 8422
        and realized == -7277,
        "example reversal",
    )
    return dict(
        seed=3701,
        blocked=len(blocked),
        prior=len(old),
        removed=len(withdrawn),
        forecast_delta_vnd=plan,
        realized_delta_vnd=realized,
        reference=best,
        distance_to_bound=x["ceiling"] - scores["candidate"],
    )


def operations():
    counts = read(OPS + "CHECKS.json")["counts"]
    require(
        counts
        == {
            calendar + "/" + entry[0]: 60
            for calendar in ("studio", "night")
            for entry in FIXTURES.values()
        },
        "P09 checked combinations",
    )
    report = lf(OPS + "REPORT.md").decode()
    for name, (status, n, staff, visits, errors, demand, capacity) in FIXTURES.items():
        effect = " / ".join(map(str, errors))
        workload = f"{demand} / {capacity}" if demand else "Dừng trước đo"
        require(
            f"| {name} | {status} | {n} | {staff} | {visits} | {effect} | {workload} |"
            in report,
            "P09 recorded row",
        )
    return dict(
        archived_checks=sum(counts.values()), source="commercial/operations/REPORT.md"
    )


def replay():
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[key] = "1"
    # Load the source tree in the same way as the documented project command.
    import lab  # noqa: F401
    from retail_lab.world import make_world
    from research.customer_revision import journey
    from commercial.operations.api import run
    from commercial.operations.gate import damage
    from commercial.operations.source import Request, generate

    sample = read(EXAMPLE + ".json")
    world = make_world(1000, 3701)[0]
    blocked = sample["change"]["blocked"]
    previous = {i for i in blocked if not world["consent"][i]}
    scheduled = {r[0] for r in sample["original"]["rows"]}
    require(
        previous == {15, 24, 31, 163, 245, 349, 510, 854}
        and not scheduled.intersection(previous),
        "P02-P04 blocked consent",
    )
    counts = dict(
        already_without_consent=len(previous),
        previously_consented=len(blocked) - len(previous),
        previously_consented_unscheduled=len(set(blocked) - previous - scheduled),
    )

    old, new = (m.run(6101, "base", n=9, caps=(0, 3)) for m in (journey.old, journey))
    decision = new["decisions"]["candidate"]
    require(
        old["decisions"] == new["decisions"]
        and decision["reserved"] == []
        and decision["later"] == [[6, 0, "chat"]],
        "P05 edge choices",
    )
    different = {r[0] for r in decision["later"]} - {r[0] for r in decision["reserved"]}
    a, b = (r["methods"]["candidate"] for r in (old, new))
    require(
        a["score"] == b["score"] == 0
        and a["reallocated"] == 0
        and b["reallocated"] == len(different) == 1,
        "P05 edge counter",
    )

    def stamp(s):
        return datetime.fromisoformat(s.replace("Z", "+00:00"))

    review = {}
    for name, (status, n, staff, visits, errors, demand, capacity) in FIXTURES.items():
        request = Request(calendar="night", seed=3401, scenario="base", fixture=name)
        batch = generate(request)[0]
        if name == "dirty":
            damage(batch)
        receipt = run(request)
        keys = ("jobs", "staff", "visits")
        require(
            receipt["status"] == status
            and tuple(len(batch[k]) for k in keys) == (n, staff, visits)
            and tuple(receipt["quality"]["rows"][k] for k in keys) == (n, staff, visits)
            and tuple(receipt["quality"]["affected"][k] for k in keys) == errors,
            "P09 replay " + name,
        )
        row = review[name] = dict(status=status, visits=visits)
        if status == "BLOCK_DATA":
            require(receipt["load"] is None, "P09 invalid data gate")
            continue
        hours = [
            stamp(w["end"])
            - stamp(w["start"])
            - (stamp(w["resume"]) - stamp(w["pause"]))
            for w in batch["staff"]
        ]
        require(
            sum(h.total_seconds() for h in hours) == capacity * 60
            and sum(j["minutes"] for j in batch["jobs"]) == demand
            and (capacity < demand) == receipt["load"]["insufficient"],
            "P09 service minutes",
        )
        started = sum(r["start"] is not None for r in batch["visits"])
        row.update(
            demand_minutes=demand,
            capacity_minutes=capacity,
            started=started,
            missing_start=visits - started,
        )
    require(review["clean"]["started"] == 662, "P09 attempts")
    return dict(
        consent_3701=counts,
        deposits_rejected=challenge(make_world),
        journey_6101=dict(before=0, after=len(different)),
        operations_3401=review,
    )
