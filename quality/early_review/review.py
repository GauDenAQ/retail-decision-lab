"""Independent ledger and headline checks. Reuse only P13's synthetic public generator."""

from __future__ import annotations

from copy import deepcopy
import csv
import gzip
from hashlib import sha256
from io import StringIO
import json
from math import ceil, fsum, isclose
from pathlib import Path
from statistics import median

import numpy as np

from studies.inventory.spec import instance

from . import NOTICE, bounds

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "research" / "early_service"
OLD = Path("research/service_level")
REFERENCE = "1ab4c733e798769ceb55e31e030eb631d4f2f0e863b98fe317066a2244d3a00d"
ARCHIVE = "83c03c39204d8c10f8a012e1ea8d1516b084d294ffd03789602bb591ea26a677"
SCENES = ("base", "reversal", "shift")
FIXED = ("periodic", "baseline", "reference")
OLD_METHODS = FIXED + ("simple", "candidate", "state", "premium", "shield", "reserve")
OPENINGS = ("locked", "full", "joint", "block", "menu")
VARIANTS = (tuple(f"{k}-{p}-150" for p in (30, 72, 180) for k in OPENINGS)
            + tuple(f"{k}-72-{s}" for s in (0, 110) for k in ("locked", "joint", "menu")))
NAMES = OLD_METHODS + VARIANTS
FOCUS, COMPARE = "menu-72-150", "locked-72-150"


def need(ok, field):
    if not ok:
        raise ValueError("Sai đối chiếu " + field)


def canonical(obj, *, ordered=False):
    return json.dumps(obj, sort_keys=not ordered, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(obj, *, ordered=False):
    return sha256(canonical(obj, ordered=ordered)).hexdigest()


def equal(actual, expected, field="trường"):
    if isinstance(expected, dict):
        need(isinstance(actual, dict) and actual.keys() == expected.keys(), field)
        for key in expected:
            equal(actual[key], expected[key], field+"."+key)
    elif isinstance(expected, float):
        need(type(actual) in (float, int) and isclose(actual, expected, rel_tol=0, abs_tol=2e-11), field)
    else:
        need(type(actual) is type(expected) and actual == expected, field)


def existing():
    data = (OLD/"development_prefix.csv").read_bytes().replace(b"\r\n", b"\n")
    need(sha256(data).hexdigest() == REFERENCE, "nguồn phát triển")
    cases = list(csv.DictReader(StringIO(data.decode("utf-8-sig"))))
    seeds = tuple(dict.fromkeys(int(row["seed"]) for row in cases))
    need(len(seeds) == 32 and len(cases) == 96, "số kỳ")
    return seeds, {(int(r["seed"]), r["scene"]): r["input_hash"] for r in cases}


def load():
    raw = gzip.decompress((ART/"development.json.gz").read_bytes())
    need(sha256(raw).hexdigest() == ARCHIVE, "dấu lịch")
    batch = json.loads(raw)
    equal({k:v for k,v in batch.items() if k != "records"},
          dict(n=32, phase="development", disclaimer=NOTICE, unit="nghìn đồng / 14 ngày",
               rules=list(VARIANTS)), "lô")
    records = batch["records"]
    seeds, _ = existing()
    equal(tuple(r["seed"] for r in records), seeds, "thứ tự kỳ")
    return records


def requests(seed, fingerprint):
    allowed, labels = existing()
    need(type(seed) is int and seed in allowed, "phạm vi")
    data, truth = instance(seed)
    need(digest(data, ordered=True) == fingerprint and all(labels[seed, s] == fingerprint for s in SCENES),
         "hồ sơ chung")
    need([data[k] for k in ("visits", "trip_cost", "holding", "penalty")] == [604, 25, 1, 12]
         and data["ids"] == list(range(180)), "cấu hình")
    # Same public P13 generator, a fresh implementation of the three request paths.
    h = np.asarray(data["history"])
    need(h.shape == (180, 42), "lịch sử")
    def observed(length):
        return np.array([sum(x for x in row if x >= 0) / max(1, sum(x >= 0 for x in row))
                         for row in h[:, -length:].tolist()])
    normal = .75*observed(42) + .25*observed(7)
    calendar = np.tile([1., .82, .86, .97, 1.14, 1.24, .74], 2)
    calendar[3] *= 1.45
    rng = deepcopy(truth["rng"])
    day = rng.lognormal(-(.19**2)/2, .19, size=(1, 14))
    local = rng.lognormal(-(.14**2)/2, .14, size=(180, 1))
    rates = normal[:, None] * (calendar/calendar.mean()) * day * local
    base = deepcopy(rng).poisson(rates*100/100)
    shift = rng.poisson(rates*40/100)
    rebound = shift.copy()
    rebound[:, 7:] = rng.poisson(rates[:, 7:]*160/100)
    return data, dict(base=base, shift=shift, reversal=rebound)


def flow(data, demands, visits, policy):
    """Draw the cash ledger one ATM at a time. A booking can have zero delivered bundles."""
    plan = [[0]*14 for _ in data["ids"]]
    counters = [0]*14
    need(isinstance(visits, list) and len(visits) <= data["visits"] and policy in NAMES, "trần chuyến")
    for v in visits:
        need(type(v) is list and len(v) == 3 and all(type(x) is int for x in v), "kiểu chuyến")
        i, t, quantity = v
        need(0 <= i < len(plan) and 0 <= t < 14 and 0 < quantity <= data["capacities"][i]
             and plan[i][t] == 0, "mức nạp hoặc ngày trùng")
        plan[i][t] = quantity
        counters[t] += 1
    losses = [0]*14
    held = [0]*14
    loads = [0]*14
    empty = [0]*14
    paid = [0]*14
    withdrawn = loaded = gap = weak = unused = closing = 0
    local_service = []
    for i, series in enumerate(demands):
        amount = data["initial"][i]
        volume = replenishment = 0
        for t, requested in enumerate(series):
            target = plan[i][t]
            if target:
                if target <= amount:
                    unused += 1
                    empty[t] += 1
                else:
                    replenishment += target-amount
                    loads[t] += target-amount
                    amount = target
            pay = min(requested, amount)
            paid[t] += pay
            amount -= pay
            volume += pay
            losses[t] += requested-pay
            held[t] += amount
            need(0 <= amount <= data["capacities"][i], "sức chứa")
        due = sum(series)
        if due:
            local_service.append(volume/due)
            weak += 10*volume < 9*due
        gap += max(0, data["terminal"][i]-amount)
        need(data["initial"][i]+replenishment == volume+amount, "cân bằng máy")
        closing += amount
        withdrawn += volume
        loaded += replenishment
    request = sum(map(sum, demands))
    shortage = sum(losses)
    need(withdrawn + shortage == request and request > 0, "cân bằng cầu")
    direct = 25*len(visits) + sum(held) + (0 if policy in FIXED else 300)
    charge = direct + 12*shortage
    bottom = sorted(local_service)[:ceil(len(local_service)/10)]
    ledger = dict(trips=len(visits), trips4=sum(counters[:4]), trips7=sum(counters[:7]),
                  demand_bundles=request, shortage_bundles=shortage, served_bundles=withdrawn,
                  lost4=sum(losses[:4]), lost7=sum(losses[:7]), lost7to9=sum(losses[7:10]),
                  below90=weak, worst_decile=fsum(bottom)/len(bottom), fill_rate=withdrawn/request,
                  met=100*withdrawn >= 98*request, holding_k=sum(held), transport_k=25*len(visits),
                  shortage_cost_k=12*shortage, terminal_cost_k=12*gap, revision_k=0 if policy in FIXED else 300,
                  direct_k=direct, operating_k=charge, full_k=charge+12*gap)
    money = dict(initial_k=5000*sum(data["initial"]), loaded_k=5000*loaded,
                 withdrawn_k=5000*withdrawn, closing_k=5000*closing, no_load=unused)
    need(money["initial_k"]+money["loaded_k"] == money["withdrawn_k"]+money["closing_k"], "tiền")
    beginning = [sum(data["initial"]), *held[:-1]]
    daily = [dict(visits=counters[t], empty=empty[t], beginning=beginning[t], added=loads[t],
                  issued=paid[t], missed=losses[t], end=held[t]) for t in range(14)]
    need(all(x["beginning"]+x["added"] == x["issued"]+x["end"] for x in daily), "tồn cuối ngày")
    money["daily"] = daily
    return ledger, money, np.array(plan), sum(held[7:10])


def check_trace(trace, visits, policy):
    if policy in OLD_METHODS:
        need(trace == [], "mốc cũ")
        return
    need(len(trace) == 4, "số mốc")
    capacity = 604
    for event, a, b in zip(trace, (0, 4, 7, 10), (4, 7, 10, 14), strict=True):
        wave = [dict(id=i, day=t, target=y) for i,t,y in visits if a <= t < b]
        need(event["day"] == a and event["committed"] == digest(wave)
             and event["remaining"] == capacity, "nhật ký thực hiện")
        capacity -= len(wave)


def same_prefix(clocks, traces):
    need(all(np.array_equal(x[:, :4], clocks["base"][:, :4]) for x in clocks.values()),
         "mở đầu phụ thuộc kịch bản")
    need(np.array_equal(clocks["shift"][:, :10], clocks["reversal"][:, :10]),
         "thay trước khi quan sát")
    need(traces["shift"][:3] == traces["reversal"][:3] and
         traces["shift"][:1] == traces["base"][:1], "quyết định sớm")


def check_csv(row, card, **fields):
    expected = dict(card, **fields, notice=NOTICE)
    need(row.keys() == expected.keys(), "cột CSV")
    for k, v in expected.items():
        if isinstance(v, float):
            equal(float(row[k]), v, "CSV "+k)
        else:
            need(str(v) == row[k], "CSV "+k)


def period(record, position, export):
    seed = record["seed"]
    data, paths = requests(seed, record["data"])
    equal(record["path_hash"], {k:digest(x.tolist()) for k,x in paths.items()}, "đường cầu")
    raw = {k:v.tolist() for k,v in paths.items()}
    need(record["panels"].keys() == set(NAMES), "chính sách")
    lower = bounds.shared(paths["shift"], paths["reversal"], data["capacities"])
    ledger, balances, details, agenda = {}, {}, {}, {}
    plans, hashes = set(), set()
    for method in NAMES:
        panels = record["panels"][method]
        need(panels.keys() == set(SCENES), "kịch bản")
        stages, clocks = {}, {}
        for scene in SCENES:
            row = panels[scene]
            tag, signature = row["decision_hash"], row["trace"]
            plans.add(tag)
            hashes.add(signature)
            visits = record["schedules"][tag]
            stages[scene] = record["traces"][signature]
            need(digest(visits) == tag and digest(stages[scene]) == signature, "lịch và nhật ký")
            check_trace(stages[scene], visits, method)
            card, money, clocks[scene], idle = flow(data, raw[scene], visits, method)
            if scene == "shift":
                details[method] = dict(quiet_idle=idle, reversal_lost=ledger["reversal", method]["lost7to9"])
                need(idle+details[method]["reversal_lost"] >= lower["inventory_plus_lost"], "cận chung")
            ledger[scene, method], balances[scene, method] = card, money
            full = dict(card, decision_hash=tag, trace=signature)
            equal(row, full, "thẻ")
            check_csv(export[seed,scene,method], full, seed=seed, position=position, scene=scene, method=method)
        same_prefix(clocks, stages)
        agenda[method] = clocks
        if method in VARIANTS:
            locked = agenda["reference"]["base"][:, :4]
            first = clocks["base"][:, :4]
            style = method.split("-")[0]
            if style == "locked":
                need(np.array_equal(locked, first), "cố định")
            if style == "full":
                need(np.array_equal(first, (locked>0)*np.array(data["capacities"])[:, None]), "nạp đầy")
            if style != "joint":
                need(np.count_nonzero(first) <= np.count_nonzero(locked), "số chuyến trước ngày 4")
    need(plans == record["schedules"].keys() and hashes == record["traces"].keys(), "phần dư")
    hindsight = {}
    for scene in SCENES:
        checks = {}
        for style,day in [("free", 0), *((k, 4) for k in OPENINGS), ("menu", 7), ("menu", 10)]:
            block = f"{style}{day}"
            name = "reference" if day == 0 else style+"-72-150"
            fixed = agenda[name][scene][:, :day]
            checks[block] = bounds.certify(data, paths[scene], fixed)
            need(ledger[scene,name]["shortage_bundles"] >= checks[block]["best_lost"], "cận mất")
        hindsight[scene] = checks
    return ledger, balances, dict(seed=seed, common=lower, details=details, hindsight=hindsight)


def avg(values):
    seq = list(values)
    return fsum(seq)/len(seq) if seq else None


def stats(rows):
    sample = {k: avg(r[k] for r in rows) for k in rows[0] if k != "met"}
    sample.update(n=len(rows), successes=sum(r["met"] for r in rows),
                  median_fill=float(median([r["fill_rate"] for r in rows])),
                  worst_fill=min(r["fill_rate"] for r in rows),
                  pooled_fill=sum(r["served_bundles"] for r in rows)/sum(r["demand_bundles"] for r in rows))
    return sample


def changes(first, other):
    n = len(first)
    def net(col):
        return sum(r[col] for r in first) - sum(r[col] for r in other)
    pairs = list(zip(first, other, strict=True))
    reductions = sum(x["operating_k"] < y["operating_k"] for x,y in pairs)
    zero = sum(x["operating_k"] == y["operating_k"] for x,y in pairs)
    avoided = -net("shortage_bundles")
    own_only = sum(x["met"] and not y["met"] for x,y in pairs)
    change = own_only-sum(y["met"] and not x["met"] for x,y in pairs)
    return dict(avoided=avoided/n, below90_delta=net("below90")/n, cheaper=reductions,
                cost_delta_k=net("operating_k")/n, costlier=n-reductions-zero,
                direct_delta_k=net("direct_k")/n, equal=zero, fill_delta_pp=100*net("fill_rate")/n,
                full_delta_k=net("full_k")/n, max_added_fee_k=-net("operating_k")/n, more_met=change,
                opening_avoided=-net("lost4")/n, recovered=own_only, reversed=own_only-change,
                threshold_k_per_bundle=net("direct_k")/avoided if avoided else None,
                relation="above" if avoided > 0 else ("below" if avoided < 0 else "constant"))


def efficient(scores, key):
    costs = sorted(set(s["operating_k"] for s in scores.values()))
    best = -1
    selected = []
    for cost in costs:
        items = {name:s[key] for name,s in scores.items() if s["operating_k"] == cost}
        current = max(items.values())
        if current > best:
            best = current
            selected.extend(sorted(name for name,x in items.items() if x == current))
    return selected


def summarize(rows):
    ledger, _, limits = zip(*rows)
    per_scene = {}
    for scene in SCENES:
        groups = {name:[entry[scene,name] for entry in ledger] for name in NAMES}
        means = {name:stats(values) for name,values in groups.items()}
        against = {name:changes(groups[FOCUS], obs) for name,obs in groups.items() if name != FOCUS}
        hindsight = {}
        for tag in limits[0]["hindsight"][scene]:
            obs = [entry["hindsight"][scene][tag] for entry in limits]
            feasible = [x["least_total_visits"] for x in obs if x["least_total_visits"] is not None]
            hindsight[tag] = dict(at_604=sum(m <= 604 for m in feasible), physical=len(feasible),
                                  mean_lost=avg(x["best_lost"] for x in obs), visits_mean=avg(feasible),
                                  visits_min=min(feasible, default=None), visits_max=max(feasible, default=None))
        per_scene[scene] = dict(means=means, focus_vs=against, hindsight=hindsight,
                                efficient_by_fill=efficient(means, "fill_rate"),
                                efficient_by_pass=efficient(means, "successes"))
    price = {}
    for style in ("locked", "joint", "menu"):
        charges = {}
        for scene in ("shift", "reversal"):
            charges[scene] = avg(v[scene,style+"-72-150"]["operating_k"] - v[scene,style+"-72-0"]["operating_k"]
                                 for v in ledger)
        low, high = charges["shift"], charges["reversal"]
        price[style] = dict(charges, break_even_reversal=low/(low-high) if high != low else None)
    idle = [x["common"]["min_idle_if_met"] for x in limits if x["common"]["physical_ok"]]
    return dict(n=len(rows), scenarios=per_scene, service_price=price,
                quiet_idle={name:avg(x["details"][name]["quiet_idle"] for x in limits) for name in NAMES},
                shared_lower=dict(mean=avg(idle), min=min(idle, default=None), max=max(idle, default=None), n=len(idle)))


def index():
    with (ART/"observations.csv").open(encoding="utf-8", newline="") as source:
        csv_rows = list(csv.DictReader(source))
    lookup = {(int(row["seed"]), row["scene"], row["method"]):row for row in csv_rows}
    allowed = {(seed,scene,name) for seed in existing()[0] for scene in SCENES for name in NAMES}
    need(lookup.keys() == allowed and len(lookup) == len(csv_rows), "cặp CSV")
    return lookup


def check(*, collect=None):
    records = load()
    export = index()
    checks = [period(entry, i, export) for i,entry in enumerate(records, 1)]
    equal(json.loads((ART/"limits.json").read_text(encoding="utf-8")),
          dict(notice=NOTICE, rows=[x[2] for x in checks]), "cận")
    all_stats = summarize(checks)
    actual = json.loads((ART/"summary.json").read_text(encoding="utf-8"))
    equal(actual, dict(notice=NOTICE, focus=FOCUS, comparator=COMPARE, first4=summarize(checks[:4]),
                       rest28=summarize(checks[4:]), all32=all_stats), "tổng hợp")
    summary = {}
    lines = []
    for scene in SCENES:
        details = {}
        for name in (COMPARE, FOCUS):
            balances = [rec[1][scene,name] for rec in checks]
            amounts = {k:sum(row[k] for row in balances) for k in balances[0] if k != "daily"}
            for t in range(14):
                line = {k:sum(row["daily"][t][k] for row in balances) for k in balances[0]["daily"][t]}
                lines.append(dict(scene=scene, method=name, day=t, **line, notice=NOTICE))
            metrics = all_stats["scenarios"][scene]["means"][name]
            details[name] = dict(amounts, achieved=metrics["successes"], cost_mean_k=metrics["operating_k"],
                                 cost_with_terminal_mean_k=metrics["full_k"])
        summary[scene] = details
    if collect is not None:
        collect.extend(lines)
    else:
        with (HERE/"movements.csv").open(encoding="utf-8", newline="") as source:
            tab = list(csv.DictReader(source))
        need(tab == [{k:str(v) for k,v in row.items()} for row in lines], "giao dịch hằng ngày")
    return dict(notice=NOTICE, schedules=len(export), hindsight=8*len(checks)*len(SCENES),
                machine_days=180*14*len(export), payload_sha256=ARCHIVE, across_periods=summary)
