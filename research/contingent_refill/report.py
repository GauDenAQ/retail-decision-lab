"""Descriptive paired contrasts on 32 reused development episodes."""

from __future__ import annotations

import csv
from io import StringIO
from statistics import mean

from . import NOTICE, SCENES, UNIT, runner, verify
from .ledger import check

CONTROL, SHARED, CARRY, BOTH = [r.name for r in runner.CORE]
NUMBERS = (
    "demand_bundles", "served_bundles", "shortage_bundles", "lost4", "lost7", "lost7to9", "trips",
    "trips4", "trips7", "empty_trips", "holding_k", "transport_k", "shortage_cost_k", "terminal_cost_k",
    "revision_k", "direct_k", "operating_k", "full_k", "fill_rate", "below90", "worst_machine",
    "worst_decile", "machines_short3", "max_machine_lost",
)


def metrics(rows):
    short = sum(v["shortage_bundles"] for v in rows)
    trips = sum(v["trips"] for v in rows)
    empty = sum(v["empty_trips"] for v in rows)
    total = sum(v["demand_bundles"] for v in rows)
    inventory = [v["daily"]["closing"][3] for v in rows]
    return dict(n=len(rows), attained=sum(v["met"] for v in rows),
                metrics={k:mean(v[k] for v in rows) for k in NUMBERS},
                least_fill=min(v["fill_rate"] for v in rows), pooled_fill=(total-short)/total,
                least_local=min(v["worst_machine"] for v in rows),
                worst_local_lost=max(v["max_machine_lost"] for v in rows),
                total_empty=empty, total_visits=trips, empty_fraction=empty/trips if trips else None,
                initial_empty=sum(sum(v["daily"]["empty"][:4]) for v in rows),
                stock_after_day3=mean(inventory))


def difference(new, old):
    changes = {k:mean(x[k]-y[k] for x,y in zip(new,old,strict=True)) for k in NUMBERS}
    recover = sum(x["met"] and not y["met"] for x,y in zip(new, old))
    worsened = sum(y["met"] and not x["met"] for x,y in zip(new, old))
    saved = sum(x["operating_k"] < y["operating_k"] for x,y in zip(new, old))
    service = sum(x["shortage_bundles"] < y["shortage_bundles"] for x,y in zip(new, old))
    direct = sum(changes[k] for k in ("transport_k", "holding_k", "revision_k"))
    check(abs(changes["direct_k"]-direct) < 1e-9 and
          abs(changes["operating_k"]-direct-changes["shortage_cost_k"]) < 1e-9 and
          abs(changes["full_k"]-changes["operating_k"]-changes["terminal_cost_k"]) < 1e-9,
          "Cost decomposition")
    return dict(delta=changes, regained=recover, flipped=worsened, net_pass=recover-worsened,
                cheaper=saved, fewer_lost=service)


def factorial(groups):
    a,b,c,d = (groups[n] for n in (CONTROL, SHARED, CARRY, BOTH))
    together = difference(d,a)
    early = difference(c,a)
    later = difference(b,a)
    interaction = {k:mean(w[k]-z[k]-y[k]+x[k] for x,y,z,w in zip(a,b,c,d,strict=True)) for k in NUMBERS}
    check(all(abs(together["delta"][k]-early["delta"][k]-later["delta"][k]-interaction[k]) < 1e-9
              for k in NUMBERS), "Factorial decomposition")
    return dict(both=together, carry_given_single=early, carry_given_shared=difference(d,b),
                share_without_carry=later, share_with_carry=difference(d,c),
                interaction=dict(delta=interaction,
                                 net_pass=together["net_pass"]-early["net_pass"]-later["net_pass"]))


def frontier(stats, attribute):
    def service(row):
        return row[attribute] if attribute == "attained" else row["metrics"][attribute]
    def fee(row):
        return row["metrics"]["operating_k"]
    def beats(x,y):
        return (fee(x) <= fee(y) and service(x) >= service(y) and
                (fee(x) < fee(y) or service(x) > service(y)))
    return sorted((name for name,m in stats.items() if not any(beats(b,m) for b in stats.values())),
                  key=lambda k:(fee(stats[k]),k))


def summarize(records):
    scenes = {}
    for scene in SCENES:
        groups = {name:[r["panels"][name][scene] for r in records] for name in runner.NAMES}
        stats = {name:metrics(rows) for name,rows in groups.items()}
        contrasts = {name:difference(groups[BOTH], rows) for name,rows in groups.items() if name != BOTH}
        traces = [r["traces"][r["panels"][BOTH][scene]["trace"]] for r in records]
        diagnostics = {}
        for i in range(4):
            stamps = [trace[i] for trace in traces]
            regimes = [s["group"] for s in stamps]
            diagnostic = dict(modes={g:regimes.count(g) for g in sorted(set(regimes))},
                              mean_quota=mean(x["quota"] for x in stamps),
                              mean_shadow=mean(x["shadow"] for x in stamps),
                              strict_sweep_gain=sum(x["projected_micro_k"] < x["before_micro_k"]
                                                    for x in stamps))
            diagnostics[str(stamps[0]["day"])] = diagnostic
        scenes[scene] = dict(scores=stats, contrasts=contrasts, factorial=factorial(groups),
                             diagnostics=diagnostics, efficient_by_pass=frontier(stats, "attained"),
                             efficient_by_fill=frontier(stats, "fill_rate"))
    order = {}
    for name in runner.NAMES:
        base, high, low = [scenes[s]["scores"][name] for s in SCENES]
        order[name] = dict(min_pass=min(base["attained"], high["attained"]),
                           service=mean(r["metrics"]["fill_rate"] for r in (base, high)),
                           charge_k=mean(r["metrics"]["operating_k"] for r in (base, high, low)),
                           empty=sum(r["total_empty"] for r in (base, high, low)))
    rank = sorted(order, key=lambda n:(-order[n]["min_pass"],-order[n]["service"],
                                       order[n]["charge_k"],order[n]["empty"],n))
    return dict(n=len(records), scenes=scenes, ordering=order, ranking=rank)


def csv_view(records):
    buffer = StringIO(newline="")
    out = csv.DictWriter(buffer, fieldnames=["position","seed","scene","method",*NUMBERS,"met",
                                             "initial_empty","stock_after_day3","decision_hash","trace","notice"],
                         lineterminator="\n")
    out.writeheader()
    for position,row in enumerate(records, 1):
        for scene in SCENES:
            for name in runner.NAMES:
                card = row["panels"][name][scene]
                values = {k:v for k,v in card.items() if k != "daily"}
                out.writerow(dict(position=position, seed=row["seed"], scene=scene, method=name,
                                  initial_empty=sum(card["daily"]["empty"][:4]),
                                  stock_after_day3=card["daily"]["closing"][3], **values, notice=NOTICE))
    return buffer.getvalue().encode("utf-8")


def files(records):
    document = dict(notice=NOTICE, unit=UNIT, phase="development", primary=BOTH, paired=CONTROL,
                    source_sha256=verify.DIGEST, first4=summarize(records[:4]), rest28=summarize(records[4:]),
                    all32=summarize(records))
    return {"summary.json":runner.canonical(document)+b"\n", "observations.csv":csv_view(records)}


def check_files(write=False):
    records = verify.audit()
    outputs = files(records)
    if write:
        check(all(not (runner.HERE/key).exists() for key in outputs), "Keep the original results")
        for name, raw in outputs.items():
            with (runner.HERE/name).open("xb") as stream:
                stream.write(raw)
    for name, raw in outputs.items():
        check((runner.HERE/name).read_bytes().replace(b"\r\n",b"\n") == raw, "Changed output "+name)
    total = len(records)*len(runner.NAMES)*len(SCENES)
    return dict(notice=NOTICE, periods=len(records), methods=len(runner.NAMES),
                schedules=total, stages=4*total, sha256_lf=verify.DIGEST)
