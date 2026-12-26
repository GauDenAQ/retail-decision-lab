"""Deposits. Simple annual interest on the actual number of elapsed days."""

from __future__ import annotations

import calendar
import math
from collections import defaultdict
from datetime import date, timedelta

import numpy as np

from retail_lab.world import AS_OF, canonical


def term_days(start: date, months: int) -> int:
    """Same day of month, clipping at the target month's last calendar day."""
    if not isinstance(months, int) or months <= 0 or months > 120:
        raise ValueError("Invalid term")
    year, month0 = divmod(start.month - 1 + months, 12)
    year += start.year
    due = date(year, month0 + 1, min(start.day, calendar.monthrange(year, month0 + 1)[1]))
    return (due - start).days


def cashflows(
    principal: float,
    balance: float,
    p0: float,
    p1: float,
    shift: float,
    days: int,
    year_days: int,
    spread_bp: float,
    bonus_bp: float,
) -> dict:
    """All money is in thousand VND. Interest rates are annual basis points."""
    values = (principal, balance, p0, p1, shift, days, spread_bp, bonus_bp)
    if (
        not all(math.isfinite(x) for x in values)
        or principal < 0
        or balance < 0
        or not 0 <= p0 <= 1
        or not 0 <= p1 <= 1
        or not 0 <= shift <= 1
        or days <= 0
        or int(days) != days
        or year_days not in (360, 365)
        or bonus_bp < 0
    ):
        raise ValueError("Invalid deposit or interest assumption")
    product_change = principal * (p1 - p0)
    transfer = min(balance, max(product_change, 0.0) * shift)
    bank_change = product_change - transfer
    factor = days / (10_000 * year_days)
    reserve = principal * bonus_bp * factor
    cost = p1 * reserve
    return dict(
        value=bank_change * spread_bp * factor - cost,
        cost=cost,
        reserve=reserve,
        product=product_change,
        shifted=transfer,
        bank=bank_change,
    )


def quote(client: dict, term: dict, bp: int, basis: int, truth: dict | None = None) -> dict:
    """Fully known ex-ante features. Only the evaluation path supplies truth."""
    i = client["id"]
    p0 = client["p0"]
    slope = client["elasticity"] * term["fit"]
    if truth is not None and not client["auto"]:
        p0 = min(1.0, p0 * float(truth["demand"][i]))
        slope *= float(truth["sensitivity"][i])
    p1 = p0 - (1.0 - p0) * math.expm1(-bp * slope)
    days = term_days(date.fromisoformat(client["maturity"]), term["months"])
    return dict(
        cashflows(
            client["principal"],
            client["balance"],
            p0,
            p1,
            client["shift"],
            days,
            basis,
            term["spread_bp"],
            bp,
        ),
        p0=p0,
        p1=p1,
        days=days,
    )


def make_data(world: dict, cfg: dict) -> dict:
    w = canonical(world)
    n = len(w["id"])
    if (
        cfg["basis"] not in (360, 365)
        or not 0 <= cfg["shift"] <= 1
        or any(
            not math.isfinite(cfg[k]) or cfg[k] < 0
            for k in (
                "budget_bp",
                "sensitivity",
                "bonus_step_bp",
                "short_cap",
                "middle_cap",
                "long_cap",
            )
        )
        or cfg["bonus_step_bp"] <= 0
        or int(cfg["bonus_step_bp"]) != cfg["bonus_step_bp"]
    ):
        raise ValueError("Invalid deposit parameters")
    months = [cfg[k] for k in ("short_months", "middle_months", "long_months")]
    if not all(type(x) is int for x in months) or not 0 < months[0] < months[1] < months[2] <= 120:
        raise ValueError("Terms must be positive and increasing")
    # Follow deposits.csv's rolling synthetic maturity calendar after sorting by ID.
    # This is a contractual date, not an ID-based response feature.
    due = np.arange(n) % 30 + 1
    if "deposit_due" in world:
        due = np.asarray(world["deposit_due"])[np.argsort(world["id"])]
        if due.shape != (n,) or due.dtype.kind not in "iu" or np.any((due < 1) | (due > 30)):
            raise ValueError("Invalid maturity")
    relevant = w["deposit"] > 0
    valid = relevant & w["consent"] & (w["recent"] < 2)
    clients = []
    groups = defaultdict(list)
    for j in np.flatnonzero(valid):
        d = int(due[j])
        group = int(4 * w["segment"][j] + 2 * int(w["activity"][j] > 0.5) + int(d > 15))
        auto = bool(w["activity"][j] > 0.82)
        p0 = (
            1.0
            if auto
            else float(
                np.clip(
                    0.26
                    + 0.4 * w["activity"][j]
                    + 0.13 * w["digital"][j]
                    - cfg["market_bp"] / 1000.0,
                    0.02,
                    0.98,
                )
            )
        )
        slope = (
            (0.010 + 0.021 * w["digital"][j])
            * cfg["sensitivity"]
            * math.exp(-cfg["market_bp"] / 250.0)
        )
        client = dict(
            id=int(j),
            group=group,
            principal=float(w["deposit"][j]),
            balance=float(w["balance"][j]),
            p0=p0,
            elasticity=float(slope),
            maturity=(AS_OF + timedelta(days=d)).date().isoformat(),
            day=d,
            shift=cfg["shift"],
            auto=auto,
            consent=bool(w["consent"][j]),
            recent=int(w["recent"][j]),
        )
        clients.append(client)
        groups[group].append(client)
    total = math.fsum(client["principal"] for client in clients)
    caps = [cfg[k] for k in ("short_cap", "middle_cap", "long_cap")]
    terms = [
        dict(
            months=m,
            spread_bp=cfg["spread_bp"] + (k - 1) * cfg["curve_bp"],
            cap=total * caps[k],
            fit=(1.12, 1.0, 0.82)[k],
        )
        for k, m in enumerate(months)
    ]
    levels = [int(cfg["bonus_step_bp"]) * j for j in (1, 2, 3)]
    choices = []
    for g, members in sorted(groups.items()):
        principal = math.fsum(q["principal"] for q in members)
        for term in terms:
            for bp in levels:
                rows = [quote(client, term, bp, cfg["basis"]) for client in members]
                choices.append(
                    dict(
                        group=g,
                        months=term["months"],
                        bp=bp,
                        principal=principal,
                        value=math.fsum(row["value"] for row in rows),
                        cost=math.fsum(row["cost"] for row in rows),
                        reserve=math.fsum(row["reserve"] for row in rows),
                    )
                )
    return dict(
        choices=choices,
        clients=clients,
        terms=terms,
        levels=levels,
        basis=cfg["basis"],
        n=n,
        eligible=len(clients),
        total=total,
        excluded=int((relevant & ~valid).sum()),
        budget=total * cfg["budget_bp"] / 10000.0,
    )


def selected_clients(data: dict, decision: dict, truth: dict | None = None):
    terms = {t["months"]: t for t in data["terms"]}
    policy = {r["group"]: r for r in decision["rows"]}
    for q in data["clients"]:
        if q["group"] in policy:
            row = policy[q["group"]]
            yield q, row, quote(q, terms[row["months"]], row["bp"], data["basis"], truth)


def candidates(data: dict, decision: dict, cfg: dict) -> list[dict]:
    """Integration adapter. Unpaid contact costs are deducted later, once, by P01."""
    offers = []
    for q, row, f in selected_clients(data, decision):
        if not q["consent"] or q["recent"] >= 2:
            continue
        scale = min(30, f["days"]) / f["days"]
        offers.append(
            dict(
                id=q["id"],
                value=f["value"] * scale,
                cost=f["cost"] * scale,
                risk=0.0,
                label=f"Tái tục {row['months']} tháng, cộng {row['bp']} điểm cơ bản",
                expires=q["day"],
            )
        )
    return offers


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    rows = [f for _, _, f in selected_clients(data, decision, truth)]

    def total(field):
        return math.fsum(r[field] for r in rows)

    return dict(
        kpi=total("value"),
        contacted=len(rows),
        extra_product_k=total("product"),
        internal_k=total("shifted"),
        extra_bank_k=total("bank"),
        reserved_k=total("reserve"),
        expected_cost_k=total("cost"),
        already_renewing_cost_k=math.fsum(r["p0"] * r["reserve"] for r in rows),
    )
