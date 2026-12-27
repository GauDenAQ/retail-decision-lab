"""P03 cash, quota and price checks. No MILP or policy code."""

import lab  # noqa: F401
import numpy as np

from retail_lab.world import make_world
from quality.funding.deposits import DepositCheck
from pilots.deposits import population as wire
from .finance import fixed, match, close
from .storage import require, sha, canonical


class Renewal(DepositCheck):
    def __init__(self, seed):
        self.seed = seed
        x, h = make_world(8_000, seed)
        ids = np.flatnonzero((x["deposit"] > 0) & x["consent"] & (x["recent"] < 2))
        a = x["activity"][ids]
        v = x["digital"][ids]
        self.g = 4 * x["segment"][ids] + 2 * (a > 0.5) + (ids % 30 >= 15)
        self.cents = np.rint(x["deposit"][ids] * 100).astype(np.int64)
        balances = np.rint(x["balance"][ids] * 100).astype(np.int64)
        self.total = sum(map(int, self.cents))
        self.amount = self.cents / 100
        self.move = np.minimum(0.21 * self.amount, balances / 100)
        self.p = np.where(a > 0.82, 1.0, 0.26 + 0.40 * a + 0.13 * v)
        self.beta = 0.01 + 0.021 * v
        self.p_real = np.where(self.p == 1, 1.0, np.minimum(1.0, self.p * h["demand"][ids]))
        self.b_real = self.beta * h["sensitivity"][ids]
        self.latent = h["rng"].standard_normal((128, len(ids) + 1))
        self.days = np.array([92, 182, 365])
        self.need = self.total * np.array([18 * 91, 30 * 182, 22 * 365]) / 100_000
        self.caps = np.array([5 * 365, 42, 60, 40]) * self.total
        known = wire.Known(
            self.g, self.cents, balances, self.p, self.beta, np.tile(self.days, (len(ids), 1))
        )
        self.signature = wire.inputs_hash(ids, known)
        self.truth = wire.Hidden(self.p_real, self.b_real, self.latent[:, 0], self.latent[:, 1:])

    def plan_checks(self, decisions):
        keys = {}
        for name, choice in decisions.items():
            require(set(choice) == {"rows", "objective", "certificate"}, "P03 schema")
            item = [(r["group"], r["months"], r["bp"]) for r in choice["rows"]]
            require(
                item == sorted(item)
                and all(set(r) == {"group", "months", "bp"} for r in choice["rows"]),
                "P03 rows",
            )
            require(name != "baseline" or not item, "P03 baseline")
            require(name != "uniform" or all(r[1:] == (6, 10) for r in item), "P03 uniform")
            keys[name] = item
            score = self.objective(item, name == "candidate")
            close(choice["objective"], score, "P03 objective")
            if name not in ("candidate", "reference"):
                require(choice["certificate"] is None, "P03 extra certificate")
        for name in ("candidate", "reference"):
            robust = name == "candidate"
            choice = decisions[name]
            proof = choice["certificate"]
            require(
                set(proof) == {"mixture", "quota_prices", "resource_prices", "upper"}
                and len(proof["mixture"]) == (4 if robust else 1)
                and len(proof["quota_prices"]) == (15 if robust else 3)
                and len(proof["resource_prices"]) == 4,
                "P03 proof",
            )
            self.check_price_bound(proof, robust)
            score = choice["objective"]
            require(score <= proof["upper"] + 1e-5, "P03 objective above bound")
            for rival, action in keys.items():
                require(
                    self.objective(action, robust) <= score + 1e-5,
                    f"P03 {rival} dominates {name} at planning",
                )
        return keys


def deposits(seed, bundle):
    fixed(bundle)
    ledger = Renewal(seed)
    choices = ledger.plan_checks(bundle["base"]["decisions"])
    out = {}
    for case, r in bundle.items():
        require(r["eligible"] == len(ledger.g) and r["paths"] == 256, "P03 population")
        require(
            r["input_hash"] == ledger.signature
            and r["decisions_hash"] == sha(canonical(r["decisions"]))
            and r["outcome_hash"] == wire.outcomes_hash(case, ledger.truth),
            "P03 input/outcome digest",
        )
        scores = {}
        for name, keys in choices.items():
            computed = ledger.settle(keys, case, name == "candidate")
            match(r["methods"][name], computed)
            scores[name] = float(computed["score"])
        out[case] = scores
    return out
