"""Synthetic population. All monetary amounts in thousand VND."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

HANOI = timezone(timedelta(hours=7))
AS_OF = datetime(2026, 9, 30, 23, 59, tzinfo=HANOI)
KEYS = (
    "id",
    "region",
    "segment",
    "consent",
    "recent",
    "income",
    "balance",
    "spend",
    "deposit",
    "limit",
    "activity",
    "risk",
    "digital",
)
AMOUNTS = ("income", "balance", "spend", "deposit", "limit")


def validate_world(w: dict) -> None:
    missing = set(KEYS) - w.keys()
    if missing:
        raise ValueError(f"Missing {sorted(missing)}")
    n = len(w["id"])
    if any(np.shape(w[k]) != (n,) or not np.isfinite(w[k]).all() for k in KEYS):
        raise ValueError("Invalid shape or non-finite data")
    if not np.array_equal(np.sort(w["id"]), np.arange(n)) or w["id"].dtype.kind not in "iu":
        raise ValueError("Expected distinct synthetic ids")
    for k, m in dict(region=3, segment=2, recent=3).items():
        if w[k].dtype.kind not in "iu" or ((w[k] < 0) | (w[k] > m)).any():
            raise ValueError(k)
    if w["consent"].dtype.kind != "b" or any(np.min(w[k], initial=0) < 0 for k in AMOUNTS):
        raise ValueError("Consent/amount")
    for k in ("activity", "risk", "digital"):
        if ((w[k] < 0) | (w[k] > 1)).any():
            raise ValueError(k)


def make_world(n: int, seed: int) -> tuple[dict, dict]:
    """Separate streams for profiles, offers, hidden effects and future events."""
    if not isinstance(n, int) or not 0 <= n <= 10_000_000:
        raise ValueError("Invalid n")
    r, sim, h, score = (np.random.default_rng(x) for x in np.random.SeedSequence(seed).spawn(4))
    region = r.integers(0, 4, n)
    income = np.round(np.clip(r.lognormal(np.log(16000), 0.59, n), 2500, 220000), 2)
    digital = r.beta(2.1, 1.5, n)
    activity = np.clip(0.55 * r.beta(2, 2, n) + 0.45 * digital + r.normal(0, 0.09, n), 0, 1)
    spend = np.round(income * np.clip(0.12 + 0.55 * activity + r.normal(0, 0.12, n), 0.01, 0.95), 2)
    balance = np.round(income * r.lognormal(-0.04 + 0.4 * activity, 0.84, n), 2)
    segment = np.digitize(income + balance, [25000, 65000])
    risk = np.clip(
        0.046 - 0.026 * activity - 0.009 * np.log(income / 16000) + r.normal(0, 0.017, n),
        0.002,
        0.15,
    )
    deposit = np.where(
        r.random(n) < (0.18 + 0.12 * segment), np.round(balance * r.uniform(0.8, 6, n), 2), 0.0
    )
    limit = np.where(
        r.random(n) < (0.32 + 0.36 * activity), np.round(income * r.uniform(0.45, 2.4, n), -2), 0.0
    )
    world = dict(
        id=np.arange(n),
        region=region,
        segment=segment,
        consent=r.random(n) < 0.74 + 0.13 * digital,
        recent=np.minimum(r.poisson(0.72, n), 3),
        income=income,
        spend=spend,
        balance=balance,
        deposit=deposit,
        limit=limit,
        activity=activity,
        risk=risk,
        digital=digital,
        rng=sim,
    )
    validate_world(world)
    drift = h.normal(0, 0.095)
    truth = {
        k: np.clip(np.exp(h.normal(-0.5 * s * s + d, s, n)), 0.3, 2)
        for k, s, d in (
            ("demand", 0.27, drift),
            ("sensitivity", 0.31, -drift),
            ("default", 0.35, drift / 2),
        )
    }
    truth.update(u=h.random(n), rng=score)
    return world, truth


def canonical(w: dict) -> dict:
    validate_world(w)
    order = np.argsort(w["id"])
    return {**{k: w[k][order] for k in KEYS}, "rng": w["rng"]}


def known(rows: list[dict], as_of: datetime = AS_OF) -> list[dict]:
    if as_of.utcoffset() is None:
        raise ValueError("Timezone required")
    result = []
    for row in rows:
        event, observed = (datetime.fromisoformat(row[k]) for k in ("event_at", "observed_at"))
        if event.utcoffset() is None or observed.utcoffset() is None or observed < event:
            raise ValueError("Invalid observation times")
        if observed <= as_of:
            result.append(row)
    return result


def history(w: dict, seed: int, months: int = 12) -> list[dict]:
    """Randomized offers with 30-day labels and changing spending patterns."""
    r = np.random.default_rng(np.random.SeedSequence([seed, 2503]))
    n = len(w["id"])
    rows = []
    for t in range(months):
        event = AS_OF - timedelta(days=30 * (months - 1 - t) + 2)
        spending = (
            w["spend"]
            * (1 + 0.12 * np.cos(2 * np.pi * event.month / 12))
            * r.lognormal(-0.02, 0.2, n)
        )
        chosen = r.uniform(size=n) < 0.5
        missing = r.uniform(size=n) < 0.045
        p0 = np.clip(
            0.012 + 0.12 * w["activity"] ** 2 + 0.018 * (w["segment"] == 2) + 0.004 * t, 0, 0.8
        )
        effect = 0.115 * (w["digital"] - 0.36) - 0.065 * (w["recent"] >= 2) - 0.002 * t
        y = r.random(n) < p0 + chosen * effect
        delay = r.integers(0, 7, n)
        for i in np.flatnonzero(w["consent"]):
            rows.append(
                dict(
                    id=int(w["id"][i]),
                    event_at=event.isoformat(),
                    observed_at=(event + timedelta(days=30 + int(delay[i]))).isoformat(),
                    spend=None if missing[i] else round(spending[i], 2),
                    arm=int(chosen[i]),
                    response=int(y[i]),
                )
            )
    return rows


def export_tables(folder: Path, n: int, seed: int) -> None:
    """Export relational view. The last month is isolated as a future outcome."""
    w, _ = make_world(n, seed)
    folder.mkdir(parents=True, exist_ok=False)

    def table(name, columns, rows):
        with (folder / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(columns.split())
            wr.writerows(rows)

    table(
        "customers",
        "id household region segment income activity digital consent recent as_of",
        (
            (
                i,
                i // 2,
                *[
                    w[k][i]
                    for k in (
                        "region",
                        "segment",
                        "income",
                        "activity",
                        "digital",
                        "consent",
                        "recent",
                    )
                ],
                AS_OF.isoformat(),
            )
            for i in range(n)
        ),
    )
    table("households", "household members", ((i, min(2, n - 2 * i)) for i in range((n + 1) // 2)))
    table("accounts", "id balance spend", zip(w["id"], w["balance"], w["spend"]))
    table(
        "deposits",
        "id amount due",
        (
            (i, w["deposit"][i], (AS_OF + timedelta(days=i % 30 + 1)).date().isoformat())
            for i in range(n)
            if w["deposit"][i]
        ),
    )
    table(
        "credit",
        "id limit risk",
        ((i, w["limit"][i], w["risk"][i]) for i in range(n) if w["limit"][i]),
    )
    rows = history(w, seed)
    for label, part in [
        ("history", known(rows)),
        ("future", [r for r in rows if datetime.fromisoformat(r["observed_at"]) > AS_OF]),
    ]:
        table(label, "id event_at observed_at spend arm response", (r.values() for r in part))
    table(
        "transactions",
        "id event_at observed_at monthly_spend",
        ((r["id"], r["event_at"], r["event_at"], r["spend"]) for r in rows),
    )
    table(
        "interactions", "id event_at assigned", ((r["id"], r["event_at"], r["arm"]) for r in rows)
    )
    table(
        "campaigns",
        "event_at propensity horizon_days",
        ((e, 0.5, 30) for e in sorted(set(r["event_at"] for r in rows))),
    )
    from projects.P07 import model as assignment

    roster = assignment.generate(w, {})["staff"]
    table(
        "staff",
        "staff_id region skills minutes",
        (
            (j, a["region"], "|".join(map(str, a["skills"])), a["minutes"])
            for j, a in enumerate(roster)
        ),
    )
    from projects.P01 import model

    catalog = model.generate(w, {})
    table(
        "channels",
        "channel capacity unit_cost",
        zip(range(3), catalog["capacities"], catalog["fees"]),
    )
    rules = (
        "digital > 0.30",
        "activity < 0.68",
        "spend >= 4000",
        "balance >= 8000",
        "activity > 0.40",
        "income > 13000",
    )
    table(
        "products",
        "product condition margin gift",
        zip(range(6), rules, catalog["margin"], catalog["gift"]),
    )
    table("generation", "as_of n seed version", [(AS_OF.isoformat(), n, seed, 1)])
