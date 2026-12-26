"""Bundle pricing under mutually exclusive customer choices.

The optimization target is the change in 12-month expected contribution
against an outside market. Comparisons use the same assortment grid.
"""

from __future__ import annotations

from itertools import product
from typing import Iterable

import numpy as np

from .market import CONTROLS, NAMES, Market, catalog, features, settings

TITLE = "Thiết kế gói dịch vụ và phí"
UNIT = "nghìn đồng/12 tháng"
KPI = "Lãi đóng góp tăng thêm"


def generate(world: dict, cfg: dict) -> dict:
    settings(cfg)
    return features(world, cfg)


def _decision(market: Market, rows: list[dict], tested: int, exact: bool = False) -> dict:
    score = market.forecast(rows)
    return dict(
        status="OPTIMAL" if exact else "FEASIBLE",
        rows=rows,
        objective=score,
        bound=score if exact else None,
        gap=0.0 if exact else None,
        examined=tested,
    )


def baseline(data: dict, cfg: dict) -> dict:
    """Moderate price, first exemption threshold, standard benefits, two tiers."""
    grid = catalog(cfg)
    return _decision(Market(data, cfg), [grid[0][4], grid[1][4]], 1)


def separate(data: dict, cfg: dict) -> dict:
    """Price each plan as if it alone entered the outside market, then reprice the union."""
    market = Market(data, cfg)
    rows, tested = [], 0
    for index, options in enumerate(catalog(cfg)):
        values = [market.forecast([row]) for row in options]
        tested += len(values)
        best = int(np.argmax(values))
        if index < 2 or values[best] > 0:
            rows.append(options[best])
    return _decision(market, rows, tested)


def coordinate(data: dict, cfg: dict) -> dict:
    """Optimize one tier at a time. A local fixed point has no global certificate."""
    market = Market(data, cfg)
    grid = catalog(cfg)
    chosen = [grid[0][4], grid[1][4]] + ([None] if len(grid) == 3 else [])
    tested = 0
    for _ in range(5):
        previous = chosen.copy()
        for tier, options in enumerate(grid):
            alternatives = options if tier < 2 else [None, *options]

            def score(row: dict | None) -> float:
                trial = chosen.copy()
                trial[tier] = row
                return market.forecast([r for r in trial if r is not None])

            chosen[tier] = max(alternatives, key=score)
            tested += len(alternatives)
        if previous == chosen:
            break
    return _decision(market, [r for r in chosen if r is not None], tested)


EXTRA = {"separate": separate, "coordinate": coordinate}


def assortments(cfg: dict) -> Iterable[list[dict]]:
    """Same ordered search space as solve, useful for the uncached comparator."""
    grid = catalog(cfg)
    for a, b in product(grid[0], grid[1]):
        yield [a, b]
        if len(grid) == 3:
            for c in grid[2]:
                yield [a, b, c]


def uncached(data: dict, cfg: dict) -> dict:
    """Development comparator. Rebuild weights and cash flows for every menu."""
    market = Market(data, cfg)
    rows = list(assortments(cfg))
    return _decision(market, max(rows, key=market.forecast), len(rows), exact=True)


def solve(data: dict, cfg: dict) -> dict:
    """Exact bounded enumeration. Cache the numerator and denominator per offer.

    Prepare two required tiers once, then test third-tier additions without
    materializing a customer-by-assortment matrix. The first maximum wins.
    """
    market = Market(data, cfg)
    grid = catalog(cfg)

    def sufficient(row: dict) -> tuple:
        item = market.offer(row)
        return row, item.weight, item.weight * item.profit

    options = [[sufficient(row) for row in tier] for tier in grid]
    best, selected, tested = -np.inf, [], 0
    old = float(market.old.sum())
    overhead = market.n * market.rollout
    # Each entry covers every customer. All menus share the same outside market.
    for (a, wa, ga), (b, wb, gb) in product(options[0], options[1]):
        z = market.z0 + wa + wb
        g = market.g0 + ga + gb
        value = float((g / z).sum()) - old - 2 * overhead
        tested += 1
        if value > best:
            best, selected = value, [a, b]
        if len(grid) == 3:
            for c, wc, gc in options[2]:
                value = float(((g + gc) / (z + wc)).sum()) - old - 3 * overhead
                tested += 1
                if value > best:
                    best, selected = value, [a, b, c]
    return _decision(market, selected, tested, exact=True)


def evaluate(data: dict, decision: dict, truth: dict, cfg: dict) -> dict:
    """Conditional expectation under hidden demand and price-sensitivity shocks."""
    market = Market(
        data, cfg, demand=np.asarray(truth["demand"]), sensitivity=np.asarray(truth["sensitivity"])
    )
    proposals = [market.offer(row) for row in decision["rows"]]
    gains, z = market.individual(proposals)
    prob = np.asarray([item.weight / z for item in proposals])
    outside = market.outside / z
    before = market.outside / market.z0
    new = float(prob.sum())

    def expected(name: str) -> float:
        return sum(float(np.sum(p * getattr(item, name))) for p, item in zip(prob, proposals))

    # Totals in expected customers, prices and contribution in thousand VND.
    return dict(
        kpi=float(gains.sum()),
        new_customers=new,
        waived_ratio=expected("waived") / new if new else None,
        tier_customers=prob.sum(axis=1).tolist(),
        retained_legacy=float(outside[0].sum()),
        unbundled=float(outside[1].sum()),
        inactive=float(outside[2].sum()),
        displaced_legacy=float((before[0] - outside[0]).sum()),
        reactivated=float((before[2] - outside[2]).sum()),
        fees_k=expected("fee"),
        benefits_k=expected("reward"),
        stimulated_spend_k=expected("stimulated"),
        overhead_k=market.n * market.rollout * len(proposals),
        negative_profiles=int(np.sum(gains < 0)),
    )


def candidates(data: dict, decision: dict, cfg: dict) -> list[dict]:
    """One plan per profile versus the outside market, averaged over 12 months.

    This is the incremental effect of presenting one available plan in isolation.
    Rollout is a menu-level cost already incurred, excluded on both sides here.
    The coordinator applies its own contact, eligibility and channel costs.
    """
    market = Market(data, cfg)
    proposals = [market.offer(row) for row in decision["rows"]]
    rates = [item.weight / (market.z0 + item.weight) for item in proposals]
    values = [rate * (item.profit - market.old) / 12 for item, rate in zip(proposals, rates)]
    best = np.argmax(values, axis=0)
    result = []
    for i, j in enumerate(best):
        if values[j][i] <= 0:
            continue
        item = proposals[j]
        result.append(
            dict(
                id=int(market.id[i]),
                value=float(values[j][i]),
                cost=float(rates[j][i] * item.reward[i] / 12),
                risk=0.0,
                label=f"{NAMES[j]} · phí dự kiến {item.fee[i] / 12:g} nghìn/tháng",
                expires=30,
            )
        )
    return result


def explain(data: dict, decision: dict, cfg: dict) -> dict:
    """Show the actual profile and counterfactual menu at decision time."""
    market = Market(data, cfg)
    if not market.n:
        return dict(selected="Không có hồ sơ.", rejected="Không có khách để đề xuất.")
    rows = decision["rows"]
    plans = [market.offer(row) for row in rows]
    gains, z = market.individual(plans)
    i = int(np.argmax(gains))
    j = int(np.argmax([item.weight[i] for item in plans]))
    item = plans[j]
    options = catalog(cfg)[j]
    alternative = next(
        r
        for r in options
        if r["fee"] != rows[j]["fee"]
        and r["waiver"] == rows[j]["waiver"]
        and r["benefit"] == rows[j]["benefit"]
    )
    trial = list(rows)
    trial[j] = alternative
    delta = market.forecast(trial) - market.forecast(rows)
    flag = "đạt" if item.waived[i] else "chưa đạt"
    return dict(
        selected=(
            f"Hồ sơ {market.id[i]} có số dư {market.balance[i]:,.1f}, {flag} ngưỡng "
            f"{rows[j]['waiver']:,.1f} nghìn. Gói {NAMES[j]} có xác suất chọn "
            f"{item.weight[i] / z[i]:.1%}, phí thực thu nếu chọn {item.fee[i] / 12:g} nghìn/tháng."
        ),
        rejected=(
            f"Giữ mọi điều kiện khác và đổi phí niêm yết {NAMES[j]} từ "
            f"{rows[j]['fee']:g} sang {alternative['fee']:g} nghìn/tháng làm lãi dự báo "
            f"cả danh mục thay đổi {delta:+,.2f} nghìn trong 12 tháng."
        ),
    )
