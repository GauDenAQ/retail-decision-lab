"""Replay the five submitted policies, never optimize an alternative."""

from math import isfinite, isclose

import lab  # noqa: F401
import numpy as np

from retail_lab.world import make_world
from quality.menu import oracle as grid
from quality.funding.reserves import ReserveCheck
from pilots.pricing.design import digest as pricing_hash
from studies.capital.contract import fingerprint as reserves_hash

from .storage import CASES, METHODS, canonical, require, sha


def close(actual, expected, label):
    if isinstance(expected, (float, np.floating)):
        require(
            type(actual) is float
            and isfinite(actual)
            and isclose(actual, float(expected), rel_tol=1e-11, abs_tol=1e-7),
            label,
        )
    else:
        require(type(actual) is type(expected) and actual == expected, label)


def match(card, computed):
    require(set(card) == set(computed), "ledger fields")
    for k, v in computed.items():
        close(card[k], v, k)


def fixed(bundle):
    base = bundle["base"]
    for case in CASES:
        record = bundle[case]
        for key in ["input_hash", "decisions", "certificate"]:
            require(canonical(record.get(key)) == canonical(base.get(key)), "plan changed: " + key)


def pricing(seed, bundle):
    fixed(bundle)
    x, _ = make_world(1000, seed)
    r = bundle["base"]
    require(pricing_hash(x) == r["input_hash"], "P02 input")
    proof = r["certificate"]
    require(
        proof["grid_size"] == len(grid.GRID) and proof["guarded_count"] == len(grid.GUARDED),
        "P02 roster",
    )
    ids = proof["indices"]
    require(set(ids) == set(proof["values"]) == set(METHODS["pricing"]), "P02 indices")
    require(ids["baseline"] == 676 and ids["guard"] in grid.GUARDED, "P02 mandatory conditions")
    # The six peaks must bound every menu AND each have a witness. Do not call solutions().
    sheet = np.stack([grid.Book(x, state).surface() for state in grid.PLAN])
    for bound, vector in zip(proof["ceilings"], sheet, strict=True):
        require(
            np.all(vector <= bound + 1e-7) and np.any(abs(vector - bound) < 1e-7), "P02 ceiling"
        )
    ceilings = np.array(proof["ceilings"])[:, None]
    regrets = (ceilings - sheet).max(axis=0)
    floors = sheet.min(axis=0)
    legal = np.zeros(len(grid.GRID), bool)
    legal[grid.GUARDED] = True
    margins = dict(
        reference=sheet[0],
        candidate=-regrets,
        worst=floors,
        guard=np.where(legal, -regrets, -np.inf),
    )
    for name, i in ids.items():
        require(type(i) is int and 0 <= i < len(grid.GRID), "P02 invalid grid position")
        require(canonical(r["decisions"][name]) == canonical(grid.rows(i)), "P02 menu")
        for v, y in zip(proof["values"][name], sheet[:, i], strict=True):
            close(v, y, "P02 forecast")
        if name != "baseline":
            competing = np.round(margins[name], 6)
            require(
                np.all(competing <= competing[i]) and np.all(competing[:i] < competing[i]),
                "P02 better rival",
            )
    hidden = grid.make_future(seed, 1000)
    out = {}
    for case in CASES:
        book = grid.Book(x, grid.CASES[case], hidden)
        scores = {}
        for name, i in ids.items():
            report = dict(
                **book.detail(i),
                violations=0,
                forecast=sheet[0, i],
                plan_floor=floors[i],
                plan_regret=regrets[i],
                status="FIXED" if name == "baseline" else "OPTIMAL_GRID",
            )
            match(bundle[case]["methods"][name], report)
            scores[name] = float(report["score"])
        out[case] = scores
    return out


class Capital(ReserveCheck):
    """Build features for the committed population. Reuse QA accounting only."""

    def __init__(self, seed):
        self.seed = seed
        x, self.hidden = make_world(3000, seed)
        self.signature = reserves_hash({**x, "old": x["limit"]})
        old, income, spending = x["limit"], x["income"], x["spend"]
        eligible = (old > 0) & (x["risk"] <= 0.066) & (income - spending >= 2200)
        fraction = np.array([0.2, 0.55, 0.0])
        increments = np.floor(np.outer(old, fraction) / 100) * 100
        room = np.minimum(2.6 * income - old, 1.5 * (income - spending))
        allowed = (increments > 0) & (increments <= room[:, None])
        allowed[:, 2] = True
        ids, kind = np.where(allowed & eligible[:, None])
        self.ids = ids
        self.review = kind == 2
        self.region = x["region"][ids]
        self.matrix = np.eye(4)[self.region].T
        bump = fraction[kind]
        self.change = increments[ids, kind]
        self.info = 6 + 270 * x["risk"][ids] + 5 * (1 - x["activity"][ids])
        self.u = np.minimum(0.96, 0.17 + 0.59 * x["activity"][ids] + 0.1 * bump)
        self.draw = self.change * (0.27 + 0.37 * spending[ids] / income[ids])
        self.p = x["risk"][ids] * (1 + 0.9 * bump)
        self.lgd = 0.46 + 0.07 * bump
        self.nom, self.loss, self.gain = self.risk_cash(self.u)
        self.low = self.risk_cash(1.16 * self.u)[0]
        self.high = self.risk_cash(1.32 * self.u)[0]
        self.states = []
        for level in (0.84, 0.94, 1.04, 1.14, 1.24):
            realized = np.minimum(1.0, np.outer((0.6, 1.0, 1.4), level * self.u))
            self.states.append(self.risk_cash(np.average(realized, axis=0, weights=[1, 3, 1]))[0])


def reserves(seed, bundle):
    fixed(bundle)
    book = Capital(seed)
    require(bundle["base"]["input_hash"] == book.signature, "P04 input")
    out = {}
    for case, record in bundle.items():
        require(
            record["checksum"]
            == sha(canonical({k: v for k, v in record.items() if k != "checksum"})),
            "P04 payload",
        )
        scores = {}
        for name, indices in record["decisions"].items():
            report = book.details(indices, name, case)
            report["status"] = "FEASIBLE"
            match(record["methods"][name], report)
            if name == "candidate":
                book.check_bound(record["certificate"], report["plan_value_k"])
            scores[name] = float(report["score"])
        out[case] = scores
    return out
