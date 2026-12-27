"""Independent economic ledgers for three historical standard profiles. No solver imports."""
from __future__ import annotations

from collections import Counter, defaultdict
import math
from math import fsum
from fractions import Fraction
import numpy as np

from .evidence import require, same, integer, finite, sha

EPS = 1e-8
SCALE = 1 << 128


def close(x, y, label, limit=EPS):
    require(finite(x) and finite(y) and abs(x - y) <= limit, label)
    return abs(x - y)


def stream(seed, index):
    """Equivalent to child index of SeedSequence(seed).spawn(4). No interaction among children."""
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(index,)))


def attributes(n, seed):
    """Consume every prior profile draw to keep the public synthetic RNG aligned."""
    r = stream(seed, 0)
    zone = r.integers(4, size=n)
    pay = np.clip(r.lognormal(np.log(16_000), 0.59, n), 2500, 220000).round(2)
    digital = r.beta(2.1, 1.5, n)
    activity = (0.55 * r.beta(2, 2, n) + 0.45 * digital + r.normal(0, 0.09, n)).clip(0, 1)
    spend = (pay * (0.12 + 0.55 * activity + r.normal(0, 0.12, n)).clip(0.01, 0.95)).round(2)
    balance = (pay * r.lognormal(-0.04 + 0.4 * activity, 0.84, n)).round(2)
    segment = np.searchsorted([25_000, 65_000], pay + balance, side="right")
    risk = (0.046 - 0.026 * activity - 0.009 * np.log(pay / 16_000) + r.normal(0, 0.017, n)).clip(0.002, 0.15)
    deposit = r.random(n) < (0.18 + 0.12 * segment)
    r.uniform(0.8, 6, n)
    limit = r.random(n) < (0.32 + 0.36 * activity)
    r.uniform(0.45, 2.4, n)
    consent = r.random(n) < 0.74 + 0.13 * digital
    recent = r.poisson(0.72, n).clip(max=3)
    return dict(zone=zone, pay=pay, digital=digital, activity=activity, spend=spend,
                balance=balance, segment=segment, risk=risk, deposit=deposit,
                limit=limit, consent=consent, recent=recent)


def effects(n, seed):
    """Paired public scoring stream. Called once after all stored actions pass checks."""
    r = stream(seed, 2)
    shock = r.normal(0, 0.095)
    columns = []
    for spread, shift in ((0.27, shock), (0.31, -shock), (0.35, shock / 2)):
        latent = r.normal(shift - 0.5 * spread**2, spread, n)
        columns.append(np.clip(np.exp(latent), 0.30, 2.0))
    return columns


def digest_arrays(array_list):
    return sha(b''.join(np.asarray(a, dtype="<f8").tobytes() for a in array_list))


def forecast_check(plan, actual):
    close(plan["objective"], actual, "forecast")
    upper = plan["bound"]
    status = plan["status"]
    require(status in ("FEASIBLE", "OPTIMAL"), "status")
    if upper is None:
        require(plan["gap"] is None and status == "FEASIBLE", "no proof")
    else:
        require(finite(upper) and upper >= plan["objective"], "bound orientation")
        expected = (upper - plan["objective"]) / max(1e-9, abs(plan["objective"]))
        close(plan["gap"], expected, "relative gap", 1e-14)
        if status == "OPTIMAL":
            require(upper == actual, "optimal-label arithmetic")


def scaled(x):
    """Preserve exactly each stored binary64 coefficient under a common dyadic denominator."""
    num, den = x.as_integer_ratio()
    require(SCALE % den == 0, "unexpected coefficient exponent")
    return num * (SCALE // den)


def upward(num, denom):
    q = num / denom
    a, b = q.as_integer_ratio()
    return math.nextafter(q, math.inf) if a * denom < b * num else q


def certify_offers(d, decision):
    """Any nonnegative resource prices prove an upper bound on the forecast objective.

    Work in integer scale for binary64 values. Calculate two bounds for binary64 costs
    and exact integer VND commitments. Rounding to the next representable float only
    happens at output, not while comparing reduced values.
    """
    caps = d["capacities"]
    prices = decision["prices"]
    require(len(prices) == 1 + len(caps) and all(finite(x) and x >= 0 for x in prices), "price signs")
    *dual, q = map(scaled, prices)
    constant = sum(c * p for c, p in zip(caps, dual)) + q * int(d["budget"])
    same(float(int(d["budget"])), float(d["budget"]), "integer budget")
    charges = {}
    for k, cost in enumerate(d["fees"]):
        for h, gift in enumerate(d["gift"]):
            cash = cost + gift
            a, b = cash.as_integer_ratio()
            require((q * a) % b == 0, "multiplication scale")
            charges[k, h] = (cash, dual[k] + q * a // b, 1000 * dual[k] + q * round(cash * 1000))
    upper_bin = [0] * d["n"]
    upper_vnd = [0] * d["n"]
    positive = 0
    fields = ("id", "channel", "product", "cost", "value", "eligible")
    for i, k, h, cost, v, ok in zip(*(d[key] for key in fields), strict=True):
        fee, binary_charge, vnd_charge = charges[k, h]
        require(cost == fee and ok is True, "offer fee")
        if v <= 0:
            continue
        positive += 1
        val = scaled(v)
        if val - binary_charge > upper_bin[i]:
            upper_bin[i] = val - binary_charge
        if 1000 * val - vnd_charge > upper_vnd[i]:
            upper_vnd[i] = 1000 * val - vnd_charge
    same(decision["eligible_positive"], positive, "positive offers")
    same(decision["variables"], positive, "all profitable offers are represented")
    def proof(u, den):
        up = upward(u, den)
        a, b = decision["bound"].as_integer_ratio()
        diff_num = u * b - a * den
        gap = (u - sum(scaled(d["value"][r["offer"]]) for r in decision["rows"]) * (den // SCALE))
        require(gap >= 0, "negative primal-dual gap")
        close(decision["bound"], up, "dual bound reconstruction")
        return dict(upper_outward_k=up, excess_over_reported_k=diff_num / (den * b),
                    reported_below_dual=diff_num > 0, optimality_gap_at_most_k=upward(gap, den))
    return dict(offers=len(d["id"]), positive=positive,
                binary=proof(constant + sum(upper_bin), SCALE),
                exact_vnd=proof(1000 * constant + sum(upper_vnd), 1000 * SCALE))


def catalogue(d, seed):
    """Reconstruct eligibility and prices before inspecting any payoff from the paired stream."""
    n = d["n"]
    require(n == 10000 and d["budget"] == 25000 and d["period"] == 30, "P01 parameters")
    for name, want in dict(capacities=[600, 1500, 2200], days=[2, 29], contact_limit=2, shift_share=0.12,
                          margin=[135.0, 210.0, 235.0, 320.0, 155.0, 285.0], gift=[5.0, 8.0, 12.0, 15.0, 6.0, 9.0],
                          fees=[5.0, 0.9, 0.15]).items():
        same(d[name], want, "P01 " + name)
    w = attributes(n, seed)
    digital, activity = w["digital"], w["activity"]
    for field in ("consent", "recent", "risk"):
        require(np.array_equal(d[field], w[field]), "P01 profile " + field)
    prior = w["recent"]
    reach = w["consent"] & (prior < 2)
    same(d["excluded_consent"], int((~w["consent"]).sum()), "consent count")
    same(d["excluded_frequency"], int((w["consent"] & (prior >= 2)).sum()), "contact count")
    aptitude = [digital, 1 - activity, np.tanh(w["spend"] / 12_000), np.tanh(w["balance"] / 40_000),
              activity * digital, np.tanh(w["pay"] / 22_000) * (1 - w["risk"])]
    products = [digital > 0.30, activity < 0.68, w["spend"] >= 4000, w["balance"] >= 8000, activity > 0.40, w["pay"] > 13_000]
    channels = [activity > 0.12, np.ones(n, dtype=bool), digital >= 0.35]
    interest = [1.2 - 0.35 * digital, np.repeat(0.67, n), 0.94 * digital]
    view = {k: np.array(d[k]) for k in ("id", "product", "day", "channel", "base", "response", "value", "cost", "eligible")}
    require(all(v.shape == (len(d["id"]),) for v in view.values()), "P01 dimensions")
    require(view["eligible"].dtype.kind == "b" and view["eligible"].all(), "P01 eligibility")
    pos = 0
    worst = 0.0
    for p, valid in enumerate(products):
        no_contact = (0.014 + 0.13 * activity + 0.11 * aptitude[p]).clip(0.001, 0.95)
        lift = 0.018 + 0.071 * aptitude[p] - 0.027 * activity - 0.018 * prior
        for c, permitted in enumerate(channels):
            idx = np.flatnonzero(reach & valid & permitted)
            for day in (2, 29):
                piece = slice(pos, pos + len(idx))
                pos += len(idx)
                for key, expected in dict(id=idx, channel=c, product=p, day=day).items():
                    require(view[key].dtype.kind in "ui" and np.all(view[key][piece] == expected), "offer identity")
                tendency = (1 - 0.6 * abs(digital[idx] - day / 29)) * interest[c][idx]
                b = no_contact[idx]
                after = np.clip(b + tendency * lift[idx], 0.0, 1.0)
                gross = (after - b) * d["margin"][p]
                independent = gross - np.maximum(0, gross) * (0.12 + w["risk"][idx]) - d["gift"][p] * after - d["fees"][c]
                for key, want in dict(base=b, response=after, value=independent, cost=d["fees"][c] + d["gift"][p]).items():
                    miss = float(np.max(np.abs(view[key][piece] - want)))
                    require(miss <= 1e-12, "P01 independent price " + key)
                    worst = max(worst, miss)
    require(pos == len(d["id"]), "P01 omitted offer")
    return dict(reachable=int(reach.sum()), worst_price_or_probability_error=worst)


def p01_plan(d, plan):
    touched = set()
    slots = [0] * len(d["capacities"])
    cash = 0
    binary_cash = 0
    nominal = []
    for row in plan["rows"]:
        same(set(row), {"id", "offer", "channel"}, "P01 row")
        j, i, c = row["offer"], row["id"], row["channel"]
        require(integer(j, 0, len(d["value"]) - 1) and integer(i, 0, d["n"] - 1) and integer(c, 0, len(slots) - 1),
                "offer indices")
        require(d["eligible"][j] is True and d["id"][j] == i and d["channel"][j] == c and i not in touched,
                "P01 identity/duplicate")
        require(d["consent"][i] is True and d["recent"][i] < d["contact_limit"] and d["day"][j] in d["days"],
                "P01 contact rules")
        touched.add(i)
        slots[c] += 1
        require(slots[c] <= d["capacities"][c], "P01 capacity")
        j_cash = d["fees"][c] + d["gift"][d["product"][j]]
        require(j_cash == d["cost"][j] and j_cash == round(j_cash * 1000) / 1000, "VND commitment")
        cash += round(j_cash * 1000)
        binary_cash += scaled(j_cash)
        nominal.append(d["value"][j])
    require(cash <= d["budget"] * 1000, "P01 budget")
    require(binary_cash <= scaled(d["budget"]), "P01 binary budget")
    forecast = fsum(nominal)
    forecast_check(plan, forecast)
    return dict(contacts=len(touched), committed_k=cash / 1000, loads=slots, objective=forecast)


def p01_score(d, plan, latent, account):
    demand, sensitivity, risk_event = latent
    sales, margin, payments, loss, diverted = [], [], [], [], []
    native, fees, gifts = [], [], []
    for row in plan["rows"]:
        i, j, c = row["id"], row["offer"], row["channel"]
        p = d["product"][j]
        before = d["base"][j]
        natural = min(1.0, max(0.0, before * float(demand[i])))
        increment = (d["response"][j] - before) * float(sensitivity[i])
        actual = min(1.0, max(0.0, natural + increment + 0.04 * (float(demand[i]) - 1.0)))
        delta = actual - natural
        margin.append(delta * d["margin"][p])
        sales.append(delta)
        fees.append(d["fees"][c])
        gifts.append(actual * d["gift"][p])
        payments.append(fees[-1] + gifts[-1])
        loss.append(max(margin[-1], 0.0) * min(1.0, d["risk"][i] * float(risk_event[i])))
        diverted.append(max(margin[-1], 0.0) * d["shift_share"])
        native.append(margin[-1] - payments[-1] - diverted[-1] - loss[-1])
    kpi = fsum([fsum(margin), -fsum(fees), -fsum(gifts), -fsum(loss), -fsum(diverted)])
    info = dict(account, kpi=kpi, extra_sales=fsum(sales), loss_k=fsum(loss), shift_k=fsum(diverted),
              expected_cost_k=fsum(payments), harmful=sum(y < 0 for y in sales))
    extra = dict(gross_k=fsum(margin), fees_k=fsum(fees), expected_gifts_k=fsum(gifts),
               negative_net_contacts=sum(x < 0 for x in native), native_order_k=float(np.sum(native)))
    return info, extra


def p01(case):
    d, s, actions = case["data"], case["seed"], case["decisions"]
    verification = catalogue(d, s)
    accounts = {k: p01_plan(d, x) for k, x in actions.items()}
    verification["dual"] = certify_offers(d, actions["solve"])
    latent = effects(d["n"], s)
    verification["latent_sha256_le64"] = digest_arrays(latent)
    return {k: p01_score(d, x, latent, accounts[k]) for k, x in actions.items()}, verification



def crew_inputs(d, seed):
    """Reconstruct public attributes in the two generation streams, including previous assignments."""
    n = len(d["jobs"])
    require(n == 1800 and len(d["staff"]) == 120, "P07 shape")
    w = attributes(n, seed)
    r = stream(seed, 1)
    for j, person in enumerate(d["staff"]):
        primary = int(r.integers(3))
        full = (r.random() >= 0.62) or j < 4
        same(person, dict(region=j % 4, minutes=360, skills=[0, 1, 2] if full else [primary]), "P07 staff")
    for i, job in enumerate(d["jobs"]):
        zone = int(w["zone"][i])
        skill = 2 if w["deposit"][i] else int(w["limit"][i])
        duration = int(r.choice([15, 20, 30, 40])) + 5 * skill
        old = int(zone + 4 * r.integers(30)) if r.random() < 0.70 else None
        due = int(r.choice([160, 300, 480]))
        worth = 20.0 + 48.0 * float(w["activity"][i]) + 12.0 * int(w["segment"][i]) + 20.0 * skill
        expected = dict(id=i, region=zone, skill=skill, minutes=duration, previous=old, switch=18.0, due=due, value=worth)
        same(job, expected, "P07 generated job")


def region_bound(d):
    """Fractional regional bound. Relax the indivisibility and per-person limits, keep time by region."""
    pool = defaultdict(list)
    stock = Counter()
    for j, person in enumerate(d["staff"]):
        stock[person["region"]] += person["minutes"]
        for skill in person["skills"]:
            pool[person["region"], skill].append(j)
    classes = defaultdict(list)
    edges = 0
    for job in d["jobs"]:
        region = job["region"]
        minutes = job["minutes"]
        possible = [j for j in pool[region, job["skill"]] if d["staff"][j]["minutes"] >= minutes]
        if not possible:
            continue
        fee = Fraction(job["switch"])
        value = Fraction(job["value"])
        eligible = job["previous"] is None or job["previous"] in possible
        best = value if eligible else value - fee
        edges += sum(value > 0 if job["previous"] in (None, j) else value > fee for j in possible)
        if best > 0:
            classes[region].append((best / minutes, minutes))
    total = Fraction()
    for zone, items in classes.items():
        left = stock[zone]
        for rate, minutes in sorted(items, reverse=True):
            take = min(left, minutes)
            total += rate * take
            left -= take
            if not left:
                break
    return upward(total.numerator, total.denominator), edges


def p07_plan(d, plan):
    """First partition jobs by employee, then EDD within each separate queue."""
    crew = d["staff"]
    jobs = {job["id"]: job for job in d["jobs"]}
    require(len(jobs) == len(d["jobs"]), "P07 unique job")
    assigned = {}
    tasks = defaultdict(list)
    pending = plan["queue"]
    require(type(pending) is list and all(integer(i) for i in pending), "P07 queue")
    for r in plan["rows"]:
        same(set(r), {"id", "staff"}, "P07 row")
        j, i = r["staff"], r["id"]
        require(integer(i) and i in jobs and i not in assigned, "P07 once")
        require(integer(j, 0, len(crew) - 1), "P07 staff index")
        job = jobs[i]
        require(job["region"] == crew[j]["region"] and job["skill"] in crew[j]["skills"], "P07 skill/zone")
        assigned[i] = j
        tasks[j].append(job)
    require(len(pending) == len(set(pending)) and
            set(pending) == jobs.keys() - assigned.keys(), "P07 queue partition")
    late = []
    costs = []
    spent = []
    switches = 0
    for j, person in enumerate(crew):
        now = 0
        for job in sorted(tasks[j], key=lambda item:(item["due"], item["id"])):
            require(integer(job["minutes"], 1) and integer(job["due"]), "P07 timing")
            now += job["minutes"]
            if now > job["due"]:
                late.append(now - job["due"])
            if job["previous"] is not None and job["previous"] != j:
                switches += 1
                costs.append(job["switch"])
        require(now <= person["minutes"], "P07 employee overtime")
        spent.append(now)
    gross = fsum(jobs[i]["value"] for i in assigned)
    changes = fsum(costs)
    nominal = gross - changes
    forecast_check(plan, nominal)
    failure = len(late) + len(pending)
    load = max((100 * a / person["minutes"] for a, person in zip(spent, crew) if person["minutes"]), default=0.0)
    ledger = dict(served=len(assigned), queued=len(pending), switches=switches, switch_cost_k=changes,
                late_count=failure, late_pct=100 * failure / len(jobs), minutes_used=sum(spent),
                peak_load_pct=load, objective=nominal)
    return ledger, dict(served_after_due=len(late), lateness_minutes=sum(late), gross_nominal_k=gross,
                       full_staff=sum(a == x["minutes"] for a, x in zip(spent, crew)),
                       unused_minutes=sum(x["minutes"] for x in crew) - sum(spent))


def p07_score(d, plan, demand, account):
    jobs = {j["id"]: j for j in d["jobs"]}
    ledger, extra = account
    done = {r["id"] for r in plan["rows"]}
    values = {i: jobs[i]["value"] * float(demand[i]) for i in done}
    gross = fsum(values.values())
    # Secondary exact-order check of the historical floating-point convention.
    conventional = 0.0
    for i in sorted(done, key=lambda key:(jobs[key]["due"], key)):
        conventional += values[i]
    return (dict(ledger, kpi=gross - ledger["switch_cost_k"]),
            dict(extra, gross_k=gross, native_order_k=conventional - ledger["switch_cost_k"]))


def p07(case):
    d, s, actions = case["data"], case["seed"], case["decisions"]
    crew_inputs(d, s)
    accounts = {k: p07_plan(d, x) for k, x in actions.items()}
    upper, edges = region_bound(d)
    same(edges, actions["solve"]["edges"], "P07 candidate count")
    require(all(acc[0]["objective"] <= upper for acc in accounts.values()), "P07 regional bound")
    demand = effects(len(d["jobs"]), s)[0]
    details = dict(eligible_employee_job_pairs=edges, regional_upper_k=upper,
                 latent_sha256_le64=digest_arrays([demand]))
    return {k: p07_score(d, x, demand, accounts[k]) for k, x in actions.items()}, details



def cycle(day):
    return (1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74)[day % 7] * (1.45 if day % 14 == 3 else 1.0)


def available_mean(seq):
    known = [x for x in seq if x >= 0]
    return sum(known) / max(len(known), 1)


def atm_inputs(d, seed):
    """Calendar from observed -42 through -1 only. Unknown cells never enter either mean."""
    n = len(d["ids"])
    require(n == 180, "P13 size")
    for name, target in dict(ids=list(range(n)), first_day=-42, cutoff=-1, visits=(180 * 14 * 24) // 100,
                            trip_cost=25, holding=1, penalty=12).items():
        same(d[name], target, "P13 " + name)
    r = stream(seed, 1)
    mean = r.uniform(2.2, 7.4, n)
    cap = r.integers(15, 40, n)
    start = r.integers(0, cap + 1)
    same(d["capacities"], cap.tolist(), "P13 machine capacities")
    same(d["initial"], start.tolist(), "P13 opening balance")
    history = r.poisson(np.outer(mean, [cycle(j) for j in range(-42, 0)]))
    delays = r.choice([0, 1, 3], history.shape, p=[0.80, 0.15, 0.05])
    unavailable = (delays >= np.arange(42, 0, -1)) | (r.random(history.shape) < 0.03)
    history[unavailable] = -1
    same(d["history"], history.tolist(), "P13 historical cells")
    for i, row in enumerate(d["history"]):
        adjusted = [x / cycle(j) for j, x in enumerate(row) if x != -1]
        level = fsum(adjusted) / max(1, len(adjusted))
        booking = []
        for t in range(14):
            visible = [x for x in row[t::14] if x >= 0]
            forecast = (sum(visible) + 2 * level * cycle(t)) / (2 + len(visible))
            booking.append(math.floor(forecast + 0.5))
        same(d["forecast"][i], booking, "P13 reconstructed forecast")
        same(d["terminal"][i], min(d["capacities"][i], math.floor(level + 0.5)), "P13 terminal target")
    return int(unavailable.sum())


def atm_demand(history, seed):
    """Independent future path, not a forecast fitted to a committed action."""
    n = len(history)
    daily = np.array([cycle(t) for t in range(14)])
    level = np.array([available_mean(row) for row in history])
    last = np.array([available_mean(row[-7:]) for row in history])
    noise = stream(seed, 3)
    shared = noise.lognormal(-(0.19**2) / 2, 0.19, 14)
    individual = noise.lognormal(-(0.14**2) / 2, 0.14, n)
    by_day = daily / daily.mean()
    rate = np.outer(0.75 * level + 0.25 * last, by_day) * shared
    # The recorded configuration used a 100% stress factor. Preserve multiply/divide order.
    rate = (rate * individual[:, None]) * 100 / 100
    return noise.poisson(rate).tolist(), level.tolist()


def calendar(d, plan):
    cap = dict(zip(d["ids"], d["capacities"], strict=True))
    horizon = len(d["forecast"][0])
    rows = plan["rows"]
    require(type(rows) is list and len(rows) <= d["visits"], "P13 visit cap")
    stops = {}
    for r in rows:
        same(set(r), {"id", "day", "target"}, "P13 row keys")
        machine, day, amount = r["id"], r["day"], r["target"]
        require(integer(machine) and machine in cap and integer(day, 0, horizon - 1), "P13 machine/day")
        require(integer(amount, 1, cap[machine]), "P13 target")
        require((machine, day) not in stops, "P13 duplicate stop")
        stops[machine, day] = amount
    return stops


def inventory(d, stops, asks):
    """Derive the physical ledger one machine at a time. Quantities are integer bundles."""
    h = len(d["forecast"][0])
    totals = Counter()
    stats = []
    for pos, code in enumerate(d["ids"]):
        start = stock = d["initial"][pos]
        cap = d["capacities"][pos]
        terminal = d["terminal"][pos]
        require(0 <= start <= cap and 0 <= terminal <= cap, "P13 levels")
        require(len(asks[pos]) == h, "P13 demand length")
        record = Counter()
        for t, need in enumerate(asks[pos]):
            require(integer(need), "P13 demand")
            if (code, t) in stops:
                target = stops[code, t]
                record["trips"] += 1
                if target <= stock:
                    record["empty"] += 1
                else:
                    record["drop"] += target - stock
                    stock = target
            require(stock <= cap, "P13 stock after visit")
            record["asked"] += need
            served = min(stock, need)
            record["filled"] += served
            if served < need:
                record["out"] += 1
            stock -= served
            record["idle"] += stock
            require(start + record["drop"] == record["filled"] + stock, "P13 daily conservation")
        record["end"] = stock
        record["short"] = record["asked"] - record["filled"]
        record["tail"] = max(terminal - stock, 0)
        stats.append(record)
        totals.update(record)
    require(len(stops) == totals["trips"], "P13 stop accounting")
    require(sum(d["initial"]) + totals["drop"] == totals["filled"] + totals["end"], "P13 network conservation")
    cost = dict(transport_k=totals["trips"] * d["trip_cost"], holding_k=totals["idle"] * d["holding"],
              shortage_cost_k=totals["short"] * d["penalty"], terminal_cost_k=totals["tail"] * d["penalty"])
    ledger = dict(cost, kpi=-sum(cost.values()), trips=totals["trips"], empty_trips=totals["empty"],
                terminal_shortfall_bundles=totals["tail"], demand_bundles=totals["asked"],
                delivered_bundles=totals["drop"], final_bundles=totals["end"],
                shortage_bundles=totals["short"], shortage_k=totals["short"] * 5000,
                machine_days_short=totals["out"], idle_bundle_days=totals["idle"],
                average_idle_k=totals["idle"] * 5000 / h,
                fill_rate=totals["filled"] / totals["asked"] if totals["asked"] else None)
    return ledger, stats


def require_periodic(stops, horizon):
    """At fixed visit count, admissible baseline dates are rotations of the cyclic grid."""
    times = defaultdict(set)
    for code, t in stops:
        times[code].add(t)
    for days in times.values():
        grid = [j * horizon // len(days) for j in range(len(days))]
        valid = any({(start + offset) % horizon for offset in grid} == days for start in days)
        require(valid, "P13 periodic spacing")


def p13(case):
    d, s, actions = case["data"], case["seed"], case["decisions"]
    invisible = atm_inputs(d, s)
    schedules = {k: calendar(d, x) for k, x in actions.items()}
    expected = {(i, t): min(d["capacities"][i], target + 2) for (i, t), target in schedules["solve"].items()}
    same(schedules["buffered"], expected, "P13 same days and capped +2")
    require(all(level == d["capacities"][i] for (i, t), level in schedules["baseline"].items()),
            "P13 full baseline")
    require_periodic(schedules["baseline"], len(d["forecast"][0]))
    objectives = {}
    for name, stops in schedules.items():
        forecast, _ = inventory(d, stops, d["forecast"])
        objectives[name] = forecast["kpi"]
        forecast_check(actions[name], objectives[name])
    require(objectives["solve"] >= max(objectives.values()), "P13 forecast ordering")
    asks, means = atm_demand(d["history"], s)
    n = 14 * len(asks)
    mae = fsum(abs(d["forecast"][i][t] - need) for i, row in enumerate(asks) for t, need in enumerate(row)) / n
    flat = fsum(abs(means[i] - need) for i, row in enumerate(asks) for need in row) / n
    outcomes = {}
    machine = {}
    for name, stops in schedules.items():
        m, facts = inventory(d, stops, asks)
        machine[name] = facts
        m.update(forecast_mae=mae, constant_mae=flat, objective=objectives[name])
        outcomes[name] = (m, dict(native_order_k=m["kpi"], fulfilled_bundles=m["demand_bundles"] - m["shortage_bundles"],
                               machines_with_loss=sum(x["short"] > 0 for x in facts),
                               machines_below_90pct=sum(10 * x["filled"] < 9 * x["asked"] for x in facts),
                               operating_cost_k=-m["kpi"] - m["terminal_cost_k"]))
    # Shared dates and no withdrawal imply pathwise monotonicity in visit targets.
    affected = 0
    for nominal, reserve in zip(machine["solve"], machine["buffered"], strict=True):
        require(reserve["short"] <= nominal["short"] and reserve["idle"] >= nominal["idle"]
                and reserve["tail"] <= nominal["tail"], "P13 service monotonicity")
        affected += int(reserve["short"] < nominal["short"])
    return outcomes, dict(hidden_in_history=invisible, ask_sha256_le_i64=sha(np.asarray(asks, dtype="<i8").tobytes()),
                         fewer_shortages_on_machines=affected, forecasts=objectives,
                         changed_targets=sum(y != expected[i, t] for (i, t), y in schedules["solve"].items()))
