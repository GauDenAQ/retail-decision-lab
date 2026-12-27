"""Scalar or alternate score reconstructions. Reuse legacy input generators, no study graders."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from itertools import product
from math import exp, fsum, isclose, sqrt

import numpy as np

from retail_lab.world import make_world


def valid(test, label):
    if not test:
        raise ValueError(label)


def close(a, b):
    valid(isclose(float(a), float(b), abs_tol=1e-7, rel_tol=1e-10), f"replay mismatch {a} vs {b}")


def capital(pairs):
    from projects.P04 import model
    from research.p04_audit.audit import _ledger, POLICY

    seed = pairs["base"]["seed"]
    data = model.generate(make_world(3000, seed)[0], {})
    for label, record in pairs.items():
        c = {**POLICY, "n": 3000, "util_shock": 1 if label == "base" else 1.10}
        ledger = _ledger(seed, data, c)
        for method, indices in record["decisions"].items():
            benchmark = record["methods"][method]
            picks = [ledger[j] for j in indices]
            valid(len({i for i, *_ in picks}) == len(picks), "duplicate policy id")
            limits = 0.95 if method == "reference" else 1
            before, after = Counter(), Counter()
            for i, _, expected, actual in picks:
                r = data["profiles"][i]["region"]
                before[r] += expected.capital
                after[r] += actual.capital
            planned = fsum(before.values())
            valid(
                planned <= 165000 * limits + 1e-7 and max(before.values()) <= 51150 * limits + 1e-7,
                "planning caps",
            )
            valid(fsum(x[2].loss for x in picks) <= 15000 + 1e-7, "expected loss")
            valid(sum(x[1] == "review" for x in picks) <= 60, "review slots")
            net = fsum(x[3].net for x in picks)
            charge = max(0, 165000 - planned) / 50
            excess = max(
                fsum(after.values()) - 165000, sum(max(0, a - 51150) for a in after.values())
            )
            close(net, benchmark["net_k"])
            close(charge, benchmark["fee_k"])
            close(excess, benchmark["penalty_k"])
            close(net - charge - excess, benchmark["score"])
    return {
        "policy_scenarios": sum(len(v["methods"]) for v in pairs.values()),
        "same_proposals": pairs["base"]["input_hash"] == pairs["shift"]["input_hash"],
    }


def portfolio(pairs):
    seed = pairs["base"]["seed"]
    keys = list(product(range(3), range(2), range(4)))
    returns = np.array([0.038 + 0.017 * p + 0.011 * t + 0.0011 * g for p, t, g in keys])
    correlations = {}
    for scenario, row in pairs.items():
        rho = 0.60 if scenario == "base" else 0.90
        rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(3,)))
        # Generate latent factors in the order of the P08 contract. Count shared components.
        common = rng.standard_normal(1200)
        regional, family = rng.standard_normal((1200, 4)), rng.standard_normal((1200, 3))
        noise = rng.standard_normal((1200, 24))
        latent = np.column_stack(
            [
                sqrt(rho) * common
                + sqrt((1 - rho) / 3) * (regional[:, g] + family[:, p] + noise[:, j])
                for j, (p, t, g) in enumerate(keys)
            ]
        )
        severity = [0.009 + 0.007 * p + 0.004 * t + 0.0008 * g for p, t, g in keys]
        values = np.clip(severity * np.exp(0.63 * latent - 0.5 * 0.63**2), 0.0001, 0.16)
        corr = np.corrcoef(latent.T)
        close_groups = corr[0, 4]
        disjoint = corr[0, 9]
        valid(
            abs(close_groups - (2 + rho) / 3) < 0.07 and abs(disjoint - rho) < 0.08,
            "factor correlation",
        )
        correlations[scenario] = dict(
            same_family_and_region=round(close_groups, 6),
            different_family_and_region=round(disjoint, 6),
        )
        for name, plan in row["decisions"].items():
            w = np.array(plan["weights"])
            close(w.sum(), 1)
            valid(w.min() >= -1e-8 and w.max() <= 0.10 + 1e-8, "weight")
            tensor = w.reshape(3, 2, 4)
            valid(
                max(tensor.sum((1, 2))) <= 0.47 + 1e-8
                and max(tensor.sum((0, 1))) <= 0.37 + 1e-8
                and tensor[:, 0].sum() >= 0.42 - 1e-8,
                "concentration",
            )
            loss = values @ w * 10000
            cvar = fsum(sorted(loss)[-60:]) / 60
            cost = 19 * fsum(abs(x - 1 / 24) for x in w)
            gain = fsum(w * returns) * 10000 - loss.mean() - cost
            saved = row["methods"][name]
            close(cost, saved["fee"])
            close(cvar, saved["cvar"])
            close(gain - 0.45 * cvar, saved["score"])
    return {"policy_scenarios": 6, "empirical_latent_correlation": correlations}


def retention(pairs):
    seed = pairs["base"]["seed"]
    world, truth = make_world(5000, seed)
    activity = world["activity"]
    previous = (activity + world["rng"].normal(0.16, 0.19, 5000)).clip(0, 1)

    def logistic(z):
        return 1 / (1 + exp(-z))

    for scenario, row in pairs.items():
        shift = 0 if scenario == "base" else -0.8
        for name, choices in row["decisions"].items():
            spent, margins, impacts = len(choices) * 5, [], []
            valid(
                spent <= 3250 and len({x["id"] for x in choices}) == len(choices),
                "budget or duplicate",
            )
            visits, natural = 0, 0
            for item in choices:
                i, arm = item["id"], item["arm"]
                age = world["recent"][i]
                decline = previous[i] - activity[i]
                valid(arm in {1, 2} and item["day"] == (1 if arm == 1 else 7), "wrong arm or date")
                valid(
                    world["consent"][i] and age < 2 and activity[i] <= 0.65 and decline >= 0.08,
                    "contact guard",
                )
                a, d = activity[i] - 0.40, world["digital"][i] - 0.50
                g, r = world["segment"][i] - 1, decline - 0.25
                z = -0.45 + 3.66 * a + 0.60 * d - 2.56 * r - 0.18 * age + 0.12 * g
                if arm == 1:
                    uplift = 0.34 + 1.94 * d + 0.66 * a - 0.43 * age - 0.60 * r + 0.48 * d * a
                else:
                    uplift = 0.19 - 1.40 * d + 0.96 * r - 0.36 * age + 0.17 * g
                active = logistic(z + uplift * truth["demand"][i] + shift)
                gain = active - logistic(z)
                impacts.append(gain)
                margins.append(gain * (70 + min(200, world["spend"][i] * 0.009)))
                visits += int(truth["u"][i] < active)
                natural += int(truth["u"][i] < logistic(z))
            saved = row["methods"][name]
            close(fsum(margins) - spent, saved["score"])
            close(fsum(impacts), saved["expected_sustained_gain"])
            close(visits - natural, saved["incremental_realized"])
            close(sum(x < 0 for x in impacts), saved["harmful"])
            close(sum(x <= 0 for x in impacts) * 5, saved["wasted_cost_k"])
    return {"policy_scenarios": 6, "fee_per_contact": 5}


def inventory(pairs):
    from projects.P13 import model
    from studies.inventory.forecast import rolling

    seed = pairs["base"]["seed"]
    data = model.generate(make_world(180, seed)[0], {"n": 180, "profile": "standard"})
    t = np.array([1, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2)
    t[3] *= 1.45
    past = np.asarray(data["history"])
    expected = rolling(past)
    for j in range(3):
        modified = past.copy()
        modified[:, 18 + 7 * j :] = 43
        valid(
            np.array_equal(rolling(modified)[:, : 7 * (j + 1)], expected[:, : 7 * (j + 1)]),
            "rolling forecast saw later observations",
        )

    def avg(seq):
        return sum(max(0, v) for v in seq) / max(1, sum(v >= 0 for v in seq))

    smooth = np.array([0.75 * avg(h) + 0.25 * avg(h[-7:]) for h in data["history"]])
    for scenario, row in pairs.items():
        rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(3,)))
        daily = rng.lognormal(-(0.19**2) / 2, 0.19, (1, 14))
        sites = rng.lognormal(-(0.14**2) / 2, 0.14, (180, 1))
        stress = 100 if scenario == "base" else 60
        calls = rng.poisson(smooth[:, None] * (t / np.mean(t)) * daily * sites * stress / 100)
        for name, visits in row["decisions"].items():
            plan = {(r["id"], r["day"]): r["target"] for r in visits}
            valid(len(plan) == len(visits) <= 604, "invalid visit reservation")
            valid(
                all(
                    0 <= i < 180 and 0 <= d < 14 and 0 <= v <= data["capacities"][i]
                    for (i, d), v in plan.items()
                ),
                "invalid visit",
            )
            idle = lost = gap = empty = 0
            for i, cash in enumerate(data["initial"]):
                for day, orders in enumerate(calls[i]):
                    target = plan.get((i, day))
                    if target is not None:
                        empty += int(cash >= target)
                        cash = max(cash, target)
                    lost += max(orders - cash, 0)
                    cash = max(0, cash - orders)
                    idle += cash
                gap += max(0, data["terminal"][i] - cash)
            saved = row["methods"][name]
            close(lost, saved["shortage_bundles"])
            close(empty, saved["empty_trips"])
            close(idle, saved["idle_bundle_days"])
            close(-(25 * len(visits) + idle + 12 * (lost + gap)), saved["score"])
    return {"policy_scenarios": 6, "rolling_cutoffs": 3}


def queueing(pairs):
    from projects.P09 import model
    from studies.queueing.events import simulate
    from studies.queueing.policy import METHODS

    seed = pairs["base"]["seed"]
    count = 0
    for scenario, row in pairs.items():
        public, hidden = make_world(750, seed)
        d = model.generate(public, {"peak_shift": 0 if scenario == "base" else -2})
        original = {q["id"]: q for q in d["jobs"]}
        repeat = {i for i, x in enumerate(hidden["u"]) if x < 0.16}
        seen = sum(q["release"] < 30 for q in d["jobs"])
        for name, plan in row["decisions"].items():
            # Reconstruct starts, finishes, rework and total waits from triples only.
            roster = plan["starts"]
            free = roster.copy()
            valid(len(roster) == 68 and set(roster) <= {0, 60, 240}, "shift")
            if plan["review"]:
                valid(plan["review"]["seen"] == seen, "anticipating arrivals at minute 30")
                valid(plan["review"]["moved"] == roster.count(60), "staff adjustment")
            waits = {i: 0 for i in original}
            touched, complete, revise = set(), {}, {}
            spent = 0
            for t, j, i in plan["actions"]:
                job = original[i]
                second = int(i in touched)
                valid(not second or i in revise and i not in complete, "rework prerequisite")
                public_at = revise[i] if second else job["release"]
                duration = (job["minutes"] + 1) // 2 if second else job["minutes"]
                role = (job["skill"] + second) % 3
                valid(d["staff"][j] in (3, role), "wrong skill")
                valid(
                    max(free[j], public_at) <= t and t + duration <= roster[j] + 360,
                    "invalid staff time",
                )
                free[j] = t + duration
                spent += duration
                touched.add(i)
                waits[i] += t - public_at
                if second or i not in repeat:
                    complete[i] = free[j]
                else:
                    revise[i] = free[j] + 12
            pending = original.keys() - complete.keys()
            for i in pending:
                waits[i] += max(0, 600 - revise.get(i, original[i]["release"]))
            valid(
                plan["queue"] == sorted(pending) and plan["rework"] == sorted(revise), "lost case"
            )
            saved = row["methods"][name]
            close(sum(end <= original[i]["due"] for i, end in complete.items()), saved["score"])
            close(sum(w > 120 for w in waits.values()), saved["long_wait_count"])
            close(spent, saved["service_min"])
            close(len(pending), saved["backlog"])
            count += 1
        changed = deepcopy(d)
        changed["jobs"] = [a for a in reversed(d["jobs"]) if a["release"] < 317]
        altered = simulate(changed, repeat.__contains__, METHODS["candidate"])[0]
        pending = row["decisions"]["candidate"]
        valid(altered["review"] == pending["review"], "review used future data")

        def prefix(p):
            return [a for a in p["actions"] if a[0] < 317]

        valid(prefix(altered) == prefix(pending), "causal prefix changed")
    return {"policy_scenarios": count, "prefix_before_minute": 317}


def coordination(pairs):
    seed = pairs["base"]["seed"]
    public, truth = make_world(1000, seed)
    valid(
        pairs["base"]["market"]["offers"] == pairs["shift"]["market"]["offers"], "proposals changed"
    )
    total = 0
    for scenario, row in pairs.items():
        d = row["market"]
        valid(len(d["staff"]) == (40 if scenario == "base" else 4), "shift size")
        valid(d["capacities"] == [100, 150, 170] and d["budget"] == 1650, "market limits")
        for name, picks in row["decisions"].items():
            used, loads, clients = Counter(), Counter(), set()
            net, cash, total_fee, forecasts, reserved = [], [], [], [], []
            for offer, staff in picks:
                i, product, channel, region, contribution, expected, day, expiry = d["offers"][
                    offer
                ]
                valid(
                    i not in clients and public["consent"][i] and public["recent"][i] < 2,
                    "ineligible contact",
                )
                valid(0 <= day < expiry <= 30 and public["region"][i] == region, "region or expiry")
                valid(product != 2 or channel == 0, "unauthorized review")
                clients.add(i)
                loads[channel] += 1
                fee = [3, 0.7, 0.18][channel]
                committed = expected / (0.60 if product != 2 else 1.0)
                if channel == 0:
                    employee = d["staff"][staff]
                    valid(employee["region"] == region and product in employee["skills"], "skill")
                    used[staff] += 12 + 4 * product
                else:
                    valid(staff is None, "unexpected worker")
                net.append(truth["demand"][i] * (contribution + expected))
                paid = product == 2 or truth["u"][i] < 0.60
                cash.append(fee + committed * paid)
                total_fee.append(fee + expected)
                forecasts.append(contribution - fee)
                reserved.append(committed + fee)
            valid(
                max(used.values(), default=0) <= 60 and fsum(reserved) <= 1650 + 1e-7, "resources"
            )
            valid(all(loads[j] <= c for j, c in enumerate(d["capacities"])), "channel caps")
            values = row["methods"][name]
            for key, value in dict(
                score=fsum(net) - fsum(cash),
                spend=fsum(cash),
                reserve=fsum(reserved),
                expected_cost=fsum(total_fee),
                forecast=fsum(forecasts),
                contacts=len(clients),
                calls=loads[0],
                minutes=sum(used.values()),
                peak_load=max(used.values(), default=0) / 60,
            ).items():
                close(values[key], value)
            total += 1
    return {"policy_scenarios": total}
