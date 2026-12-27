"""Recompute the public tables and decompose operating changes by actual day."""
import csv
from collections import Counter
import json
from statistics import fmean

from . import (CONTROL, NEW, FOCUS, COMPARE, FACTOR, NOTICE, PATHS, SOURCE, TIMES, require)
from .audit import PIN, equal

NAMES = (*CONTROL, *NEW)


def same(left, right, path="summary"):
    # statistics.mean can return an integer for exactly integral averages.
    if type(right) in (float, int):
        require(type(left) in (float, int) and abs(left-right) <= 2e-10, path)
    elif type(right) is dict:
        require(type(left) is dict and left.keys() == right.keys(), path+" keys")
        for k, v in right.items():
            same(left[k], v, path+"."+k)
    else:
        equal(left, right, path)


def check_csv(cases, archive):
    with (SOURCE/"observations.csv").open(encoding="utf8", newline="") as handle:
        rows = csv.DictReader(handle, strict=True)
        require(len(set(rows.fieldnames)) == len(rows.fieldnames), "duplicate header")
        for i, (cards, raw) in enumerate(zip(cases, archive, strict=True), 1):
            for scene in PATHS:
                for name in NAMES:
                    row = next(rows, None)
                    card = cards[name, scene]
                    original = raw["panels"][name][scene]
                    expected = {k:v for k,v in card.items() if k != "daily"}
                    expected.update(position=i, seed=raw["seed"], scene=scene, method=name, notice=NOTICE,
                                    initial_empty=sum(card["daily"]["empty"][:4]),
                                    stock_after_day3=card["daily"]["closing"][3],
                                    decision_hash=original["decision_hash"], trace=original["trace"])
                    require(row and row.keys() == expected.keys(), "missing CSV row or field")
                    for k, value in expected.items():
                        ok = abs(float(row[k])-value) < 2e-11 if type(value) is float else str(value) == row[k]
                        require(ok, f"CSV {i}/{scene}/{name}/{k}")
        require(next(rows, None) is None, "extra CSV rows")


def stats(rows):
    metrics = {k:fmean(row[k] for row in rows) for k in rows[0] if k not in ("met", "daily")}
    counts = Counter()
    for r in rows:
        counts.update(dict(met=r["met"], trips=r["trips"], empty=r["empty_trips"],
                           start=sum(r["daily"]["empty"][:4]), stock=r["daily"]["closing"][3],
                           served=r["served_bundles"], demand=r["demand_bundles"]))
    return dict(metrics=metrics, n=len(rows), attained=counts["met"],
                least_fill=min(r["fill_rate"] for r in rows), pooled_fill=counts["served"]/counts["demand"],
                least_local=min(r["worst_machine"] for r in rows),
                worst_local_lost=max(r["max_machine_lost"] for r in rows),
                total_empty=counts["empty"], total_visits=counts["trips"],
                empty_fraction=counts["empty"]/counts["trips"], initial_empty=counts["start"],
                stock_after_day3=counts["stock"]/len(rows))


def frontier(groups, key):
    best = -1
    output = []
    by_price = {}
    for name, row in groups.items():
        value = row["attained"] if key == "attained" else row["metrics"][key]
        by_price.setdefault(row["metrics"]["operating_k"], []).append((value, name))
    for _, points in sorted(by_price.items()):
        top = max(p[0] for p in points)
        if top > best:
            output.extend(sorted(name for v, name in points if v == top))
            best = top
    return output


def tables(cases, archive):
    scenarios = {}
    for scene in PATHS:
        groups = {n:[case[n, scene] for case in cases] for n in NAMES}
        scores = {n:stats(v) for n, v in groups.items()}

        def change(a, b):
            new, old = scores[a], scores[b]
            diff = {k:v - old["metrics"][k] for k, v in new["metrics"].items()}
            paired = list(zip(groups[a], groups[b], strict=True))
            def better(k):
                return sum(x[k] < y[k] for x, y in paired)
            offset = new["attained"]-old["attained"]
            both = sum(x["met"] and y["met"] for x, y in paired)
            return dict(delta=diff, regained=new["attained"]-both, flipped=old["attained"]-both,
                        net_pass=offset, cheaper=better("operating_k"), fewer_lost=better("shortage_bundles"))
        a, b, c, d = FACTOR
        effects = dict(both=change(d,a), carry_given_single=change(c,a), carry_given_shared=change(d,b),
                       share_without_carry=change(b,a), share_with_carry=change(d,c))
        high, low = effects["share_with_carry"], effects["share_without_carry"]
        effects["interaction"] = dict(delta={k:v-low["delta"][k] for k,v in high["delta"].items()},
                                      net_pass=high["net_pass"]-low["net_pass"])
        diagnostics = {}
        logs = [r["traces"][r["panels"][FOCUS][scene]["trace"]] for r in archive]
        for day, marks in zip(TIMES[:-1], zip(*logs, strict=True), strict=True):
            diagnostics[str(day)] = dict(modes=dict(Counter(m["group"] for m in marks)),
                mean_quota=fmean(m["quota"] for m in marks), mean_shadow=fmean(m["shadow"] for m in marks),
                strict_sweep_gain=sum(m["before_micro_k"] > m["projected_micro_k"] for m in marks))
        scenarios[scene] = dict(scores=scores, diagnostics=diagnostics, factorial=effects,
              efficient_by_pass=frontier(scores, "attained"), efficient_by_fill=frontier(scores, "fill_rate"),
              contrasts={n:change(FOCUS,n) for n in NAMES if n != FOCUS})
    order = {}
    for name in NAMES:
        items = [scenarios[s]["scores"][name] for s in PATHS]
        order[name] = dict(min_pass=min(x["attained"] for x in items[:2]),
                           service=fmean(x["metrics"]["fill_rate"] for x in items[:2]),
                           charge_k=fmean(x["metrics"]["operating_k"] for x in items),
                           empty=sum(x["total_empty"] for x in items))
    rank = sorted(order, key=lambda n:(-order[n]["min_pass"], -order[n]["service"],
                                      order[n]["charge_k"], order[n]["empty"], n))
    return dict(n=len(cases), scenes=scenarios, ordering=order, ranking=rank)


def check_public(cases, archive):
    check_csv(cases, archive)
    expected = dict(notice=NOTICE, unit="nghìn đồng / 14 ngày", phase="development",
                    primary=FOCUS, paired=COMPARE, source_sha256=PIN, first4=tables(cases[:4], archive[:4]),
                    rest28=tables(cases[4:], archive[4:]), all32=tables(cases, archive))
    same(json.loads((SOURCE/"summary.json").read_bytes()), expected)
    return expected


def diagnostic(cases, report):
    lines = []
    output = {}
    for scene in PATHS:
        focus = [row[FOCUS, scene] for row in cases]
        old = [row[COMPARE, scene] for row in cases]
        pairs = list(zip(focus, old, strict=True))
        def diff(k):
            return sum(x[k]-y[k] for x, y in pairs)
        def day_delta(t, k):
            return sum(x["daily"][k][t]-y["daily"][k][t] for x, y in pairs)
        balance = 0
        direct = net = 0
        for t in range(14):
            delta = {k:day_delta(t, k) for k in focus[0]["daily"]}
            require(balance == delta["opening"] and
                    balance + delta["loaded"] - delta["served"] == delta["closing"] and
                    delta["served"] == -delta["lost"], "daily flow contrast")
            balance = delta["closing"]
            transport = 25*delta["visits"]
            lack = 12*delta["lost"]
            terminal = diff("terminal_cost_k") if t == 13 else 0
            op = transport + lack + balance  # both policies pay the same three update fees
            direct += op
            net += op+terminal
            lines.append(dict(scene=scene, day=t, new=FOCUS, comparator=COMPARE, n=len(cases),
                **delta, transport_k=transport, shortage_k=lack, revision_k=0, holding_k=balance,
                operating_k=op, terminal_k=terminal, full_k=op+terminal,
                cumulative_operating_k=direct, cumulative_full_k=net, notice=NOTICE))
        require(direct == diff("operating_k") and net == diff("full_k"), "fee aggregation")
        both = report["all32"]["scenes"][scene]["factorial"]["both"]
        output[scene] = dict(passed=sum(x["met"] for x in focus), prior_passed=sum(x["met"] for x in old),
                gained=both["regained"], lost=both["flipped"],
                lost_bundles_delta=diff("shortage_bundles"), cost_delta_k=direct,
                terminal_adjusted_delta_k=net, empty_delta=diff("empty_trips"),
                count_better_service_higher_cost=sum(
                    x["shortage_bundles"] < y["shortage_bundles"] and x["operating_k"] > y["operating_k"]
                    for x, y in pairs),
                pass_with_weak_machines=sum(x["met"] and x["below90"] > 0 for x in focus),
                pass_with_repeated_shortages=sum(x["met"] and x["machines_short3"] > 0 for x in focus),
                minimum_machine_on_pass=min((x["worst_machine"] for x in focus if x["met"]), default=None))
    top = report["all32"]["ranking"][0]
    cleared = [name for name in NAMES if all(report["all32"]["scenes"][scene]["scores"][name][
        "attained"] >= 29 for scene in PATHS)]
    result = dict(notice=NOTICE, archive_sha256=PIN, periods=len(cases), methods=len(NAMES),
                  schedules=len(cases)*len(NAMES)*3, method=FOCUS, comparator=COMPARE,
                  top=top, at_least_29_everywhere=cleared, panel_totals=output)
    return lines, result


def compare_files(lines, results):
    from . import HERE
    with (HERE/"days.csv").open("r", newline="", encoding="utf8") as stream:
        require(list(csv.DictReader(stream)) == [{k:str(v) for k, v in r.items()} for r in lines],
                "daily contrasts file")
    equal(json.loads((HERE/"findings.json").read_bytes()), results, "findings")
