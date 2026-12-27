"""Scoring simulation. Hidden effects may be used only to realize labels and value actions."""

from __future__ import annotations

import numpy as np

from projects.P10.learning import potential
from studies.retention.cohort import eligible, features, gains

from .population import CONTACT, LATER_CAP, PILOT_CAP, POLICIES, admin_cost


def future(p, hidden, scenario, later):
    if scenario == "uneven":
        change = -1.2 * (p["digital"] < 0.5)
    else:
        change = -0.8 if scenario == "decline" or (later and scenario == "reversal") else 0.0
    return potential(features(p), 1.0, demand=hidden.demand, shock=change)


def observed_trial(assignments, truth, uniforms, available):
    observed = []
    for row in assignments:
        i = row["id"]
        arm = row["intended"] if row["treated"] else 0
        day = int(available[i])
        y = int(uniforms[i] < truth[i, arm]) if day <= 95 else None
        observed.append({**row, "observed": day, "response": y})
    return observed


def measure(p, truth, u, ids, arms, overhead=0.0):
    m = gains(p)[ids]
    lift = truth[ids, arms] - truth[ids, 0]
    real = (u[ids] < truth[ids, arms]).astype(int) - (u[ids] < truth[ids, 0]).astype(int)
    cost = float(CONTACT * len(ids) + overhead)
    return dict(
        contacts=len(ids),
        overhead=float(overhead),
        total_cost=cost,
        score=float(m @ lift - cost),
        realized=float(m @ real - cost),
        expected_activity=float(lift.sum()),
        realized_activity=int(real.sum()),
        harmful=int((lift < 0).sum()),
        realized_backfire=int((real < 0).sum()),
        unprofitable=int((m * lift <= CONTACT).sum()),
    )


def score_stage(p, truth, u, target, selected, overhead=0.0):
    ids = np.array([r["id"] for r in selected], dtype=int)
    arms = np.array([r["arm"] for r in selected], dtype=int)
    goal = np.array([r["id"] for r in target], dtype=int)
    goal_arm = np.array([r["arm"] for r in target], dtype=int)
    groups = (p["digital"] >= 0.5).astype(int)
    result = measure(p, truth, u, ids, arms, overhead)
    result["groups"] = []
    for g in (0, 1):
        use = groups[ids] == g
        available = groups[goal] == g
        subgroup = measure(p, truth, u, ids[use], arms[use])
        result["groups"].append(
            dict(
                eligible=int(((groups == g) & eligible(p)).sum()),
                target=int(available.sum()),
                target_net=measure(p, truth, u, goal[available], goal_arm[available])["score"],
                contacts=subgroup["contacts"],
                harmful=subgroup["harmful"],
                realized_backfire=subgroup["realized_backfire"],
                net_before_overhead=subgroup["score"],
            )
        )
    return result


def diagnostics(p, selected, truth, u, trial):
    i = np.array([r["id"] for r in selected], dtype=int)
    a = np.array([r["arm"] for r in selected], dtype=int)
    reject = eligible(p).copy()
    reject[i] = False
    treated = [r["response"] for r in trial if r["treated"] and r["response"] is not None]
    naive = (
        float(np.mean(treated) - np.mean(u[reject] < truth[reject, 0]))
        if (treated and reject.any())
        else None
    )
    return dict(
        true_net_per_target=float(measure(p, truth, u, i, a)["score"] / len(i)) if len(i) else None,
        true_activity=float(np.mean(truth[i, a] - truth[i, 0])) if len(i) else None,
        naive_vs_rejected=naive,
        rejected=int(reject.sum()),
    )


def score(draw, initial, later, name, trial, gate):
    p, q = draw.pre.profiles, draw.later
    early = future(p, draw.early_truth, name, False)
    after = future(q, draw.late_truth, name, True)
    chosen = [dict(id=r["id"], arm=r["intended"]) for r in trial if r["treated"]]
    methods = {}
    for key in POLICIES:
        testing = key not in ("immediate", "none")
        start = chosen if testing else initial if key == "immediate" else []
        mask = gate["open"][key]
        end = [r for r in later if mask[int(q["digital"][r["id"]] >= 0.5)]]
        pilot = score_stage(
            p,
            early,
            draw.early_truth.u,
            initial,
            start,
            admin_cost(len(initial)) if testing else 0.0,
        )
        rollout = score_stage(q, after, draw.late_truth.u, later, end)
        if pilot["total_cost"] > PILOT_CAP or rollout["total_cost"] > LATER_CAP:
            raise ValueError("Excess stage spending")
        methods[key] = dict(
            score=pilot["score"] + rollout["score"],
            realized=pilot["realized"] + rollout["realized"],
            harmful=pilot["harmful"] + rollout["harmful"],
            realized_backfire=pilot["realized_backfire"] + rollout["realized_backfire"],
            pilot=pilot,
            later=rollout,
        )
    return dict(
        methods=methods, diagnostics=diagnostics(p, initial, early, draw.early_truth.u, trial)
    )
