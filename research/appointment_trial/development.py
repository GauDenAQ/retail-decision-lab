"""Exercise old P07 labels only. Independent of any registration or real trial folder."""
from collections import Counter
import json
from time import perf_counter

from research.shift_assignment import api, market

from . import NOTICE, cases, registry, solver

SEEDS = (*range(19701, 19731), 220950)


def run():
    started = perf_counter()
    saved, differences = [], []
    states = Counter()
    with registry.one_thread() as env:
        for i, seed in enumerate(SEEDS):
            p = market.prepare(seed, "absence", "small")[0]
            old, proof, info = api.decide(p)
            row = cases.decision(i, seed)
            f = row["frozen"]
            solver.replay(p, f["decisions"], f["proof"], f["diagnostics"], f["solver"])
            if seed == 220950:
                region = f["solver"]["regions"][1]
                special = dict(seed=seed, old=info["nominal"]["mip"],
                               new=f["diagnostics"]["nominal"]["mip"],
                               region=region["region"], status=region["status"],
                               message=region["message"], nodes=region["nodes"],
                               variables=len(region["x"] or []), picked=len(region["chosen"]),
                               old_source=info["nominal"]["region_sources"][1],
                               new_source=region["source"])
            else:
                states.update(str(x["status"]) for x in f["solver"]["regions"])
                expected = dict(decisions=old, proof=proof, diagnostics=info,
                                choices=cases.select(p, cases._routes(old)))
                unequal = [k for k, v in expected.items() if registry.encode(v) != registry.encode(f[k])]
                if unequal:
                    differences.append(dict(seed=seed, fields=unequal))
            saved.append(row)
        for i, seed in enumerate(SEEDS):
            w = cases.grade(saved[i], i, seed)
            registry.same(cases.readback(w, i, seed), saved[i]["commitment"], "Dấu ca thử")
    return dict(notice=NOTICE, comparison=30, differences=differences,
                regional_statuses=dict(states), diagnostic=special, verified=len(saved),
                environment=env, elapsed_s=round(perf_counter()-started, 3))


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True))
