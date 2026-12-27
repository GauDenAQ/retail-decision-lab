"""Replay from persisted coefficients and rows. No fitting, ranking or policy calls."""

from __future__ import annotations

import math

import numpy as np
from scipy.special import expit

from .cohort import EXPLANATION, METHODS, N, UNIT, generate, validate_input


def require(valid, message):
    if not valid:
        raise ValueError(message)


def compare(value, expected, field="record"):
    require(type(value) is type(expected), f"{field}: unexpected type")
    if isinstance(expected, dict):
        require(value.keys() == expected.keys(), f"{field}: fields")
        for k, ref in expected.items():
            compare(value[k], ref, f"{field}.{k}")
    elif isinstance(expected, list):
        require(len(value) == len(expected), f"{field}: size")
        for j, ref in enumerate(expected):
            compare(value[j], ref, f"{field}[{j}]")
    elif isinstance(expected, float):
        require(
            math.isfinite(value) and math.isclose(value, expected, rel_tol=1e-11, abs_tol=1e-8),
            f"{field}: value",
        )
    else:
        require(value == expected, f"{field}: value")


def matrix(raw, shape):
    """Reject JSON coercions, including booleans in coefficient arrays."""
    if not shape:
        require(type(raw) is float and math.isfinite(raw), "nonfinite or invalid weight")
        return raw
    require(type(raw) is list and len(raw) == shape[0], "invalid coefficient shape")
    return np.array([matrix(item, shape[1:]) for item in raw])


def verify_stationary(x, w, y, penalty):
    gradient = x.T @ (expit(x @ w) - y) + penalty * w
    require(np.max(np.abs(gradient)) < 2e-7, "ridge gradient mismatch")


def expand(x):
    # All symmetric quadratic terms in row-major order, omitting recent squared.
    i, j = np.triu_indices(5)
    mask = (i != 3) | (j != 3)
    return np.hstack([x[:, :6], x[:, i[mask] + 1] * x[:, j[mask] + 1]])


def verify_proof(proof, h, target):
    require(
        type(proof) is dict and set(proof) == {"legacy", "folds", "projection", "trial"},
        "incomplete training evidence",
    )
    legacy = matrix(proof["legacy"], (3, 3, 7))
    folds = matrix(proof["folds"], (5, 3, 7))
    projection = matrix(proof["projection"], (3, 20))
    t = h["event"]
    known = h["observed"]
    require(np.all(known >= t + 90), "premature outcome")
    training = (-420 <= t) & (t <= -300) & (known < -190)
    validation = (-190 <= t) & (t <= -96) & (known <= 0)
    compare(
        proof["trial"],
        [
            int(training.sum()),
            int(validation.sum()),
            int(known[training].max()),
            int(t[validation].min()),
            int(known[validation].max()),
        ],
        "proof.trial",
    )
    x, y, arm = h["x"], h["y"], h["arm"]
    old_columns, means = [], []
    for a in range(3):
        use = training & (arm == a)
        test = validation & (arm == a)
        require(use.any() and test.any(), "missing arm")
        errors = []
        for w, ridge in zip(legacy[a], (1, 8, 32)):
            verify_stationary(x[use], w, y[use], np.array([0.01] + [ridge] * 6))
            errors.append(np.square(expit(x[test] @ w) - y[test]).mean())
        old_columns.append(expit(target @ legacy[a, np.argmin(errors)]))
        means.append(float(y[use].mean()))
    past = training | validation
    x, y, arm = x[past], y[past], arm[past]
    dr = np.empty((len(y), 3))
    for k in range(5):
        test = np.zeros(len(y), dtype=bool)
        test[k::5] = True
        for a, w in enumerate(folds[k]):
            use = ~test & (arm == a)
            require(use.any(), "missing fold arm")
            verify_stationary(x[use], w, y[use], np.array([0.01] + [8] * 6))
            p = expit(x[test] @ w)
            dr[test, a] = np.where(arm[test] == a, 3 * y[test] - 2 * p, p)
    z = expand(x)
    for a, w in enumerate(projection):
        verify_stationary(z, w, dr[:, a], np.array([0.03] + [24] * 5 + [480] * 14))
    return np.column_stack(old_columns), expit(expand(target) @ projection.T), means


def verify_rows(rows, method, prob, means, active, gross):
    """Check relative order and the best excluded item, never reconstruct the list."""
    require(type(rows) is list and 5 * len(rows) <= N * 65 // 100, "budget or row type")
    risk = method == "baseline"
    if risk:
        best = np.full(N, 1 if means[1] >= means[2] else 2)
        priority = 1 - prob[:, 0]
        allowed = active.copy()
    else:
        best = np.where(prob[:, 1] >= prob[:, 2], 1, 2)
        priority = gross * (np.maximum(prob[:, 1], prob[:, 2]) - prob[:, 0]) - 5
        allowed = active & (priority > 0)
    require(len(rows) == min(650, int(allowed.sum())), "unexpected contact count")
    ids = []
    last = (-math.inf, -1)
    for row in rows:
        require(type(row) is dict and set(row) == {"id", "arm", "day"}, "row shape")
        require(all(type(v) is int for v in row.values()), "noninteger decision")
        i = row["id"]
        require(0 <= i < N and allowed[i], "invalid, duplicate or ineligible identity")
        require(row["arm"] == best[i] and row["day"] == (1 if best[i] == 1 else 7), "action or day")
        rank = (-priority[i], i)
        require(last < rank, "priority order")
        last = rank
        allowed[i] = False
        ids.append(i)
    require(all((-priority[i], i) > last for i in np.flatnonzero(allowed)), "better item omitted")
    selected = np.array(ids, dtype=int)
    return selected, best[selected]


def randomized(point, residual):
    value = math.fsum(point) + math.fsum(residual)
    error = math.sqrt(math.fsum(v * v for v in residual))
    return dict(
        estimate=value, se_proxy=error, approx95=[value - 1.96 * error, value + 1.96 * error]
    )


def reliability(prob, label):
    n = len(label)
    if not n:
        return dict(n=0, ece=None, brier=None)
    # Same five bins as P10, with the right endpoint falling into the next bin.
    index = np.minimum(4, np.floor(5 * prob)).astype(int)
    diff = prob - label
    total = np.abs(np.bincount(index, weights=diff, minlength=5)).sum()
    return dict(n=n, ece=float(total / n), brier=float(diff @ diff / n))


def replay_trial(p, hidden, scenario, x, old):
    """Direct transcription of P10's known simulation mechanism for score checks."""
    _, level, digital, drop, recent, segment, interaction = x.T
    base = -0.45 + 1.22 * level + 0.30 * digital - 0.64 * drop - 0.18 * recent + 0.12 * segment
    online = 0.34 + 0.97 * digital + 0.22 * level - 0.43 * recent - 0.15 * drop + 0.12 * interaction
    assisted = 0.19 - 0.70 * digital + 0.24 * drop - 0.36 * recent + 0.17 * segment
    change = -0.8 if scenario == "shift" else 0.0
    prob = expit(
        np.column_stack(
            [
                base,
                base + (online * hidden["demand"] + change),
                base + (assisted * hidden["demand"] + change),
            ]
        )
    )
    a = hidden["rng"].integers(0, 3, N)
    response = hidden["rng"].random(N) < prob[p["id"], a]
    residual = np.zeros_like(old)
    residual[p["id"], a] = 3.0 * (response - old[p["id"], a])
    return prob, a, response, residual


def compare_methods(methods, predictions, means, decisions, p, hidden, x, scenario):
    old, new = predictions
    prob, a, y, residual = replay_trial(p, hidden, scenario, x, old)
    active = (
        p["consent"]
        & (p["recent"] <= 1)
        & (p["activity"] <= 0.65)
        & (p["previous"] - p["activity"] >= 0.08)
    )
    gross = 70 + np.clip(0.009 * p["spend"], 0, 200)
    cpoint = np.zeros(N)
    cresid = np.zeros(N)
    for method in METHODS:
        prediction = new if method == "candidate" else old
        ids, arm = verify_rows(decisions[method], method, prediction, means, active, gross)
        value = prob[ids, arm] - prob[ids, 0]
        pred = prediction[ids, arm] - prediction[ids, 0]
        act = active.nonzero()[0]
        point = gross[ids] * (old[ids, arm] - old[ids, 0]) - 5
        change = gross[ids] * (residual[ids, arm] - residual[ids, 0])
        sign = {"baseline": 0, "candidate": 1, "reference": -1}[method]
        cpoint[ids] += sign * point
        cresid[ids] += sign * change
        n_with = int((prob[ids, arm] > hidden["u"][ids]).sum())
        n_without = int((prob[ids, 0] > hidden["u"][ids]).sum())
        observed = reliability(prediction[act, a[act]], y[act])
        by_arm = {}
        for action in range(3):
            mask = active & (a == action)
            by_arm[str(action)] = reliability(prediction[mask, action], y[mask])
        groups = {}
        for name, count in (("region", 4), ("segment", 3), ("digital", 2)):
            col = p[name] if name != "digital" else (p[name] >= 0.5).astype(int)
            groups[name] = [
                dict(
                    eligible=int(np.count_nonzero(col[act] == g)),
                    treated=int(np.count_nonzero(col[ids] == g)),
                    harmful=int(np.count_nonzero(col[ids[value < 0]] == g)),
                )
                for g in range(count)
            ]
        bins = []
        squared = 0.0
        for action in (1, 2):
            tau = prediction[:, action] - prediction[:, 0]
            true = prob[:, action] - prob[:, 0]
            pseudo = (old[:, action] - old[:, 0]) + (residual[:, action] - residual[:, 0])
            squared += np.square(true[active] - tau[active]).sum()
            left = [-math.inf, 0.0, 0.05, 0.15]
            for k, (lo, hi) in enumerate(zip(left, left[1:] + [math.inf])):
                sl = active & (lo <= tau) & (tau < hi)
                if sl.any():
                    bins.append(
                        dict(
                            arm=action,
                            bin=k,
                            n=int(sl.sum()),
                            forecast=float(np.average(tau[sl])),
                            aipw=float(np.average(pseudo[sl])),
                            truth=float(np.average(true[sl])),
                        )
                    )
        cost = 5 * len(ids)
        compare(
            methods[method],
            dict(
                status="FEASIBLE",
                violations=0,
                score=float(gross[ids] @ value - cost),
                forecast=float(gross[ids] @ pred - cost),
                eligible=len(act),
                treated=len(ids),
                cost_k=cost,
                expected_sustained_gain=math.fsum(value),
                durable_with=n_with,
                durable_without=n_without,
                incremental_realized=n_with - n_without,
                harmful=int(np.count_nonzero(value < 0)),
                unnecessary=int(np.count_nonzero(value <= 0)),
                wasted_cost_k=int(np.count_nonzero(value <= 0)) * 5,
                unprofitable=int(np.count_nonzero(gross[ids] * value <= 5)),
                brier=observed["brier"],
                ece=observed["ece"],
                calibration_by_arm=by_arm,
                uplift_rmse=math.sqrt(squared / (2 * len(act))) if len(act) else None,
                uplift_bins=bins,
                ope=randomized(point, change),
                groups=groups,
            ),
            f"methods.{method}",
        )
    return randomized(cpoint, cresid)


def audit(record: dict) -> list[str]:
    try:
        require(
            type(record) is dict
            and set(record)
            == {
                "seed",
                "scenario",
                "unit",
                "n",
                "explanation",
                "input_hash",
                "methods",
                "decisions",
                "proof",
                "paired_ope",
            },
            "missing or unexpected fields",
        )
        seed, scenario = record["seed"], record["scenario"]
        validate_input(seed, scenario)
        for key in ("methods", "decisions"):
            require(type(record[key]) is dict and set(record[key]) == set(METHODS), f"{key}: names")
        data, hidden = generate(seed)
        for k, expected in (
            ("unit", UNIT),
            ("n", N),
            ("explanation", EXPLANATION),
            ("input_hash", data.digest()),
        ):
            compare(record[k], expected, k)
        p = data.profiles
        a, d = p["activity"], p["digital"]
        x = np.column_stack(
            [
                np.ones(N),
                3 * (a - 0.4),
                2 * (d - 0.5),
                4 * (p["previous"] - a - 0.25),
                p["recent"],
                p["segment"] - 1,
                4 * (d - 0.5) * (a - 0.4),
            ]
        )
        old, new, means = verify_proof(record["proof"], data.history, x)
        paired = compare_methods(
            record["methods"], (old, new), means, record["decisions"], p, hidden, x, scenario
        )
        compare(record["paired_ope"], paired, "paired_ope")
        return []
    except (ValueError, TypeError, KeyError, OverflowError, IndexError, ArithmeticError) as exc:
        return [f"RDL-25: {exc}"]
