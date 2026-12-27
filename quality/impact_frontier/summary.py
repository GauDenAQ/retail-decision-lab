"""Paired descriptive counts and reproducible, pre-specified counterexamples."""

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np

from . import BASE, JS_BUDGETS, LIMIT, METHODS, NOTICE, SCENES, SEEDS, TOL, UNIT, need

EXACT = ("cheap", "assisted", "contacts", "spent", "forecast", "by_T", "by_R")
OUTCOMES = tuple(k for scene in SCENES for k in (scene, scene + "_draw"))
DECREASING = ("contacts", "spent", "forecast", "by_T", "by_R") + OUTCOMES


def point(columns, index):
    return {key: columns[key][index].item() for key in EXACT + OUTCOMES}


def change(case, plan, b):
    changed = np.flatnonzero(plan[b] != plan[b + 1])
    return dict(
        changed_customers=len(changed),
        first_changes=[
            [case["rows"][i]["id"], int(plan[b, i]), int(plan[b + 1, i])]
            for i in changed[:8]
        ],
    )


def decrease_positions(key, column):
    return np.flatnonzero(np.diff(column) < (0 if key in EXACT else -TOL))


@dataclass
class Sweep:
    signatures: list = field(default_factory=list)
    totals: dict = field(
        default_factory=lambda: defaultdict(lambda: np.zeros(LIMIT + 1))
    )
    decreases: dict = field(default_factory=dict)
    witnesses: dict = field(default_factory=dict)
    rankings: dict = field(default_factory=dict)

    def keep(self, label, seed, where):
        # For transitions, the lower budget fixes the distance to the base limit.
        if not len(where):
            return None
        b = int(where[np.abs(where - BASE).argmin()])
        rank = (abs(b - BASE), seed, b)
        if label in self.rankings and self.rankings[label] <= rank:
            return None
        self.rankings[label] = rank
        return b

    def consume(self, case, plans, metrics, bounds, signatures):
        seed = case["seed"]
        need(seed == SEEDS[len(self.signatures)], "unexpected seed order")
        self.signatures.append(
            dict(seed=seed, eligible=len(case["rows"]), plans_sha256=signatures)
        )
        for scene in SCENES:
            self.totals["upper_" + scene] += bounds[scene]
        for name in METHODS:
            row = metrics[name]
            for key in EXACT + OUTCOMES:
                self.totals[name + "_" + key] += row[key]
            for key in DECREASING:
                where = decrease_positions(key, row[key])
                counts = self.decreases.setdefault(name, {}).setdefault(
                    key, dict(steps=0, seeds=0)
                )
                counts["steps"] += len(where)
                counts["seeds"] += int(len(where) > 0)
                label = "drop_" + name + "_" + key
                b = self.keep(label, seed, where)
                if b is not None:
                    self.witnesses[label] = dict(
                        seed=seed,
                        method=name,
                        measure=key,
                        budget=b * UNIT,
                        next_budget=(b + 1) * UNIT,
                        before=point(row, b),
                        after=point(row, b + 1),
                        **change(case, plans[name], b),
                    )
        for scene in SCENES:
            t = metrics["T"][scene]
            top = np.ones(len(t), dtype=bool)
            for alt in METHODS[1:]:
                other = metrics[alt][scene]
                better = other - t > TOL
                top &= ~better
                label = f"{scene}_{alt}_beats_T"
                self.totals[label] += better
                self.totals[f"{scene}_T_beats_{alt}"] += t - other > TOL
                b = self.keep(label, seed, np.flatnonzero(better))
                if b is not None:
                    self.witnesses[label] = dict(
                        seed=seed,
                        scene=scene,
                        opponent=alt,
                        budget=b * UNIT,
                        T=point(metrics["T"], b),
                        other=point(metrics[alt], b),
                    )
            self.totals[scene + "_T_among_best"] += top

    def finish(self):
        need(len(self.signatures) == len(SEEDS), "incomplete development sample")
        n = len(SEEDS)
        table = {"budget_vnd": UNIT * np.arange(LIMIT + 1)}
        for key, total in self.totals.items():
            if "_beats_" in key or key.endswith("_among_best"):
                table[key] = total.astype(np.int64)
            else:
                table[key] = total / n
        decreasing_means = {
            m: {k: len(decrease_positions(k, table[m + "_" + k])) for k in DECREASING}
            for m in METHODS
        }
        report = {
            "notice": NOTICE,
            "scope": "exploratory development only",
            "unit": "VND/90 days",
            "seeds": n,
            "eligible_total": sum(p["eligible"] for p in self.signatures),
            "effective_limits": LIMIT + 1,
            "adjacent_pairs_per_method": LIMIT * n,
            "schedules": (LIMIT + 1) * n * len(METHODS),
            "js_budgets": list(JS_BUDGETS),
            "js_plans_checked": len(JS_BUDGETS) * n * len(METHODS),
            "js_environment_checks_at_base": len(SCENES) * n * len(METHODS),
            "decreases": self.decreases,
            "decreases_in_sample_means": decreasing_means,
            "witnesses": self.witnesses,
            "development": self.signatures,
        }
        return table, report
