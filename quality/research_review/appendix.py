"""Check exposure denominators and posterior recommendations in the post-hoc appendix."""

from collections import defaultdict
import json
from math import isclose
from statistics import fmean

import numpy as np
from pilots.pricing.design import population
from quality.menu.oracle import Book, CASES, GRID, make_future

from .common import MENU, need, same
from .option import SCENES, law, training


def burden(book, action):
    if not action:
        return np.zeros((2, 3))
    members = list(GRID[action - 1])
    odds = book.odds[members]
    weighted = odds * book.mass / (1 + odds.sum(axis=0))
    uptake = weighted.sum(0)
    costly = (weighted * (book.payment[members] > 0.005 * book.income)).sum(0)
    lost = (weighted * book.lost[members]).sum(0)
    group = book.income < 9000
    return np.array(
        [
            [100 * field[q].sum() / book.mass[q].sum() for field in (uptake, costly, lost)]
            for q in (group, ~group)
        ]
    )


def diagnostics(markets, policies):
    stored = json.loads((MENU / "diagnostics.json").read_bytes())
    found = defaultdict(list)
    for seed in range(4619, 4631):
        x, _ = population(seed)
        rule = policies["split", seed]["menu_by_k"]
        for scene in SCENES:
            book = Book(x, CASES[scene], make_future(seed, 1000))
            p = markets[seed, scene][1]
            for method in ("none", "nominal", "immediate", "option"):
                segments = rule[method]
                pmf = law(p, segments[-1][1])
                total = sum(burden(book, c + 1) * pmf[a : b + 1].sum() for a, b, c in segments)
                for g, label in enumerate(("watch", "other")):
                    for k, metric in enumerate(("uptake", "high_fee", "lost_waiver")):
                        for name in (scene, "equal"):
                            found[name, method, label, metric].append(total[g, k])
    for (scene, method, group, key), values in found.items():
        same(stored["percentages"][scene][method][group][key], fmean(values), "exposure", 1e-8)
    ex = stored["example"]
    need(
        ex["seed"] == 4625 and ex["table_hash"] == policies["split", 4625]["table_hash"], "example"
    )
    values, rates = training(4625, list(range(4601, 4619)), markets)
    mass = law(rates, 144)
    posterior = mass / mass.sum(axis=1, keepdims=True)
    estimates = posterior @ values[:, 1:]
    need(len(ex["tickets"]) == 145, "ticket count")
    for k, entry in enumerate(ex["tickets"]):
        a = int(np.argmax(estimates[k] >= estimates[k].max() - 1e-9))
        gain = float(estimates[k, a]) * 11 / 12
        same(
            entry,
            dict(
                k=k,
                m=144,
                menu=a if gain > 0 else -1,
                best_if_mandatory=a,
                conditional_launch_advantage=gain,
                loss_if_launched=float(posterior[k, values[:, a + 1] < 0].sum()),
                sunk=1120.0,
                net_if_cancel=-1120.0,
                net_if_launch=gain - 1120.0,
                conditional_net=max(gain, 0.0) - 1120.0,
            ),
            "K",
            1e-6,
        )
        need(isclose(entry["probability"], mass[k].mean(), rel_tol=1e-10, abs_tol=0), "count mass")
    return dict(exposures=len(found), tickets=len(ex["tickets"]))
