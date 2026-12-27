"""Pure standard-library test of the exported decision curves and summaries."""
from bisect import bisect_right
from collections import Counter
import csv
from fractions import Fraction as F
from itertools import combinations
import json
from statistics import mean

from quality.shift_review import DEV, SCENES, identical, require

from . import DELAYS, FEES, HERE, LAWS, NOTICE, ORDER, PROTOCOL_SHA256, RULES, UNIT


def inputs(case, index):
    expected, booked, actual = {}, {}, {}
    for k in ORDER:
        for m in LAWS:
            r = case["plans"][k][m]
            n = F(r["bad"][index])
            require(n == F(r["cancelled"]) + F(r["delayed"][index]), "cancellations")
            require(0 <= n <= case["cohort"], "bad count domain")
            expected[k,m] = F(r["score"])
            booked[k,m] = n
        realized = case["realized"][k]
        actual[k] = realized["score"], realized["bad"][index]
        require(actual[k][1] == realized["cancelled"] + realized["delayed"][index], "bad ledger")
    return expected, booked, actual


def lines(scores, counts, rule):
    pairs = {}
    for k in ORDER:
        for law in (LAWS if rule == "R" else (rule,)):
            intercept = scores[k,law]
            slope = -counts[k,law]
            if rule == "R":
                intercept -= scores["reference",law]
                slope += counts["reference",law]
            pairs[k,law] = (intercept, slope)
    return pairs


def check_curve(scores, counts, rule, published):
    """Visit every pairwise intersection even if absent from the compressed envelope."""
    pieces = lines(scores, counts, rule)
    event = {F(0)}
    for (a,b), (c,d) in combinations(pieces.values(), 2):
        if d != b and (a-c)/(d-b) > 0:
            event.add((a-c)/(d-b))
    boundaries = [F(r["at"]) for r in published]
    require(boundaries == sorted(set(boundaries)) and boundaries[0] == 0 and
            set(boundaries) <= event, "invalid switch")
    knots = sorted(event)
    trials = [*knots, *((a+b)/2 for a,b in zip(knots, knots[1:])), knots[-1]+1]
    result = []
    for fee in [*FEES, *trials]:
        lower = {}
        for (k,m), (a,b) in pieces.items():
            v = a + b*fee
            if k not in lower or v < lower[k][0]:
                lower[k] = (v,m)
        best = max(v for v,m in lower.values())
        tied = [k for k in ORDER if lower[k][0] == best]
        index = bisect_right(boundaries,fee)-1
        pointer = published[index]
        if boundaries[index] == fee:
            out = pointer["point"], pointer["tied"], pointer["active"]
        else:
            out = pointer["after"], pointer["after_tied"], pointer["after_active"]
        require(out == (tied[0], tied, lower[tied[0]][1]), "wrong winner or tie at a fee")
        if rule == "R":
            require(best >= 0, "reference dominance")
        result.append(tied[0])
    return result[:len(FEES)], len(trials)


def verify_rows(cases):
    checks = switches = 0
    for (seed, scene), case in cases.items():
        if scene == "cluster":
            other = cases[seed,"slowdown"]
            for k in ("visible_hash","plans","expected_locked","cohort","rules"):
                identical(case[k],other[k],"signals differ")
        for idx in range(len(DELAYS)):
            scores, counts, _ = inputs(case,idx)
            for rule, table in case["rules"].items():
                data = table["segments"][idx]
                selected, probes = check_curve(scores, counts, rule, data)
                identical(selected, table["selected"][idx], "fee grid")
                checks += probes
                switches += len(data)
    return switches, checks


def aggregate(cases, row, samples):
    rule, delay, fee = row["policy"], int(row["delay"]), int(row["fee"])
    scene = row["scenario"]
    i, j = DELAYS.index(delay), FEES.index(fee)
    law = "C" if scene == "cluster" else "I"
    results, chosen = [], Counter()
    for seed in DEV:
        obj = cases[seed,scene]
        name = obj["rules"][rule]["selected"][i][j] if rule in RULES else rule
        chosen[name] += 1
        score, bad, raw = samples[seed,scene,i]
        expected = {(label,m):v - fee*bad[label,m] for (label,m),v in score.items()}
        gains = {k:v - fee*n for k,(v,n) in raw.items()}
        best = max(expected[x,law] for x in ORDER)
        performance = gains[name]
        increase = expected[name,law] - expected["reference",law]
        conservative = min(expected[name,s] - expected["reference",s] for s in LAWS)
        money = raw[name][0] - raw["reference"][0]
        extra = raw[name][1] - raw["reference"][1]
        require(conservative >= 0 or rule != "R","negative guaranteed gain")
        results.append(dict(
            expected_score=score[name,law], expected_bad=bad[name,law],
            expected_utility=expected[name,law], expected_gain=increase,
            expected_worst_gain=conservative,
            expected_score_change=score[name,law]-score["reference",law],
            expected_bad_change=bad[name,law]-bad["reference",law],
            score=raw[name][0], bad=raw[name][1], utility=performance,
            gain=money-fee*extra, score_change=money, bad_change=extra,
            model_gap=best-expected[name,law], path_gap=max(gains.values())-performance,
            model_upper=best, path_upper=max(gains.values())))
    values = [q["gain"] for q in results]
    expected = {k:round(float(mean(q[k] for q in results)),6) for k in results[0]}
    expected.update(dict(n=len(DEV), wins=sum(v>0 for v in values), losses=sum(v<0 for v in values),
                         low=min(values), high=max(values), ties=values.count(0),
                         worst_seed=DEV[values.index(min(values))], unit=UNIT, notice=NOTICE,
                         expected_negative=sum(q["expected_gain"]<0 for q in results),
                         negative_in_some_model=sum(q["expected_worst_gain"]<0 for q in results),
                         money_wins_more_bad=sum(q["score_change"]>0 and q["bad_change"]>0 for q in results)))
    expected.update({"pick_"+k:chosen[k] for k in ORDER})
    expected.update(scenario=scene,policy=rule,fee=fee,delay=delay)
    identical(row, {k:str(v) for k,v in expected.items()}, "summary row")


def verify():
    obj = json.loads((HERE/"cases.json").read_bytes())
    require(obj["notice"]==NOTICE and obj["unit"]==UNIT and obj["version"]=="appointment-cost/1"
            and obj["protocol_sha256"]==PROTOCOL_SHA256, "wrong version")
    for key, values in (("delays",DELAYS),("fees",FEES),("laws",LAWS),("methods",ORDER),("rules",RULES)):
        identical(obj[key],list(values),key)
    cases = {(r["seed"],r["scenario"]):r for r in obj["cases"]}
    require(len(cases)==len(obj["cases"]) and set(cases)=={(a,b) for a in DEV for b in SCENES},
            "missing or duplicate case")
    n, trials = verify_rows(cases)
    samples = {(s,k,i):inputs(r,i) for (s,k),r in cases.items() for i in range(len(DELAYS))}
    with (HERE/"summary.csv").open(encoding="utf8",newline="") as stream:
        rows = list(csv.DictReader(stream))
    seen = {(r["scenario"],int(r["delay"]),int(r["fee"]),r["policy"]) for r in rows}
    grid = {(k,h,c,p) for k in SCENES for h in DELAYS for c in FEES for p in (*RULES,*ORDER)}
    require(len(rows)==len(seen) and grid==seen, "summary missing or duplicate")
    for row in rows:
        aggregate(cases,row,samples)
    return dict(notice=NOTICE, cases=len(cases), markers=n, probes=trials, rows=len(rows))


if __name__=="__main__":
    print(json.dumps(verify(), ensure_ascii=False))

