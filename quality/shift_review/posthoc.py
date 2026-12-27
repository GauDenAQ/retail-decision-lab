"""Checks on a fixed appointment cohort and common-shock sensitivity after development."""
from collections import Counter
from fractions import Fraction
from statistics import mean, quantiles

from . import DEV, METHODS, NOTICE, SOURCE, UNIT, identical, require

POST = SOURCE/"posthoc"


def appointments(rec,actual):
    """Start from promised slots, then look up delivered outcomes, including omissions."""
    problem = rec["problem"]
    frozen = {i for i,*_ in problem["locked"]}
    slots = {}
    for j,line in enumerate(problem["prior"]):
        time = 0
        for i in line:
            if i not in frozen:
                slots[i] = (j,time)
            time += problem["jobs"][i]["minutes"]
    result = {}
    for key in METHODS:
        receipt = actual[key]
        active = [x for x in receipt["items"] if x["worker"] is not None]
        finished = {x["id"]:(x["worker"],x["start"]) for x in active}
        cancelled = slots.keys()-finished.keys()
        delayed = {i for i in slots.keys()&finished.keys() if finished[i][1]>slots[i][1]+30}
        same = sum(finished[i][0]==slots[i][0] for i in slots.keys()&finished.keys())
        moved = len(slots)-same-len(cancelled)
        trouble = cancelled|delayed
        starts = [Fraction(x["start"]) for x in active]
        p95 = quantiles(starts,n=100,method="inclusive")[94]
        row = dict(seed=rec["seed"],scenario="absence",policy=key,pending_booked=len(slots),
                   same_staff=same,moved=moved,cancelled=len(cancelled),delayed_over_30=len(delayed),
                   later_or_cancelled=len(trouble),fraction_later_or_cancelled=Fraction(len(trouble),len(slots)),
                   p95_served=p95,p95_all=receipt["wait_p95"],notice=NOTICE)
        result[key] = dict(row=row, late=delayed, failed=trouble)
    return result


def economic_comparison(replay):
    """Track changes by original appointment and evaluate an extra hypothetical penalty."""
    counts = Counter()
    cases = []
    for seed in DEV:
        groups = replay["cohorts"][seed]
        a,b = groups["candidate"],groups["reference"]
        score = replay["panel"][seed,"absence"]
        delta = score["candidate"]["score"]-score["reference"]["score"]
        old, new = b["failed"],a["failed"]
        k = len(new)-len(old)
        counts.update(original_slots=a["row"]["pending_booked"], newly_failed=len(new-old),
                      restored=len(old-new), failed_both=len(new&old),
                      candidate_late=len(a["late"]), reference_late=len(b["late"]),
                      more=int(k>0),less=int(k<0),tie=int(k==0),score_gain=delta,
                      wins_with_more=int(k>0 and delta>0))
        cases.append(dict(seed=seed,score_difference=delta,newly_failed=len(new-old),
                          restored=len(old-new),net_extra=k))
    extra = counts["newly_failed"]-counts["restored"]
    require(extra==sum(row["net_extra"] for row in cases), "cohort balance")
    require(counts["score_gain"]==sum(row["score_difference"] for row in cases), "utility balance")
    return dict(notice=NOTICE,unit=UNIT,comparison="candidate - reference",scenario="absence",
                event="late start over 30 minutes or cancelled",counts=dict(counts),extra=extra,
                penalty_per_extra=str(Fraction(counts["score_gain"],extra)) if extra else None,rows=cases)


def verify(replay,zip_hash):
    # Import IO helpers lazily. This module does not import the analysis being checked.
    from .panel import compare, read, record, rows, sha
    cohort, shock = [], []
    for seed in DEV:
        for k in METHODS:
            cohort.append(replay["cohorts"][seed][k]["row"])
        point = replay["predicted"][seed,"cluster"]["independent"]
        d = replay["risk"][seed]
        model = d["mean"]
        reversed_order = point>0>model
        rec = replay["panel"][seed,"cluster"]
        realized = rec["candidate"]["score"]-rec["reference"]["score"]
        threshold = point/(point-model) if reversed_order else ""
        shock.append(dict(seed=seed,independent=point,common=model,realized=realized,
                          win=d["win"],loss=d["loss"],tie=d["tie"],min=d["minimum"],max=d["maximum"],
                          flip=int(reversed_order),threshold=threshold,paths=d["paths"],
                          different_deltas=d["support"],notice=NOTICE))
    for name,expected in (("correlation.csv",shock),("appointments.csv",cohort)):
        submitted = rows(read(POST/name))
        identical(submitted,[{k:str(v) for k,v in r.items()} for r in expected],name)
    tables = {}
    for k in METHODS:
        records = [r for r in cohort if r["policy"]==k]
        tables[k] = {m:float(mean(r[m] for r in records)) for m in records[0]
                     if m not in ("seed","scenario","policy","notice")}
        for m in ("pending_booked","later_or_cancelled"):
            tables[k]["sum_"+m] = sum(r[m] for r in records)
    stats = {k:float(mean(r[k] for r in shock)) for k in
             ("independent","common","realized","win","tie","loss")}
    stats.update(flip_seeds=[r["seed"] for r in shock if r["flip"]],n=len(shock),
                 negative=sum(r["common"]<0 for r in shock),paths=sum(r["paths"] for r in shock),
                 min_common_seed=min(shock,key=lambda r:r["common"])["seed"],
                 max_support=max(r["different_deltas"] for r in shock))
    expect = dict(notice=NOTICE,unit=UNIT,type="posthoc",original=zip_hash,
                  code={p.name:sha(read(p)) for p in POST.glob("*.py")},
                  correlated=stats,appointments=tables)
    compare(record(read(POST/"summary.json")),expect)
    return economic_comparison(replay)

