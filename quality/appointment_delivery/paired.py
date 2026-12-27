"""Arithmetic from the delivered observations only. No solver, source model or trial imports."""
from collections import Counter
from fractions import Fraction
from math import atan, cos, pi, sin, sqrt
from statistics import variance

from . import N, NOTICE, require

T = Fraction("1.6463444953385555")
RULES = {"R30": (30, 14000), "candidate": (30, 14000), "R0": (30, 0), "R60": (60, 14000)}
METHODS = ("baseline", "p07", "reference", "candidate")
FIELDS = ("index seed policy selected delay fee cohort score cancelled delayed bad utility "
          "ref_score ref_cancelled ref_delayed ref_bad ref_utility d_score d_bad d_utility "
          "timeout notice").split()
INTS = [key for key in FIELDS if key not in {"policy", "selected", "notice"}]


def read_rows(raw, seeds):
    # No quoting, commas in labels or line breaks in values in this specific contract.
    lines = raw.decode("utf-8").split("\n")
    require(len(lines) == 2 + N * len(RULES) and lines[-1] == "", "CSV row count or LF")
    require(lines[0] == ",".join(FIELDS), "CSV columns")
    groups = {name: [] for name in RULES}
    limited = []
    for i, seed in enumerate(seeds):
        seen, context = {}, set()
        for offset, (name, terms) in enumerate(RULES.items()):
            number = 1 + i * len(RULES) + offset
            row = dict(zip(FIELDS, lines[number].split(","), strict=True))
            where = f"CSV line {number+1} "
            for key in INTS:
                x = int(row[key])
                require(str(x) == row[key], where + key)
                row[key] = x
            require((row["seed"], row["index"], row["policy"]) == (seed, i, name), where + "order")
            require((row["delay"], row["fee"]) == terms and row["notice"] == NOTICE, where + "terms")
            chosen = row["selected"]
            require(chosen in METHODS and (name != "candidate" or chosen == name), where + "choice")
            require(0 <= row["cohort"] <= 144 and row["timeout"] in (0, 1), where + "context")
            context.add((row["cohort"], row["timeout"]))
            for prefix, method in (("", chosen), ("ref_", "reference")):
                money, lost, late, bad, value = (row[prefix + k] for k in
                                                 ("score", "cancelled", "delayed", "bad", "utility"))
                require(min(lost, late) >= 0 and lost + late == bad <= row["cohort"], where + "harm")
                require(money - row["fee"] * bad == value, where + "utility")
                # Same shift and route imply identical S, cancellations and lateness at fixed h.
                base, delays = seen.setdefault(method, ((money, lost), {}))
                require(base == (money, lost), where + "same method, different ledger")
                require(delays.setdefault(row["delay"], late) == late, where + "late count")
                if 30 in delays and 60 in delays:
                    require(delays[30] >= delays[60], where + "non-monotone delay")
            for key in ("score", "utility", "bad"):
                require(row["d_" + key] == row[key] - row["ref_" + key], where + "delta " + key)
            groups[name].append(row)
        require(len(context) == 1, f"shift {i} inconsistent cohort or timeout")
        if row["timeout"]:
            limited.append(i)
    return groups, limited


def describe(rows, ref):
    cohort = sum(r["cohort"] for r in rows)
    totals = {k: sum(r[ref+k] for r in rows)
              for k in ("score", "utility", "cancelled", "delayed", "bad")}
    rates = [Fraction(r[ref+"bad"], r["cohort"]) for r in rows if r["cohort"]]
    return dict(totals=totals, means={k: x / len(rows) for k, x in totals.items()},
                cohort=cohort, shifts_with_bookings=len(rates),
                pooled_bad_rate=totals["bad"] / cohort if cohort else None,
                mean_bad_rate=float(sum(rates) / len(rates)) if rates else None)


def differences(rows, key):
    d = [r[key] for r in rows]
    direction = -1 if key == "d_bad" else 1
    return dict(sum=sum(d), mean=sum(d) / len(d), sd=sqrt(variance(d)),
                min=min(d), max=max(d), min_seed=min(rows, key=lambda r: r[key])["seed"],
                max_seed=max(rows, key=lambda r: r[key])["seed"],
                wins=sum(x * direction > 0 for x in d), ties=d.count(0),
                losses=sum(x * direction < 0 for x in d))


def estimate(name, rows):
    # Forecast ties are absent from the CSV. Do not infer them from realized score ties.
    counts = Counter(r["selected"] for r in rows)
    h, fee = RULES[name]
    return dict(n=len(rows), delay=h, fee=fee,
                selected={k: counts[k] for k in METHODS},
                selected_rate={k: counts[k] / len(rows) for k in METHODS},
                chosen=describe(rows, ""), reference=describe(rows, "ref_"),
                **{key: differences(rows, key) for key in ("d_score", "d_bad", "d_utility")},
                gain_but_more_bad=sum(r["d_utility"] > 0 and r["d_bad"] > 0 for r in rows),
                score_up_but_more_bad=sum(r["d_score"] > 0 and r["d_bad"] > 0 for r in rows))


def student_cdf(t, df):
    """For odd df use x = sqrt(df) tan(theta), then integrate cos^(df-1) by parts."""
    require(df >= 1 and df % 2 == 1, "odd degrees required")
    theta = atan(t / sqrt(df))
    area, full = theta, pi / 2
    for k in range(2, df, 2):
        area = ((k - 1) * area + sin(theta) * cos(theta) ** (k - 1)) / k
        full *= (k - 1) / k
    return 0.5 + area / (2 * full)


def limit(values, lower):
    n = len(values)
    mean = Fraction(sum(values), n)
    # Squared radius with the exact registered decimal. No rounded t or SD at the gate.
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    square = T ** 2 * var / n
    passed = (mean > 0 and mean**2 > square) if lower else (mean <= 0 and mean**2 >= square)
    display = float(T) * sqrt(float(var)) / sqrt(n)
    return float(mean) + (-display if lower else display), var == 0, passed


def primary(rows):
    require(len(rows) == N and abs(student_cdf(float(T), N-1) - .95) < 1e-12, "Student quantile")
    low, flat_x, benefit = limit([r["d_utility"] for r in rows], True)
    high, flat_y, harm = limit([r["d_bad"] for r in rows], False)
    return dict(policy="R30", reference="reference", confidence=.95, critical=float(T), df=N-1,
                lower_utility=low, upper_bad=high, degenerate_utility=flat_x, degenerate_bad=flat_y,
                utility_ok=benefit, bad_ok=harm, promising=benefit and harm)
