"""Fixed-look rules consume only a randomized trial ledger, never future outcomes."""

from __future__ import annotations

from statistics import NormalDist

import numpy as np

from studies.retention.cohort import gains

from .population import CONTACT

ALPHA = 0.05
MIN_BLOCKS = 12
CUTOFF = 95


def design(profiles, plans, q, coins):
    """Sort by predicted no-contact value within strata, then randomize within pairs."""
    m = gains(profiles)
    strata = {}
    for row in plans:
        i = row["id"]
        group = int(profiles["digital"][i] >= 0.5)
        strata.setdefault((group, row["arm"]), []).append(i)
    ledger = []
    block = 0
    for group, arm in sorted(strata):
        ids = sorted(strata[group, arm], key=lambda i: (m[i] * q[i, 0], i))
        for start in range(0, len(ids), 2):
            for j, i in enumerate(ids[start : start + 2]):
                ledger.append(
                    dict(
                        id=i,
                        block=block,
                        group=group,
                        intended=arm,
                        treated=int(coins[block]) ^ j,
                        margin=float(m[i]),
                        q0=float(q[i, 0]),
                        qa=float(q[i, arm]),
                    )
                )
            block += 1
    return ledger


def validate(rows):
    """Validate the observed trial shape. A late row pauses the complete experiment."""
    seen = set()
    blocks = {}
    delayed = False
    for row in rows:
        if set(row) != {
            "id",
            "block",
            "group",
            "intended",
            "treated",
            "margin",
            "q0",
            "qa",
            "observed",
            "response",
        }:
            raise ValueError("Unexpected information in pilot input")
        for k in ("id", "block", "group", "intended", "treated", "observed"):
            if type(row[k]) is not int:
                raise ValueError("Invalid pilot input type")
        if row["id"] in seen or row["id"] < 0 or row["block"] < 0:
            raise ValueError("Duplicate or invalid pilot participant")
        seen.add(row["id"])
        if (
            row["group"] not in (0, 1)
            or row["intended"] not in (1, 2)
            or row["treated"] not in (0, 1)
            or not 70 <= row["margin"] <= 270
            or not 0 <= row["q0"] <= 1
            or not 0 <= row["qa"] <= 1
        ):
            raise ValueError("Unexpected assignment or prediction")
        if row["observed"] < 90:
            raise ValueError("Outcome has not matured")
        if row["observed"] > CUTOFF or row["response"] is None:
            delayed = True
        elif type(row["response"]) is not int or row["response"] not in (0, 1):
            raise ValueError("Nonbinary pilot outcome")
        blocks.setdefault(row["block"], []).append(row)
    for members in blocks.values():
        if (
            len(members) > 2
            or len({r["treated"] for r in members}) != len(members)
            or len({(r["group"], r["intended"]) for r in members}) != 1
        ):
            raise ValueError("Broken randomization block")
    return not delayed


def estimate(rows, monetary, alpha):
    """Cluster residuals preserve dependence of assignments within a random pair."""
    if not rows:
        return None
    n = len(rows)
    m = np.array([r["margin"] if monetary else 1.0 for r in rows])
    q0, qa, treatment, outcome, block = (
        np.array([r[k] for r in rows]) for k in ("q0", "qa", "treated", "response", "block")
    )
    blocks, index = np.unique(block, return_inverse=True)
    if len(blocks) < MIN_BLOCKS or min(treatment) == max(treatment):
        return None
    fixed = m * (qa - q0) - (CONTACT if monetary else 0)
    correction = np.where(treatment, 2 * m * (outcome - qa), -2 * m * (outcome - q0))
    residual = np.bincount(index, weights=correction)
    value = float((fixed.sum() + residual.sum()) / n)
    se = float(np.linalg.norm(residual) / n)
    # For one row: possible corrections range from -2*m*max(qa,1-q0)
    # to 2*m*max(1-qa,q0). Sum of such widths bounds each block's width.
    width = 2 * m * (np.maximum(qa, 1 - q0) + np.maximum(1 - qa, q0))
    block_width = np.bincount(index, weights=width)
    radius = float(np.sqrt(np.log(1 / alpha) * (block_width @ block_width) / 2) / n)
    return dict(
        n=n,
        blocks=len(blocks),
        mean=value,
        se_proxy=se,
        normal_lower=value - NormalDist().inv_cdf(1 - alpha) * se,
        bounded_lower=value - radius,
    )


def stop_rules(rows):
    """Decide opening status for each stratum at one fixed look."""
    flags = {"none": [False, False], "immediate": [True, True]}
    ready = validate(rows)
    sets = {"all": rows, **{str(g): [r for r in rows if r["group"] == g] for g in (0, 1)}}
    reports = {}
    for label, data in sets.items():
        alpha = ALPHA if label == "all" else ALPHA / 4
        reports[label] = {
            key: (estimate(data, monetary, alpha) if ready else None)
            for key, monetary in (("net", True), ("activity", False))
        }
    net = reports["all"]["net"]
    for name, stat in (
        ("point", "mean"),
        ("lower95", "normal_lower"),
        ("bounded95", "bounded_lower"),
    ):
        flags[name] = [bool(net is not None and net[stat] > 0)] * 2
    flags["group"] = [
        all(
            result is not None and result["normal_lower"] > 0 for result in reports[str(g)].values()
        )
        for g in (0, 1)
    ]
    return dict(complete=ready, evidence=reports, open=flags)
