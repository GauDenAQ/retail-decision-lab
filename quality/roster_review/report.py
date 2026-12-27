"""Recompute day-level paired summaries. Diagnostic physical bounds are post hoc only."""
from math import atan, cos, fsum, pi, sin, sqrt
from statistics import median

from . import DAYS, DELTAS, NOTICE, POLICIES, require
from .audit import METRICS, same

PAIRS = (("roster","fixed"), ("balanced","roster"), ("balanced","fixed"))


def critical():
    """Student t19, central .95 by substitution t=sqrt(19) tan(theta)."""
    def mass(t):
        x = t
        for k in range(2,19,2):
            x = (sin(t)*cos(t)**(k-1)+(k-1)*x)/k
        return x
    target = .95*mass(pi/2)
    a,b = 0.,10.
    for _ in range(60):
        middle = (a+b)*.5
        if mass(atan(middle/sqrt(19))) < target:
            a = middle
        else:
            b = middle
    return (a+b)/2


def avg(numbers):
    xs = list(numbers)
    return round(fsum(xs)/len(xs),6)


def totals(rows, d, policy):
    panel = [rows[d,s,policy] for s in DAYS]
    series = [r["on_time"] for r in panel]
    low = min(series)
    return dict(min_on_time=low,worst_seeds=[r["seed"] for r in panel if r["on_time"] == low],
                max_backlog=max(r["backlog"] for r in panel),
                max_p95_wait_min=round(max(r["p95_wait_min"] for r in panel),6),
                mean={m:avg(r[m] for r in panel) for m in METRICS})


def paired(rows, d, left, right, t):
    differences = {}
    for seed in DAYS:
        a,b = rows[d,seed,left],rows[d,seed,right]
        require(a["input_sha256"] == b["input_sha256"],"changed input in pair")
        diff = {field:a[field]-b[field] for field in METRICS}
        require(diff["on_time"]+diff["backlog"]+diff["late_completed"] == 0,
                "score difference does not reconcile")
        differences[seed] = diff
    n = len(differences)
    y = [diff["on_time"] for diff in differences.values()]
    mean = sum(y)/n
    spread = sqrt((n*sum(x*x for x in y)-sum(y)**2)/(n*(n-1)))
    half = t*spread/sqrt(n)
    return dict(mean={k:avg(p[k] for p in differences.values()) for k in METRICS},
                wins=sum(x>0 for x in y),ties=y.count(0),losses=sum(x<0 for x in y),
                min=min(y),worst_seeds=[s for s,x in zip(DAYS,y) if x == min(y)],
                max=max(y),best_seeds=[s for s,x in zip(DAYS,y) if x == max(y)],
                sd=round(spread,6), descriptive_t95=[round(mean-half,6),round(mean+half,6)])


def rebuild(rows,old_count,reference):
    t = critical()
    require(type(reference["t_975_df19"]) is float and abs(reference["t_975_df19"]-t)<1e-10,
            "t critical")
    scenarios = {}
    for d in DELTAS:
        profiles = {k:totals(rows,d,k) for k in POLICIES}
        pairs = {f"{a}_minus_{b}":paired(rows,d,a,b,t) for a,b in PAIRS}
        scenarios[str(d)] = dict(policies=profiles,contrasts=pairs)
    effects = {}
    for k in POLICIES:
        means = [scenarios[str(d)]["policies"][k]["mean"]["on_time"] for d in DELTAS]
        effects[k] = dict(worst_mean=min(means),worst_deltas=[d for d,m in zip(DELTAS,means)
                                                            if m == min(means)],
                          equal_weight_mean=avg(means))
    expected = dict(notice=NOTICE,scope="development",n_days=len(DAYS),jobs_per_day=750,
                    unit="hồ sơ đúng hạn / ngày",t_975_df19=reference["t_975_df19"],
                    scenarios=scenarios,sensitivity=effects,
                    legacy=dict(compared=old_count,identical=old_count,differences=[]))
    same(reference,expected,"summary recomputed from panel")
    return expected


def stress(grid,plans):
    """Range of the history surrogate over tied vectors, never a new dispatch choice."""
    out = {}
    for group in ("nominal","candidates"):
        candidates = grid[group]
        trajectories = [grid["coverage"][x] for x in candidates]
        worst = [max(best-v for best,v in zip(grid["optimum"],values)) for values in trajectories]
        width = list(map(sum,candidates))
        out[group] = dict(n=len(candidates),unique_coverage=len(set(trajectories)),
                          min_early=min(width),max_early=max(width),
                          worst_regret_units=[min(worst),max(worst)])
    return dict(vectors=grid["vectors"],oracle_units=list(grid["optimum"]),
                maxima=list(grid["multiplicity"]),ties=list(grid["frontier"]),
                rank=list(grid["rank"]),**out,policies={k:{x:v for x,v in p.items() if x!="shifts"}
                    for k,p in plans["policies"].items()})


def diagnosis(rows, limits):
    """Do not conflate max regret in minutes with max regret in files on these 3 schedules."""
    def by_policy(d, k):
        measures = {m:avg(rows[d,s,k][m] for s in DAYS) for m in METRICS}
        return dict(**measures,min_score=min(rows[d,s,k]["on_time"] for s in DAYS),
                    paired_days=len(DAYS))
    scenarios = {}
    for d in DELTAS:
        means = {k:by_policy(d,k) for k in POLICIES}
        top = max(stats["on_time"] for stats in means.values())
        for k,values in means.items():
            values["gap_to_best_mean"] = round(top-values["on_time"],6)
            values["opportunity"] = avg(limits[d,s]["instant_upper"]-rows[d,s,k]["on_time"]
                                         for s in DAYS)
        scenarios[str(d)] = dict(means=means,
                                 instant_upper=avg(limits[d,s]["instant_upper"] for s in DAYS),
                                 backlog_lower=avg(limits[d,s]["backlog_lower"] for s in DAYS))
    alternatives = {}
    for k in POLICIES:
        gaps = [row["means"][k]["gap_to_best_mean"] for row in scenarios.values()]
        worst = [min(rows[d,s,k]["on_time"] for d in DELTAS) for s in DAYS]
        alternatives[k] = dict(worst_gap_within_three=max(gaps),
                               mean_worst_paired=avg(worst),median_worst_paired=median(worst))
    return dict(scenarios=scenarios,posthoc=alternatives)


def optimal_intervals(values):
    """For integer pairs (sum in -2, sum over the other four), compare affine lines on [0,1]."""
    from fractions import Fraction
    lines = {k:(other,4*early-other) for k,(early,other) in values.items()}
    result = {}
    for k,(a,b) in lines.items():
        low,high = Fraction(0),Fraction(1)
        for j,(c,d) in lines.items():
            if j == k:
                continue
            if b > d:
                low = max(low,Fraction(c-a,b-d))
            elif b < d:
                high = min(high,Fraction(c-a,b-d))
            elif a < c:
                low = Fraction(2)
        result[k] = (low,high) if low <= high else None
    return result


def mixture(rows):
    """Post hoc, p at delta=-2 and equal weights on remaining shifts, repeated by day deletion."""
    def scores(exclude):
        return {k:(sum(rows[-2,s,k]["on_time"] for s in DAYS if s != exclude),
                   sum(rows[d,s,k]["on_time"] for d in DELTAS if d != -2
                       for s in DAYS if s != exclude)) for k in POLICIES}
    scores_all = scores(None)
    intervals = optimal_intervals(scores_all)
    reduced = [optimal_intervals(scores(excluded)) for excluded in DAYS]
    out = dict(weight_at_delta=-2,other_deltas="equal",endpoint="ties allowed",policies={})
    for k,(early,other) in scores_all.items():
        full = intervals[k]
        valid = [r[k] for r in reduced if r[k] is not None]
        result = dict(delta_minus2=early/len(DAYS),others_mean=other/(4*len(DAYS)),
                      interval=None if full is None else list(map(str,full)),deletions=len(valid))
        if valid:
            result["lo_range"] = [float(fn(lo for lo,hi in valid)) for fn in (min,max)]
            result["hi_range"] = [float(fn(hi for lo,hi in valid)) for fn in (min,max)]
        out["policies"][k] = result
    return out
