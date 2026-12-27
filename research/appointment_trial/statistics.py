"""Fixed paired estimands. Every unit is one shift, including zero differences."""

from collections import Counter
import csv
from fractions import Fraction
from io import StringIO
from math import sqrt

from . import COUNT, METHODS, NOTICE, POLICIES
from .registry import need, same

T = Fraction("1.6463444953385555")
FIELDS = ("index seed policy selected delay fee cohort score cancelled delayed bad utility "
          "ref_score ref_cancelled ref_delayed ref_bad ref_utility d_score d_bad d_utility "
          "timeout notice").split()


def _ledger(method, delay, fee):
    items = method["items"]
    cohort = [q for q in items if q["phase"] == "pending" and q["booked"] is not None]
    cancelled = sum(q["start"] is None for q in cohort)
    delayed = sum(q["start"] is not None and q["start"] > q["appointment"] + delay for q in cohort)
    bad = cancelled + delayed
    score = sum(q["net"] for q in items)
    same([method["score"], method["cancelled"], method["violations"], method["overtime"]],
         [score, cancelled, 0, 0], "Điểm hoặc vi phạm trên lịch")
    return [q["id"] for q in cohort], dict(score=score, cancelled=cancelled, delayed=delayed,
                                           bad=bad, utility=score - fee * bad)


def observations(w):
    r = w["record"]
    d = r["diagnostics"]
    timeout = int(d["p07"] == "TIME_LIMIT_FEASIBLE" or
                  "limit" in (d["nominal"]["lp"], d["nominal"]["mip"]))
    rows = []
    for name, (delay, fee) in POLICIES.items():
        selected = name if name == "candidate" else w["choices"][name]["selected"]
        cohort, current = _ledger(r["methods"][selected], delay, fee)
        reference, ref = _ledger(r["methods"]["reference"], delay, fee)
        same(cohort, reference, "Không ghép đúng khách đã hẹn")
        rows.append(dict(index=w["index"], seed=r["seed"], policy=name, selected=selected,
                         delay=delay, fee=fee, cohort=len(cohort), **current,
                         **{"ref_" + k: v for k, v in ref.items()},
                         **{"d_" + k: current[k] - ref[k] for k in ("score", "bad", "utility")},
                         timeout=timeout, notice=NOTICE))
    return rows


def csv_bytes(records):
    text = StringIO(newline="")
    w = csv.DictWriter(text, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    return text.getvalue().encode("utf-8")


def _moments(values):
    n, total = len(values), sum(values)
    need(n > 1 and all(type(v) is int for v in values), "Chênh lệch theo ca phải là số nguyên")
    spread = n * sum(v * v for v in values) - total**2
    return total, spread, sqrt(spread / (n * (n - 1)))


def primary(utility, harm):
    """Compare thresholds by integer arithmetic. The printed bounds are illustrative floats."""
    need(len(utility) == len(harm) == COUNT, "Thiếu cặp chính")
    n = COUNT
    money, vx, sx = _moments(utility)
    count, vy, sy = _moments(harm)

    def scaled(total, spread):
        return (total * T.denominator)**2 * (n - 1) - spread * T.numerator**2

    value_ok = money > 0 and scaled(money, vx) > 0
    harm_ok = count <= 0 and scaled(count, vy) >= 0
    return dict(policy="R30", reference="reference", confidence=0.95, df=n - 1,
                critical=float(T), lower_utility=money / n - float(T) * sx / sqrt(n),
                upper_bad=count / n + float(T) * sy / sqrt(n),
                degenerate_utility=vx == 0, degenerate_bad=vy == 0,
                utility_ok=value_ok, bad_ok=harm_ok, promising=value_ok and harm_ok)


def _paired(rows, field, more_is_better):
    x = [q[field] for q in rows]
    total, _, sd = _moments(x)
    low, high = min(x), max(x)
    direction = 1 if more_is_better else -1
    return dict(sum=total, mean=total / len(x), sd=sd, min=low, max=high,
                min_seed=rows[x.index(low)]["seed"], max_seed=rows[x.index(high)]["seed"],
                wins=sum(direction * v > 0 for v in x), ties=x.count(0),
                losses=sum(direction * v < 0 for v in x))


def _level(rows, prefix):
    n = len(rows)
    cohort = sum(q["cohort"] for q in rows)
    totals = {k: sum(q[prefix + k] for q in rows)
              for k in ("score", "utility", "bad", "cancelled", "delayed")}
    rates = [Fraction(q[prefix + "bad"], q["cohort"]) for q in rows if q["cohort"]]
    return dict(totals=totals, means={k: v / n for k, v in totals.items()}, cohort=cohort,
                pooled_bad_rate=totals["bad"] / cohort if cohort else None,
                mean_bad_rate=float(sum(rates) / len(rates)) if rates else None,
                shifts_with_bookings=len(rates))


def _policy(rows, ties):
    n = len(rows)
    selected = Counter(q["selected"] for q in rows)
    return dict(n=n, delay=rows[0]["delay"], fee=rows[0]["fee"],
                selected={k: selected[k] for k in METHODS},
                selected_rate={k: selected[k] / n for k in METHODS}, multiple_best=ties,
                chosen=_level(rows, ""), reference=_level(rows, "ref_"),
                d_score=_paired(rows, "d_score", True), d_bad=_paired(rows, "d_bad", False),
                d_utility=_paired(rows, "d_utility", True),
                gain_but_more_bad=sum(q["d_utility"] > 0 and q["d_bad"] > 0 for q in rows),
                score_up_but_more_bad=sum(q["d_score"] > 0 and q["d_bad"] > 0 for q in rows))


class Totals:
    """Bounded memory: keep four compact rows and run counters, not full job ledgers."""

    def __init__(self, reg):
        self.reg = reg
        self.seeds = reg.seeds()
        self.rows = []
        self.ties = Counter()
        self.durations = Counter()
        self.peak = 0
        self.limits = Counter()
        self.longest = 0

    def add(self, w):
        i = len(self.rows) // 4
        same([w["index"], w["record"]["seed"]], [i, self.seeds[i]], "Thứ tự cặp")
        rows = observations(w)
        self.rows.extend(rows)
        for key, s in w["choices"].items():
            self.ties[key] += int(len(s["tied"]) > 1)
        info = w["record"]["diagnostics"]
        self.limits["any"] += rows[0]["timeout"]
        self.limits["p07"] += int(info["p07"] == "TIME_LIMIT_FEASIBLE")
        for k in ("lp", "mip"):
            self.limits[k] += int(info["nominal"][k] == "limit")
        elapsed = 0
        for k, value in w["timing"].items():
            if k.endswith("_bytes"):
                self.peak = max(self.peak, value)
            else:
                self.durations[k] += value
                if not k.endswith("_cpu_ns"):
                    elapsed += value
        self.longest = max(self.longest, elapsed)

    def finish(self, seal):
        need(len(self.rows) == len(self.seeds) * 4, "Chưa đủ bản ghi để tổng hợp")
        policies = {k: _policy([q for q in self.rows if q["policy"] == k],
                               self.ties[k] if k != "candidate" else None) for k in POLICIES}
        main = [q for q in self.rows if q["policy"] == "R30"]
        if self.reg.rehearsal:
            gate = None
        else:
            gate = primary([q["d_utility"] for q in main], [q["d_bad"] for q in main])
        counters = dict(self.durations)
        cpu = sum(v for k, v in counters.items() if k.endswith("_cpu_ns"))
        resources = dict(limits=dict(self.limits), stages_ns=counters, cpu_ns=cpu,
                         elapsed_ns=sum(counters.values()) - cpu, max_shift_ns=self.longest,
                         process_peak_bytes=self.peak)
        summary = dict(**self.reg.header(), seal=seal, primary=gate,
                       policies=policies, resources=resources)
        return summary, csv_bytes(self.rows)
