"""Freeze all budget paths, then open the evaluation data for that cohort."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from . import BASE, JS_BUDGETS, LIMIT, METHODS, NOTICE, SCENES, SEEDS, TOL, UNIT, need
from .frontier import decide, envelope, exact_spending

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FEES = np.array([4000, 12000], dtype=np.int64)


def node(request):
    result = subprocess.run(
        ["node", "--single-threaded", "--v8-pool-size=1", str(HERE / "bridge.cjs")],
        input=json.dumps(request, allow_nan=False).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        cwd=ROOT,
    )
    need(result.returncode == 0, "Node failed during " + request["pass"])
    return json.loads(result.stdout)


def pricing(case, truth):
    """Return row-level gains and their single-draw analogue. No objective rounding."""
    need(
        case["seed"] in SEEDS
        and set(truth) == {"seed", "notice", "version", "rows"}
        and case["seed"] == truth["seed"]
        and truth["notice"] == NOTICE
        and truth["version"] == 1,
        "unmatched outcome",
    )
    rows = truth["rows"]
    need(
        len(rows) == len(case["rows"])
        and all(
            set(r) == {"id", "u", *SCENES}
            and type(r["id"]) is int
            and r["id"] == x["id"]
            for r, x in zip(rows, case["rows"], strict=True)
        ),
        "outcome identities",
    )
    coin = np.array([r["u"] for r in rows])[:, None]
    need(((0 <= coin) & (coin < 1)).all(), "common draw")
    margin = np.array([x["margin"] for x in case["rows"]])[:, None]
    prices, truth_p = {}, {}
    for scene in SCENES:
        p = np.array([r[scene] for r in rows])
        need(
            p.shape == (len(rows), 3) and ((0 <= p) & (p <= 1)).all(),
            "outcome probabilities",
        )
        truth_p[scene] = p
        binary = (coin < p).astype(np.int8)
        prices[scene] = margin * (p[:, 1:] - p[:, :1]) - FEES
        prices[scene + "_draw"] = margin * (binary[:, 1:] - binary[:, :1]) - FEES
    future = truth_p["future"]
    need((truth_p["null"] == future[:, :1]).all(), "invalid null")
    need((truth_p["shock"][:, 0] == future[:, 0]).all(), "untreated drift")
    base = future[:, 1:]
    shock = base / (base + (1 - base) * np.exp(0.8))
    need(
        (np.abs(shock - truth_p["shock"][:, 1:]) <= 1e-14).all(),
        "invalid treatment shock",
    )
    return prices


def upper_bounds(prices):
    bounds = {}
    for scene in SCENES:
        upper = envelope(prices[scene])
        alt = exact_spending(prices[scene])
        need(
            (np.abs(upper - alt) <= TOL).all() and (np.diff(upper) >= -TOL).all(),
            "hidden upper bound",
        )
        bounds[scene] = upper
    need((bounds["null"] == 0).all(), "nonzero null bound")
    return bounds


def evaluate(plans, values, optima, prices, bounds):
    """Evaluate whole matrices. Integer-valued sums are exact in this range."""
    need(set(plans) == set(METHODS), "missing policy")
    coeffs = {"by_T": values["T"], "by_R": values["R"], **prices}
    features = np.stack(tuple(coeffs.values()), axis=2)
    metrics = {}
    for method in METHODS:
        plan = plans[method]
        need(
            plan.dtype == np.uint8
            and plan.shape == (LIMIT + 1, len(features))
            and (plan <= 2).all(),
            "invalid decision",
        )
        totals = np.zeros((LIMIT + 1, len(coeffs)))
        row = {}
        for a, name in enumerate(("cheap", "assisted"), start=1):
            selected = plan == a
            row[name] = selected.sum(axis=1, dtype=np.int64)
            totals += selected.astype(np.float64) @ features[:, a - 1, :].copy()
        row["contacts"] = row["cheap"] + row["assisted"]
        row["spent"] = UNIT * (row["cheap"] + 3 * row["assisted"])
        need((row["spent"] <= UNIT * np.arange(LIMIT + 1)).all(), "over budget")
        for name, column in zip(coeffs, totals.T, strict=True):
            row[name] = column.astype(np.int64) if name.startswith("by_") else column
        for model in ("T", "R"):
            point = row["by_" + model]
            need((point <= optima[model]).all(), "feasible plan above maximum")
            if model == method:
                need(np.array_equal(point, optima[model]), "integer optimum recovery")
        row["forecast"] = row["by_R" if method == "R" else "by_T"]
        for scene in SCENES:
            need((row[scene] <= bounds[scene] + TOL).all(), "above truth bound")
        need(
            np.array_equal(row["null"], -row["spent"])
            and np.array_equal(row["null_draw"], -row["spent"]),
            "null cost mismatch",
        )
        need(method != "none" or not row["contacts"].any(), "nonempty control")
        metrics[method] = row
    return metrics


def action_string(a):
    return (48 + a).tobytes().decode("ascii")


def check_proposals(case, plans, javascript, budget_list=JS_BUDGETS):
    need(len(javascript) == len(budget_list), "Node budget count")
    for by_method, budget in zip(javascript, budget_list, strict=True):
        need(set(by_method) == set(METHODS), "Node policies")
        for method in METHODS:
            actions = plans[method][budget // UNIT]
            key = "r" if method == "R" else "t"
            projection = sum(
                x[key][int(a) - 1]
                for x, a in zip(case["rows"], actions, strict=True)
                if a
            )
            counts = np.bincount(actions, minlength=3).tolist()
            expected = dict(
                method=method,
                budget=budget,
                seed=case["seed"],
                spend=UNIT * (counts[1] + 3 * counts[2]),
                counts=counts,
                projection=projection,
                actions=action_string(actions),
            )
            need(
                by_method[method] == expected,
                f"Node mismatch {case['seed']} {method} {budget}",
            )


def check_base(case, plans, metrics, bounds, reference, js):
    need(
        case["seed"] == reference["seed"]
        and reference["notice"] == NOTICE
        and reference["inputs"]["n"] == len(case["rows"])
        and reference["inputs"]["budget_k"] * 1000 == BASE * UNIT,
        "development record",
    )
    for method in METHODS:
        row = metrics[method]
        need(
            reference["actions"][method] == action_string(plans[method][BASE]),
            "development action",
        )
        if method in ("T", "R"):
            need(
                reference["opt_vnd"][method] == row["forecast"][BASE],
                "development optimum",
            )
        for scene in SCENES:
            env = reference["environments"][scene]
            expected = env["methods"][method]
            need(
                abs(env["truth_bound_k"] * 1000 - bounds[scene][BASE]) <= TOL,
                "development bound",
            )
            need(
                row["spent"][BASE] == expected["cost_k"] * 1000
                and row["cheap"][BASE] == expected["online"]
                and row["assisted"][BASE] == expected["assisted"],
                "development fees",
            )
            for metric, name in ((scene, "score"), (scene + "_draw", "realized")):
                observed = row[metric][BASE]
                need(
                    abs(expected[name + "_k"] * 1000 - observed) <= TOL,
                    "development score",
                )
                need(abs(js[method][scene][name] - observed) <= TOL, "Node score")


def signatures(plans):
    return {
        name: sha256(matrix.tobytes()).hexdigest() for name, matrix in plans.items()
    }


def inspect(seed, stream):
    """Process one complete path without using outcomes in the plan or Node pass."""
    from impact import examples

    need(
        Path(examples.__file__).resolve() == ROOT / "impact/examples.py",
        "wrong checkout",
    )
    need(type(seed) is int and seed in SEEDS, "development only")
    case = examples.prepare(seed)
    need(case["seed"] == seed, "cohort identity")
    values, optima, plans = decide(case)
    javascript = node({"pass": "plan", "case": case, "budgets": JS_BUDGETS})
    check_proposals(case, plans, javascript)
    frozen = signatures(plans)

    truth = examples.outcomes(seed)
    prices = pricing(case, truth)
    bounds = upper_bounds(prices)
    metrics = evaluate(plans, values, optima, prices, bounds)
    js = node(
        {
            "pass": "score",
            "case": case,
            "truth": truth,
            "plans": javascript[JS_BUDGETS.index(BASE * UNIT)],
        }
    )
    reference = json.loads(next(stream, "null"))
    need(reference is not None, "missing development record")
    check_base(case, plans, metrics, bounds, reference, js)
    need(frozen == signatures(plans), "plans changed after scoring")
    return case, plans, metrics, bounds, frozen
