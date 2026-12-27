"""Recompute the paired trial statistics. Compare exact decision boundaries before display."""
from collections import Counter
from fractions import Fraction
from math import sqrt
from statistics import variance

from scipy.special import stdtrit

from . import N, ORDER, REF, TERMS, UNIT, identical, require

T = Fraction("1.6463444953385555")
COLUMNS = ("index seed policy selected delay fee cohort score cancelled delayed bad utility "
           "ref_score ref_cancelled ref_delayed ref_bad ref_utility d_score d_bad d_utility "
           "timeout notice").split()


def csv_check(raw, rows):
    # No field in this protocol requires quoting. Compare bytes, field order and row order.
    lines = raw.split(b"\n")
    require(len(lines) == 2 + len(rows) and not lines[-1], "observation row count or LF")
    require(lines[0] == ",".join(COLUMNS).encode(), "observation header")
    for num, row in enumerate(rows, 1):
        require(lines[num] == ",".join(str(row[k]) for k in COLUMNS).encode(),
                f"observations.csv line {num+1}")


def endpoint(values, lower):
    """Exact rational squared standard errors. A zero upper harm bound may pass."""
    require(len(values) == N and all(type(x) is int for x in values), "paired input")
    center = Fraction(sum(values), N)
    # Use the dispersion *around* the exact mean; do not square a rounded SD.
    sq = sum((v - center) ** 2 for v in values) / (N - 1)
    radius2 = T * T * sq / N
    if lower:
        ok = center > 0 and center * center > radius2
    else:
        ok = center <= 0 and center * center >= radius2
    # Output follows the published float operation order, independent from the gate.
    margin = float(T) * sqrt(float(sq)) / sqrt(N)
    return float(center) + (-margin if lower else margin), sq == 0, ok


def primary(utility, harm):
    require(float(stdtrit(N - 1, .95)) == float(T), "t quantile or sample size")
    low, constant_x, value = endpoint(utility, True)
    high, constant_y, service = endpoint(harm, False)
    return dict(policy="R30", reference=REF, confidence=.95, df=N - 1, critical=float(T),
                lower_utility=low, upper_bad=high, degenerate_utility=constant_x,
                degenerate_bad=constant_y, utility_ok=value, bad_ok=service,
                promising=value and service)


def levels(rows, prefix):
    booked = sum(r["cohort"] for r in rows)
    counts = {k: sum(r[prefix + k] for r in rows)
              for k in ("cancelled", "delayed", "bad", "score", "utility")}
    ratios = [Fraction(r[prefix+"bad"], r["cohort"]) for r in rows if r["cohort"]]
    require(counts["cancelled"] + counts["delayed"] == counts["bad"] <= booked, "cohort totals")
    return dict(totals=counts, means={k: n / len(rows) for k, n in counts.items()},
                cohort=booked, pooled_bad_rate=counts["bad"] / booked if booked else None,
                mean_bad_rate=float(sum(ratios) / len(ratios)) if ratios else None,
                shifts_with_bookings=len(ratios))


def contrast(rows, field):
    seq = [r[field] for r in rows]
    better = [(-v if field == "d_bad" else v) for v in seq]
    loc = range(len(rows))
    # Python min/max retain the first index when tied. Use plan order, not seed order.
    return dict(sum=sum(seq), mean=sum(seq)/len(seq), sd=sqrt(variance(seq)),
                min=min(seq), max=max(seq),
                min_seed=rows[min(loc, key=seq.__getitem__)]["seed"],
                max_seed=rows[max(loc, key=seq.__getitem__)]["seed"],
                wins=sum(x > 0 for x in better), ties=better.count(0),
                losses=sum(x < 0 for x in better))


def policy(name, rows, picks):
    delay, fee = TERMS[name]
    counts = Counter(r["selected"] for r in rows)
    chosen = {k: counts[k] for k in ORDER}
    ties = None if name == "candidate" else sum(len(q[name]["tied"]) > 1 for q in picks)
    require(sum(chosen.values()) == len(rows), "choice counts")
    return dict(n=len(rows), delay=delay, fee=fee, selected=chosen,
                selected_rate={k: v / len(rows) for k, v in chosen.items()},
                multiple_best=ties, chosen=levels(rows, ""), reference=levels(rows, "ref_"),
                d_score=contrast(rows, "d_score"), d_utility=contrast(rows, "d_utility"),
                d_bad=contrast(rows, "d_bad"),
                gain_but_more_bad=sum(r["d_bad"] > 0 and r["d_utility"] > 0 for r in rows),
                score_up_but_more_bad=sum(r["d_bad"] > 0 and r["d_score"] > 0 for r in rows))


def resources(times, limits):
    ns = {k: sum(row[k] for row in times) for k in times[0] if k.endswith("_ns")}
    wall = [k for k in ns if not k.endswith("_cpu_ns")]
    elapsed = sum(ns[k] for k in wall)
    longest = max(sum(row[k] for k in wall) for row in times)
    peak = max(max(row["plan_peak_bytes"], row["grade_peak_bytes"]) for row in times)
    hits = {k: sum(x) for k, x in zip(("p07", "lp", "mip"), zip(*limits), strict=True)}
    hits["any"] = sum(map(any, limits))
    return dict(limits=hits, stages_ns=ns, cpu_ns=sum(ns.values()) - elapsed,
                elapsed_ns=elapsed, max_shift_ns=longest, process_peak_bytes=peak)


def reconcile(rows, picks, times, limits, csv_bytes, summary):
    csv_check(csv_bytes, rows)
    groups = {name: [r for r in rows if r["policy"] == name] for name in TERMS}
    require(all(len(r) == N for r in groups.values()), "incomplete trial")
    base = groups["R30"]
    gate = primary([r["d_utility"] for r in base], [r["d_bad"] for r in base])
    accounting = resources(times, limits)
    panels = {k: policy(k, r, picks) for k, r in groups.items()}
    identical(gate, summary["primary"], "primary gate or confidence bounds")
    for k in TERMS:
        identical(panels[k], summary["policies"][k], "policy summary " + k)
    identical(panels, summary["policies"], "policy keys")
    identical(accounting, summary["resources"], "resource counters")
    return dict(primary=gate, policies=panels, resources=accounting, unit=UNIT,
                audited=dict(shifts=N, jobs=N * 144, method_ledgers=N * 4,
                             method_items=N * 4 * 144, selections=N * 3, rows=len(rows)))
