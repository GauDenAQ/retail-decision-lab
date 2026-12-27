"""A classroom generator, independent of the research data and its random streams."""

from copy import deepcopy
from hashlib import sha256
import json
import random

from . import DESIGN, FEES, NOTICE, T975, VERSION


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def _rng(seed, lot, stream):
    return random.Random(f"{VERSION}/{seed}/{lot}/{stream}")


def _schedule(rows, rng, limits):
    # Rank two predicted net gains per person. No log or target responses exist yet.
    options = []
    for i, row in enumerate(rows):
        q = row["q_pct"]
        for a in (1, 2):
            effect = q[a] - q[0] + rng.randint(-8, 8)
            value = row["margin_k"] * effect - 100 * FEES[a]
            options.append((-value, i, a))
    actions = [0] * len(rows)
    for _, i, arm in sorted(options):
        if not actions[i] and limits[arm]:
            actions[i] = arm
            limits[arm] -= 1
    return actions


def _lot(seed, number):
    profile = _rng(seed, number, "profiles")
    rows = []
    for group, e in DESIGN.items():
        for _ in range(20):
            q0 = profile.randint(20, 65)
            q1 = q0 + profile.randint(-8, 15) + 5 * (group == "high")
            q2 = q0 + profile.randint(-5, 19) + 6 * (group == "low")
            rows.append(dict(id=len(rows) + 1, group=group, e_pct=e.copy(),
                             margin_k=profile.randint(75, 240), q_pct=[q0, q1, q2]))
    # The labels denote two synthetic plans, not refits of the research models.
    for k, limits in (("R", [0, 16, 5]), ("T", [0, 12, 7])):
        choice = _schedule(rows, _rng(seed, number, k), limits)
        for row, action in zip(rows, choice, strict=True):
            row[k] = action

    lottery = _rng(seed, number, "assignment")
    response = _rng(seed, number, "response")
    drift = response.randint(-5, 5)
    for g, design in enumerate(DESIGN.values()):
        draws = [a for a, pct in enumerate(design) for _ in range(pct // 5)]
        lottery.shuffle(draws)
        for row, a in zip(rows[g * 20:(g + 1) * 20], draws, strict=True):
            # Only one observed response is ever emitted.
            p = row["q_pct"][a] + drift + (0, -3, 2)[a]
            row.update(arm=a, y=int(response.randrange(100) < p),
                       observed=response.randint(90, 95))
    return dict(lot=number, rows=rows)


def _probes(seed, rows):
    rng = _rng(seed, 0, "diagnostics")
    probes = []
    for field, value in (("ok", None), ("observed", 96), ("y", 2), ("arm", 3),
                         ("q_pct", [45, 101, 40]), ("e_pct", [40, 40, 20]),
                         ("e_pct", [0, 50, 50]), ("observed", 89)):
        row = deepcopy(rng.choice(rows))
        if field != "ok":
            row[field] = value
        probes.append(row)
    rng.shuffle(probes)
    return probes


def make_case(seed):
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("Hạt bài tập phải là số nguyên từ 0 đến 2147483647.")
    lots = [_lot(seed, i) for i in range(1, 9)]
    case = dict(version=VERSION, disclaimer=NOTICE, seed=seed, unit="nghìn đồng/lô 90 ngày",
                fees_k=list(FEES), design_pct=deepcopy(DESIGN), t975=T975,
                lots=lots, probes=_probes(seed, lots[0]["rows"]))
    return dict(case, case_id=sha256(canonical(case)).hexdigest())


def validate(case):
    if type(case) is not dict:
        raise ValueError("Đề phải là đối tượng JSON.")
    fresh = make_case(case.get("seed"))
    if canonical(case) != canonical(fresh):
        raise ValueError("Đề đã thay đổi. Tạo lại bằng hạt và phiên bản gốc.")
    return fresh


def blank(case):
    return dict(case_id=case["case_id"], disclaimer=NOTICE,
                checks=[None] * len(case["probes"]),
                lots=[dict(lot=lot["lot"], changed=None, cost_R_k=None, cost_T_k=None,
                           ipw_k=None, aipw_k=None) for lot in case["lots"]],
                summary=dict(mean_ipw_k=None, mean_aipw_k=None, se_k=None,
                             low_k=None, high_k=None, verdict=None))
