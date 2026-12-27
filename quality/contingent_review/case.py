"""One fixed teaching case in the released development panel. No arbitrary inputs."""
import json
import sys

import numpy as np

from . import FOCUS, NOTICE, audit, cash, digest, require, signal


def explain():
    record = audit.load()[0]
    data, paths = audit.prior.requests(record["seed"], record["data"])
    series = paths["reversal"]
    item = record["panels"][FOCUS]["reversal"]
    visits = record["schedules"][item["decision_hash"]]
    history = record["traces"][item["trace"]]
    require(digest(series.tolist()) == record["path_hash"]["reversal"], "case path")
    cash.receipt(visits, history)
    result, obs = cash.execute(data, visits, series)
    audit.equal(item, dict(result, trace=digest(history), decision_hash=digest(visits)))
    audit.inspect_stage(data, signal.public_mean(data["history"]), FOCUS, visits, obs, history, None)
    available, served = obs
    total = series.sum(axis=1)
    valid = np.flatnonzero(total > 0)
    worst = int(valid[np.argmin(served[valid].sum(axis=1)/total[valid])])
    stock = data["initial"][worst]
    bookings = {day: target for machine, day, target in visits if machine == worst}
    daily = []
    for day, (before, paid, requested) in enumerate(zip(
            available[worst].tolist(), served[worst].tolist(), series[worst].tolist(), strict=True)):
        goal = bookings.get(day, 0)
        require(before == max(stock, goal) and paid == min(requested, before), "machine flow")
        daily.append(dict(day=day, opening=stock, target=goal, loaded=before-stock,
                          requested=requested, served=paid, lost=requested-paid, closing=before-paid))
        stock = before-paid
    return dict(notice=NOTICE, position=1, scene="reversal", policy=FOCUS,
                unit="bó, chi phí nghìn đồng cho 14 ngày",
                network={k:result[k] for k in ("demand_bundles", "served_bundles", "fill_rate",
                  "below90", "machines_short3", "transport_k", "holding_k", "shortage_cost_k",
                  "revision_k", "operating_k", "terminal_cost_k", "full_k")},
                decisions=[{k:m[k] for k in ("day","group","signals","quota","remaining")}
                           for m in history],
                machine=worst, served=int(served[worst].sum()), requested=int(total[worst]),
                fill=result["worst_machine"], history=daily)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(explain(), ensure_ascii=False, allow_nan=False, indent=2))
