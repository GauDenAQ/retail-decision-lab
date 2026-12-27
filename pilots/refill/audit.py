"""Independent replay using only pre-decision input generation and JSON decisions."""

from math import fsum, isfinite

import numpy as np

from .spec import N, check, digest, header, public


def draws(data, rng, scenario):
    """Recreate the hidden process independently, including the week-two draw."""
    levels = {"base": 100, "shift": 40, "reversal": 40, "moderate": 60}
    def avg(values):
        clean = [x for x in values if x != -1]
        return sum(clean) / max(1, len(clean))

    base = [0.75 * avg(row) + 0.25 * avg(row[-7:]) for row in data["history"]]
    phase = np.array([1., .82, .86, .97, 1.14, 1.24, .74] * 2)
    phase[3] *= 1.45
    phase /= phase.mean()
    days = rng.lognormal(-.19**2 / 2, .19, 14)
    local = rng.lognormal(-.14**2 / 2, .14, len(base))
    rates = np.array(base)[:, None] * phase * days * local[:, None]
    demands = rng.poisson(rates * levels[scenario] / 100)
    if scenario == "reversal":
        demands[:, 7:] = rng.poisson(rates[:, 7:] * 160 / 100)
    return demands.tolist()


def means(history):
    """Reconstruct only the forecast means, without any fit or policy functions."""
    sums, counts = [0] * 14, [0] * 14
    for row in history:
        for t, x in enumerate(row):
            if x >= 0:
                sums[t % 14] += x
                counts[t % 14] += 1
    pooled = sum(sums) / max(1, sum(counts))
    phase = [s/n if n else pooled for s, n in zip(sums, counts)]
    common = fsum(phase) / 14
    factors = [v / common if common else 1. for v in phase]
    answer = []
    for row in history:
        valid = [(t, x, 1 + (t >= 35)) for t, x in enumerate(row) if x >= 0]
        exposure = fsum(weight * factors[t % 14] for t, _, weight in valid)
        level = sum(x * weight for _, x, weight in valid) / exposure if exposure else common
        answer.append([level * f for f in factors])
    return answer


def _tail_score(a, lam):
    """a * P(X=a | X>=a) by a positive series, independent of SciPy's gamma function."""
    term = total = 1.0
    for i in range(1, 512):
        term *= lam / (a+i)
        total += term
        if term <= 1e-15 * total:
            return a / total
    raise ArithmeticError("series did not converge")


def check_factor(factor, method, mu, start, view):
    if type(factor) not in (float, int) or not .2 <= factor <= 2:
        return False
    if start == 0 or method in {"baseline", "reference", "state"}:
        return factor == 1
    stock, served = view
    width = len(stock[0])
    exposure = fsum(sum(line[start-width:start]) for line in mu)
    h = exposure / (2 * width)
    if not h:
        return factor == 1
    if method in ("simple", "naive"):
        expected = (sum(map(sum, served)) + h) / (exposure + h)
        return abs(factor - min(2, max(.2, expected))) < 1e-10
    # Check optimality conditions directly, without searching for a new multiplier.
    terms = [h * (1 - factor)]
    for i, line in enumerate(stock):
        for j, amount in enumerate(line):
            lam = factor * mu[i][start-width+j]
            if amount > 0 and lam > 0:
                sold = served[i][j]
                terms.append(sold - lam if sold < amount else _tail_score(amount, lam))
    score = fsum(terms)
    tol = 1e-9 * (h + exposure)
    return (abs(score) <= tol or (factor == .2 and score < 0) or (factor == 2 and score > 0))


def validate(data, triples):
    if type(triples) is not list or len(triples) > data["visits"]:
        raise ValueError("invalid calendar or exhausted quota")
    slots = {}
    last = (-1, -1)
    for row in triples:
        if type(row) is not list or len(row) != 3 or any(type(x) is not int for x in row):
            raise ValueError("invalid triple")
        i, day, target = row
        if (not 0 <= i < len(data["ids"]) or not 0 <= day < 14
                or not 1 <= target <= data["capacities"][i]):
            raise ValueError("id, day or capacity")
        if (day, i) <= last:
            raise ValueError("duplicate or unordered appointment")
        slots[day, i] = target
        last = (day, i)
    return slots


def ledger(data, triples, requests):
    """Scalar replay by machine. Also reconstruct precisely the information each epoch saw."""
    slots = validate(data, triples)
    all_stock, all_paid = [], []
    initial, terminal = data["initial"], data["terminal"]
    trip_empty = idle = lost = shortage_days = zero = exhausted = final = gap = loaded = 0
    period_cost = [0, 0, 0, 0]
    for i, line in enumerate(requests):
        if len(line) != 14:
            raise ValueError("missing events")
        remaining = initial[i]
        served = delivered = 0
        before, paid = [], []
        for t, need in enumerate(line):
            target = slots.get((t, i), 0)
            load = max(0, target - remaining)
            trip_empty += target > 0 and not load
            delivered += load
            remaining += load
            before.append(remaining)
            zero += remaining == 0
            if not 0 <= remaining <= data["capacities"][i]:
                raise ValueError("invalid stock")
            quantity = min(need, remaining)
            paid.append(quantity)
            served += quantity
            lost += need - quantity
            shortage_days += need > quantity
            remaining -= quantity
            idle += remaining
            exhausted += remaining == 0
            index = (t >= 4) + (t >= 7) + (t >= 10)
            period_cost[index] += 25 * (target > 0) + remaining + 12 * (need - quantity)
            if initial[i] + delivered != served + remaining:
                raise ArithmeticError("daily conservation")
        all_stock.append(before)
        all_paid.append(paid)
        loaded += delivered
        final += remaining
        gap += max(0, terminal[i] - remaining)
    period_cost[-1] += 12 * gap
    total = sum(map(sum, requests))
    if sum(initial) + loaded != total - lost + final:
        raise ArithmeticError("fleet imbalance")
    result = dict(score=float(-sum(period_cost)), status="FEASIBLE", violations=0,
                  trips=len(slots), empty_trips=trip_empty, transport_k=25 * len(slots),
                  holding_k=idle, idle_bundle_days=idle, shortage_cost_k=12 * lost,
                  terminal_cost_k=12 * gap, terminal_shortfall_bundles=gap,
                  demand_bundles=total, delivered_bundles=loaded, final_bundles=final,
                  shortage_bundles=lost, machine_days_short=shortage_days,
                  depleted_days=exhausted, zero_supply_days=zero,
                  fill_rate=(total-lost) / total if total else None,
                  decision_hash=digest(triples))
    return result, [all_stock, all_paid], period_cost


def _audit(record):
    seed, scenario = record["seed"], record["scenario"]
    check(seed, scenario)
    data, rng = public(seed)
    if (data["visits"], data["trip_cost"], data["holding"], data["penalty"]) != (604, 25, 1, 12):
        return ["P13 settings changed"]
    meta = header(data, seed, scenario)
    if set(record) != set(meta) | {"methods", "updates", "decisions"}:
        return ["unexpected or missing record fields"]
    if type(record["n"]) is not int or record["n"] != N or any(record[k] != v for k, v in meta.items()):
        return ["metadata or input hash mismatch"]
    required = {"baseline", "reference", "candidate", "simple", "state", "naive"}
    for table in ("methods", "updates", "decisions"):
        if type(record[table]) is not dict or set(record[table]) != required:
            return [table + " keys"]
    requests = draws(data, rng, scenario)
    mu = means(data["history"])
    errors = []
    for key in sorted(required):
        triples = record["decisions"][key]
        card, observed, _ = ledger(data, triples, requests)
        # The two frozen calendars must still be their full initial plans.
        # Every adaptive policy started from the unmodified reference, even
        # though its executed calendar generally differs after day three.
        source = "baseline" if key == "baseline" else "reference"
        original = record["decisions"][source]
        card["initial_hash"] = digest(["P13/opening/v1", meta["input_hash"], key,
                                       source, original])
        submitted = record["methods"][key]
        if type(submitted) is not dict or submitted.keys() != card.keys():
            errors.append(key + ".fields")
            continue
        for k, v in card.items():
            raw = submitted[k]
            if type(raw) is not type(v) or raw != v or (type(v) is float and not isfinite(raw)):
                errors.append(key + "." + k)
        if key not in ("baseline", "reference"):
            if [x for x in triples if x[1] < 4] != [
                    x for x in record["decisions"]["reference"] if x[1] < 4]:
                errors.append(key + ".initial commitments")
        if key == "simple" and any(t >= 4 and y < min(3, data["capacities"][i])
                                   for i, t, y in triples):
            errors.append("simple.buffer")
        updates = record["updates"][key]
        if type(updates) is not list or len(updates) != 4:
            errors.append(key + ".timing")
            continue
        prev, remaining = 0, data["visits"]
        for mark, t, u in zip(updates, (0, 4, 7, 10), (4, 7, 10, 14)):
            view = data["initial"] if t == 0 else [
                [line[prev:t] for line in field] for field in observed]
            block = [r for r in triples if t <= r[1] < u]
            if (type(mark) is not dict or set(mark) != {"day", "remaining", "observed", "committed", "factor"}
                    or type(mark["day"]) is not int or mark["day"] != t
                    or type(mark["remaining"]) is not int or mark["remaining"] != remaining
                    or mark["observed"] != digest(view) or mark["committed"] != digest(block)
                    or not check_factor(mark["factor"], key, mu, t, view)):
                errors.append(f"{key}.epoch{t}")
            remaining -= len(block)
            prev = t
    return errors


def audit(record: dict) -> list[str]:
    """Never reruns a policy, calls a solver, or uses its reported forecasts."""
    if type(record) is not dict:
        return ["expected JSON object"]
    try:
        return _audit(record)
    except (TypeError, ValueError, KeyError, IndexError, ArithmeticError, RecursionError) as exc:
        return [f"invalid evidence: {exc}"]
