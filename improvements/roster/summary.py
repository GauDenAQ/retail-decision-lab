"""Seed-level descriptive reports and simultaneous paired comparisons."""

from math import ceil, sqrt
from statistics import fmean, median, stdev

from scipy.stats import t

from .experiment import CONTROLS, NOTICE, SCENES

FIELDS = ("score", "on_time", "late", "backlog", "tail", "p95", "maximum", "repeat_pending",
          "repeat_min", "moved_60", "moved_120", "long_ok", "gained", "lost")


def interval(values, multiplicity=1):
    n = len(values)
    spread = stdev(values) * float(t.ppf(1 - .025/multiplicity, n-1)) / sqrt(n)
    mean = fmean(values)
    return [round(mean - spread, 5), round(mean + spread, 5)]


def summarize(rows, phase, seeds):
    table = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    names = sorted({r["method"] for r in rows})
    if len(table) != len(rows) or len(rows) != len(seeds) * len(SCENES) * len(names):
        raise ValueError("Incomplete or duplicate rows")
    result = {}
    for group in ("equal", *SCENES):
        scenes = SCENES if group == "equal" else (group,)
        periods = [(s, k) for s in seeds for k in scenes]
        winner = [table[s, k, "proposed"] for s, k in periods]
        cells = {}
        for name in names:
            ref = [table[s, k, name] for s, k in periods]
            means = {f: round(fmean(r[f] for r in ref), 5) for f in FIELDS}
            means["long_rate_pct"] = round(100*sum(r["long_ok"] for r in ref)
                                            / sum(r["long"] for r in ref), 5)
            means["sla_pct"] = round(means["on_time"] / 7.5, 5)
            cells[name] = dict(means=means)
            if name == "proposed":
                continue
            if any(a["input_hash"] != b["input_hash"] or a["on_time"] - b["on_time"]
                   != b["gained"] - b["lost"] for a, b in zip(winner, ref, strict=True)):
                raise ValueError("Bad pairing")
            differences = [
                sum(round(100*table[s, k, "proposed"]["score"]) -
                    round(100*table[s, k, name]["score"]) for k in scenes) / (100*len(scenes))
                for s in seeds]
            pair = dict(mean=round(fmean(differences), 5), ci95=interval(differences),
                        wins=sum(x > 0 for x in differences), losses=sum(x < 0 for x in differences),
                        ties=differences.count(0), worst=round(min(differences), 5),
                        worst_seed=seeds[differences.index(min(differences))],
                        best=round(max(differences), 5))
            if phase == "confirmation" and group == "equal":
                pair["simultaneous95"] = interval(differences, len(CONTROLS))
            pair["days_worse"] = {
                f: sum((a[f]-b[f])*sign > 0 for a, b in zip(winner, ref, strict=True))
                for f, sign in (("on_time", -1), ("long_ok", -1), ("backlog", 1), ("tail", 1),
                                ("p95", 1), ("repeat_pending", 1))}
            cells[name]["proposed_minus_method"] = pair
        result[group] = cells
    return dict(notice=NOTICE, phase=phase, paired_seeds=len(seeds),
                first_seed=seeds[0], last_seed=seeds[-1], audited=len(rows), groups=result)


def performance(timings):
    results = {}
    for name in sorted({item[0] for item in timings}):
        values = sorted(w/1e6 for label, w, _ in timings if label == name)
        cpu = [c/1e6 for label, _, c in timings if label == name]
        results[name] = dict(n=len(values), wall_median_ms=round(median(values), 3),
                             wall_p95_ms=round(values[ceil(.95*len(values))-1], 3),
                             cpu_mean_ms=round(fmean(cpu), 3))
    return dict(notice=NOTICE, methods=results)
