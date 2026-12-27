"""Scalar check on saved P03 plans. Capacity in hundredths of kVND, no solver."""

from datetime import date
from math import expm1, fsum
from . import close, read, require

# maturity month, demand days, demand per thousand, quota %, fit, spread in bp
TERMS = {
    3: (1, 91, 18, 42, 1.12, 165),
    6: (4, 182, 30, 60, 1.0, 190),
    12: (10, 365, 22, 40, 0.82, 215),
}
DEN = 365 * 10_000


def eligible(world):
    for i, amount in enumerate(world["deposit"]):
        if amount <= 0 or not world["consent"][i] or world["recent"][i] >= 2:
            continue
        day = 1 + i % 30
        activity = float(world["activity"][i])
        digital = float(world["digital"][i])
        group = int(world["segment"][i]) * 4 + 2 * (activity > 0.5) + (day > 15)
        p0 = 1.0 if activity > 0.82 else 0.26 + 0.40 * activity + 0.13 * digital
        slope = 0.01 + 0.021 * digital
        cents = round(float(amount) * 100)
        balance = round(float(world["balance"][i]) * 100)
        yield (group, day, p0, slope, cents, balance)


def nominal(people, rows):
    rates = {r["group"]: (r["months"], r["bp"]) for r in rows}
    require(
        len(rates) == len(rows) and set(rates) <= {p[0] for p in people}, "P03 group"
    )
    require(
        all(months in TERMS and bp in (10, 20, 30) for months, bp in rates.values()),
        "P03 invitation",
    )
    total = sum(p[4] for p in people)
    expected = {t: [] for t in TERMS}
    invited = {t: 0 for t in TERMS}
    costs = []
    committed = 0
    for group, day, p0, slope, principal, balance in people:
        if group not in rates:
            continue
        months, bp = rates[group]
        maturity, _, _, _, fit, _ = TERMS[months]
        days = (date(2027, maturity, day) - date(2026, 10, day)).days
        invited[months] += principal
        committed += principal * bp * days + 40 * DEN
        additional = -(1 - p0) * expm1(-fit * bp * slope)
        transferred = min(balance, 0.21 * principal)
        expected[months].append(additional * (principal - transferred) * days)
        costs.append(
            ((p0 + additional) * bp * principal + 60 * additional * transferred) * days
        )
    require(committed <= 5 * 365 * total, "P03 budget")
    incomes = []
    for months, (_, days, rate, cap, _, spread) in TERMS.items():
        require(invited[months] * 100 <= cap * total, "P03 quota")
        demand = total * rate * days / 1000
        flow = fsum(expected[months])
        incomes.append(spread * min(flow, demand) - 25 * max(0, flow - demand))
    score = (fsum(incomes) - fsum(costs)) / (100 * DEN) - 0.4 * len(costs)
    return score, committed / (100 * DEN), len(costs)


def challenge(make_world):
    item = read("pilots/round1/invalid.json")["record"]
    require(
        item["seed"] == 135912259 and item["scenario"] == "base" and item["n"] == 8000,
        "P03 rejected case",
    )
    known, _ = make_world(item["n"], item["seed"])
    people = list(eligible(known))
    require(len(people) == item["eligible"] == 1544, "P03 eligible")
    result = {}
    for key in ("reference", "candidate"):
        chosen = item["decisions"][key]["rows"]
        score, reserved, count = nominal(people, chosen)
        close(reserved, item["methods"][key]["reserved_k"], "P03 commitment")
        require(count == item["methods"][key]["contacts"], "P03 contacts")
        result[key] = score
    close(
        result["reference"],
        item["decisions"]["reference"]["objective"],
        "nominal reference",
    )
    qa = read("quality/crosscheck/verified.json")["excluded_initial_deposits"]
    close(result["candidate"], qa["challenger"], "nominal challenger")
    gain = result["candidate"] - result["reference"]
    require(gain > 0, "P03 feasible counterexample")
    return dict(
        reference_k=round(result["reference"], 6),
        challenger_k=round(result["candidate"], 6),
        nominal_gain_k=round(gain, 6),
        eligible=len(people),
    )
