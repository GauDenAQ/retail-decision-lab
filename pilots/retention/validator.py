"""Audit the serialized trial independently, without a model fit or policy call."""

from __future__ import annotations

import math

import numpy as np
from scipy.special import expit, ndtri

from studies.retention.audit import compare, require, verify_proof

from .population import NOTICE, POLICIES, SCENARIOS, UNIT, generate


def columns(p):
    a, d = p["activity"], p["digital"]
    return np.column_stack(
        [
            np.ones(len(a)),
            3 * (a - 0.4),
            2 * (d - 0.5),
            4 * (p["previous"] - a - 0.25),
            p["recent"],
            p["segment"] - 1,
            4 * (d - 0.5) * (a - 0.4),
        ]
    )


def qualifications(p):
    return (
        p["consent"]
        & (p["recent"] <= 1)
        & (p["activity"] <= 0.65)
        & (p["previous"] - p["activity"] >= 0.08)
    )


def verify_targets(p, prob, rows, cap):
    require(type(rows) is list, "target list expected")
    allowed = qualifications(p)
    margin = 70 + np.minimum(0.009 * p["spend"], 200)
    choice = np.where(prob[:, 1] >= prob[:, 2], 1, 2)
    value = margin * (np.maximum(prob[:, 1], prob[:, 2]) - prob[:, 0]) - 5
    allowed &= value > 0
    require(len(rows) == min(cap, int(allowed.sum())), "incorrect target count")
    prior = (-math.inf, -1)
    for row in rows:
        require(type(row) is dict and type(row.get("id")) is int, "invalid target type")
        i = row["id"]
        require(0 <= i < len(allowed) and allowed[i], "invalid or duplicate target")
        compare(row, dict(id=i, arm=int(choice[i]), day=1 if choice[i] == 1 else 7), "target")
        require(prior < (-value[i], i), "order")
        prior = (-value[i], i)
        allowed[i] = False
    require(all(prior < (-value[i], i) for i in np.where(allowed)[0]), "better omitted target")
    return margin


def outcomes(p, x, truth, label, second):
    _, act, digital, drop, fatigue, group, cross = x.T
    base = -0.45 + 1.22 * act + 0.30 * digital - 0.64 * drop - 0.18 * fatigue + 0.12 * group
    first = 0.34 + 0.97 * digital + 0.22 * act - 0.43 * fatigue - 0.15 * drop + 0.12 * cross
    last = 0.19 - 0.70 * digital + 0.24 * drop - 0.36 * fatigue + 0.17 * group
    shock = {
        "stable": 0.0,
        "decline": -0.8,
        "reversal": -0.8 * int(second),
        "uneven": np.where(p["digital"] >= 0.5, 0.0, -1.2),
    }[label]
    return expit(
        np.column_stack(
            [base, base + (first * truth.demand + shock), base + (last * truth.demand + shock)]
        )
    )


def ledger_for(data, targets, prob, truth, margin):
    group = (data.pre.profiles["digital"] >= 0.5).astype(int)
    order = sorted(
        targets,
        key=lambda r: (group[r["id"]], r["arm"], margin[r["id"]] * prob[r["id"], 0], r["id"]),
    )
    last, block, count = None, -1, 0
    entries = []
    for row in order:
        i, a = row["id"], row["arm"]
        pair = int(group[i]), a
        if last != pair or count == 2:
            block += 1
            last = pair
            count = 0
        take = int(data.coins[block]) if count == 0 else 1 - int(data.coins[block])
        count += 1
        label = int(data.early_truth.u[i] < truth[i, a if take else 0])
        day = int(data.available[i])
        require(90 <= day <= 95, "invalid outcome day")
        entries.append(
            dict(
                id=i,
                block=block,
                group=pair[0],
                intended=a,
                treated=take,
                margin=float(margin[i]),
                q0=float(prob[i, 0]),
                qa=float(prob[i, a]),
                observed=day,
                response=label,
            )
        )
    return entries


def interval(rows, monetary, level):
    corrections, width = {}, {}
    total = []
    for r in rows:
        b = r["block"]
        h = r["margin"] if monetary else 1.0
        m, q = r["qa"], r["q0"]
        v = r["response"]
        err = 2 * h * ((v - m) if r["treated"] else (q - v))
        contributions = [2 * h * x for x in (-m, 1 - m, q - 1, q)]
        corrections[b] = corrections.get(b, 0.0) + err
        width[b] = width.get(b, 0.0) + max(contributions) - min(contributions)
        total.append(h * (m - q) + err - (5 if monetary else 0))
    if len(corrections) < 12 or len({r["treated"] for r in rows}) < 2:
        return None
    count = len(rows)
    value = math.fsum(total) / count
    se = math.hypot(*corrections.values()) / count
    robust = math.sqrt(-0.5 * math.log(level)) * math.hypot(*width.values()) / count
    return dict(
        n=count,
        blocks=len(corrections),
        mean=value,
        se_proxy=se,
        normal_lower=value - float(ndtri(1 - level)) * se,
        bounded_lower=value - robust,
    )


def verify_gate(gate, rows):
    require(type(gate) is dict and set(gate) == {"complete", "evidence", "open"}, "gate shape")
    compare(gate["complete"], True)
    expected = {}
    for g in ("all", "0", "1"):
        chosen = rows if g == "all" else [r for r in rows if r["group"] == int(g)]
        alpha = 0.05 if g == "all" else 0.0125
        expected[g] = dict(
            net=interval(chosen, True, alpha), activity=interval(chosen, False, alpha)
        )
    compare(gate["evidence"], expected, "evidence")
    flags = {"none": [False, False], "immediate": [True, True], "group": []}
    for g in ("0", "1"):
        flags["group"].append(
            all(stat is not None and stat["normal_lower"] > 0 for stat in expected[g].values())
        )
    for policy, kind in zip(
        ("point", "lower95", "bounded95"), ("mean", "normal_lower", "bounded_lower")
    ):
        whole = expected["all"]["net"]
        flag = whole is not None and whole[kind] > 0
        flags[policy] = [flag, flag]
    compare(gate["open"], flags, "opening rule")


def effects(p, targets, prob, hidden, margin):
    ids = np.array([r["id"] for r in targets], dtype=int)
    arm = np.array([r["arm"] for r in targets], dtype=int)
    group = p["digital"] >= 0.5
    effect = prob[ids, arm] - prob[ids, 0]
    uniform = hidden.u[ids]
    real = np.subtract(uniform < prob[ids, arm], uniform < prob[ids, 0], dtype=np.int64)
    return dict(
        ids=ids,
        group=group[ids],
        effect=effect,
        realized=real,
        net=margin[ids] * effect - 5,
        cash=margin[ids] * real - 5,
        eligible=[int(np.sum(qualifications(p) & (group == g))) for g in (0, 1)],
    )


def stage(book, use, admin):
    net, effect, realized = book["net"], book["effect"], book["realized"]
    groups = []
    for g in (0, 1):
        whole = book["group"] == g
        selected = whole & use
        groups.append(
            dict(
                eligible=book["eligible"][g],
                target=int(whole.sum()),
                target_net=float(net[whole].sum()),
                contacts=int(selected.sum()),
                harmful=int((effect[selected] < 0).sum()),
                realized_backfire=int((realized[selected] < 0).sum()),
                net_before_overhead=float(net[selected].sum()),
            )
        )
    contacts = int(use.sum())
    return dict(
        contacts=contacts,
        overhead=admin,
        total_cost=5 * contacts + admin,
        score=float(net[use].sum() - admin),
        realized=float(book["cash"][use].sum() - admin),
        expected_activity=float(effect[use].sum()),
        realized_activity=int(realized[use].sum()),
        harmful=int((effect[use] < 0).sum()),
        realized_backfire=int((realized[use] < 0).sum()),
        unprofitable=int((net[use] <= 0).sum()),
        groups=groups,
    )


def verify_results(part, first, second, trial):
    require(type(part["methods"]) is dict and set(part["methods"]) == set(POLICIES), "methods")
    ids = first["ids"]
    actual = np.isin(ids, [r["id"] for r in trial if r["treated"]])
    for key, flags in part["gate"]["open"].items():
        random = key not in ("none", "immediate")
        use = actual if random else np.full(len(ids), key == "immediate")
        pilot = stage(first, use, 120.0 + 0.5 * len(ids) if random else 0.0)
        next_mask = np.where(second["group"], flags[1], flags[0])
        later = stage(second, next_mask, 0.0)
        require(pilot["total_cost"] <= 1300 and later["total_cost"] <= 6500, "spending")
        expected = {
            k: pilot[k] + later[k] for k in ("score", "realized", "harmful", "realized_backfire")
        }
        compare(part["methods"][key], dict(**expected, pilot=pilot, later=later), f"methods.{key}")


def verify(record: dict) -> list[str]:
    try:
        require(
            type(record) is dict
            and set(record)
            == {
                "seed",
                "notice",
                "unit",
                "proof",
                "input_hash",
                "initial",
                "later",
                "scenarios",
            },
            "malformed study",
        )
        data = generate(record["seed"])
        for k, v in (("notice", NOTICE), ("unit", UNIT), ("input_hash", data.digest())):
            compare(record[k], v, k)
        scenarios = record["scenarios"]
        require(type(scenarios) is dict and set(scenarios) == set(SCENARIOS), "scenario names")
        p, q = data.pre.profiles, data.later
        x1, x2 = columns(p), columns(q)
        _, pred, _ = verify_proof(record["proof"], data.pre.history, np.vstack((x1, x2)))
        first, later = record["initial"], record["later"]
        margin1 = verify_targets(p, pred[:2000], first, 260)
        margin2 = verify_targets(q, pred[2000:], later, 1300)
        for label, part in scenarios.items():
            require(
                type(part) is dict and set(part) == {"ledger", "gate", "methods", "diagnostics"},
                "incomplete scenario",
            )
            early = outcomes(p, x1, data.early_truth, label, False)
            after = outcomes(q, x2, data.late_truth, label, True)
            trial = ledger_for(data, first, pred, early, margin1)
            compare(part["ledger"], trial, "ledger")
            verify_gate(part["gate"], trial)
            first_book = effects(p, first, early, data.early_truth, margin1)
            later_book = effects(q, later, after, data.late_truth, margin2)
            verify_results(part, first_book, later_book, trial)
            untreated = qualifications(p)
            untreated[first_book["ids"]] = False
            treated = [r["response"] for r in trial if r["treated"]]
            baseline = data.early_truth.u[untreated] < early[untreated, 0]
            raw = (
                float(sum(treated) / len(treated) - sum(baseline) / len(baseline))
                if (treated and baseline.size)
                else None
            )
            compare(
                part["diagnostics"],
                dict(
                    true_net_per_target=float(first_book["net"].mean()) if first else None,
                    true_activity=float(first_book["effect"].mean()) if first else None,
                    naive_vs_rejected=raw,
                    rejected=len(baseline),
                ),
                "diagnostics",
            )
        require(
            scenarios["stable"]["gate"] == scenarios["reversal"]["gate"],
            "unexpected post-pilot information",
        )
        return []
    except (ArithmeticError, ValueError, KeyError, TypeError, IndexError, AttributeError) as err:
        return [f"RDL-29: {err}"]
