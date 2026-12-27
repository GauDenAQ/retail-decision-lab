"""Build, seal and score the public development experiment. Run from repository root."""
import argparse
import csv
import json
from pathlib import Path
import statistics as stat
import time

import numpy as np
from scipy.stats import binom, t

from research.menu_option.market import learn, generate, nominal_only
from . import CASES, GRID, METHODS, NOTICE, PROTOCOL_LF, SCENES, TEST, TRAIN
from .sources import SOURCES, hashes
from .policy import OVERHEAD, TERMS, choose

HERE = Path(__file__).resolve().parent
FILES = ("decisions.json", "scores.csv", "summary.json", "sources.json")


def store(name, data):
    with (HERE/name).open("x", encoding="utf8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        file.write('\n')


def seal():
    history = tuple(generate(i) for i in TRAIN)
    records = []
    for seed in TEST:
        known = nominal_only(seed)
        decision = choose(learn(known, history), known.nominal.values)
        records.append(dict(seed=seed, **decision))
    return dict(notice=NOTICE, protocol=PROTOCOL_LF, train=TRAIN, records=records)


def masses(component, p, signal):
    m, b = component["m"], component["probes"]
    k = binom.pmf(np.arange(m+1), m, p)
    j = binom.pmf(np.arange(b+1), b, signal)
    actions = np.empty((b+1, m+1), dtype=int)
    for i, row in enumerate(component["rows"]):
        for a, z, code in row:
            actions[i, a:z+1] = code
    return np.bincount(actions.ravel(), weights=np.outer(j,k).ravel(), minlength=1873)


def evaluate(parts, truth, case):
    q = CASES[case]
    signal = (q+1)/2 if case == 'false_positive' else q
    money = q*truth.values if case == 'variable' else q*(truth.values+OVERHEAD)-OVERHEAD
    total = np.zeros(4)
    for part in parts:
        cost_n = part["m"]+part["probes"]
        freq = masses(part, truth.paid, signal)
        if abs(sum(freq)-1)>1e-10:
            raise ArithmeticError("Invalid probability")
        fee = TERMS.fee(cost_n)
        net = TERMS.factor(cost_n)*money-fee
        total += part['share']*np.array([freq@net, freq[1:].sum(), freq@(net<0), fee])
    best = float(money.max())
    return dict(q=q, p=truth.paid, score=total[0], opened=total[1], loss=total[2],
                fee=total[3], ceiling=best, gap=best-total[0])


def score(decisions):
    for item in decisions["records"]:
        hidden = generate(item["seed"]).outcomes
        for scene, truth in zip(SCENES, hidden):
            for case in CASES:
                for key in METHODS:
                    metrics = evaluate(item["plans"][key], truth, case)
                    yield dict(seed=item["seed"], scene=scene, case=case, method=key,
                               **{k:round(float(v),11) for k,v in metrics.items()}, notice=NOTICE)


def stats(a):
    mu, sd = stat.fmean(a), stat.stdev(a)
    half = float(t.ppf(.975, len(a)-1))*sd/len(a)**.5
    return dict(mean=mu, sd=sd, median=stat.median(a), low=mu-half, high=mu+half,
                worst=min(a), worst_seed=TEST[a.index(min(a))],
                wins=sum(x>1e-8 for x in a), ties=sum(abs(x)<=1e-8 for x in a),
                losses=sum(x < -1e-8 for x in a))


def summarize(rows):
    db = {(r['seed'],r['scene'],r['case'],r['method']):r for r in rows}
    def get(i,c,d,f):
        return stat.fmean(db[i,s,c,d][f] for s in SCENES)
    grid = [str(q) for q in GRID]
    avg = {c:{d:{f:stat.fmean(get(i,c,d,f) for i in TEST)
                 for f in ('score','opened','loss','fee','ceiling','gap')} for d in METHODS}
           for c in CASES}
    risk = {d:[max(get(i,c,d,'gap') for c in grid) for i in TEST] for d in METHODS}
    for d in METHODS[:9]:
        for i,maximum in zip(TEST,risk[d]):
            ends = max(get(i,c,d,'gap') for c in (grid[0],grid[-1]))
            if abs(maximum-ends)>1e-7:
                raise ArithmeticError("Unexpected interior regret peak")
    def delta(a,b):
        return stats([x-y for x,y in zip(risk[a],risk[b])])
    base = avg["1.0"]["option"]["score"]
    bottom = avg["0.25"]["option"]["score"]
    return dict(notice=NOTICE, unit="nghìn đồng / 1.000 hồ sơ / 12 tháng",
                protocol=PROTOCOL_LF, cases=avg, grid_risk_by_seed=risk,
                primary=delta('option','robust'), mid=delta('mid','robust'),
                pure=delta('pure','robust'), probe=delta('blind120','probe'),
                price=stats([get(i,"1.0","robust","score")-get(i,"1.0","option","score") for i in TEST]),
                option_break_even=1-.75*base/(base-bottom))


def build():
    if any((HERE/name).exists() for name in FILES):
        raise FileExistsError("Build only once in a fresh source-only copy. Use --check.")
    source = hashes()
    if source[SOURCES[0]] != PROTOCOL_LF:
        raise ValueError("Protocol changed")
    store(FILES[0], seal())
    decisions = json.loads((HERE/FILES[0]).read_bytes())
    rows = list(score(decisions))
    with (HERE/FILES[1]).open('x', encoding='utf8',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    store(FILES[2], summarize(rows))
    if hashes() != source:
        raise ValueError("Source changed while running")
    store(FILES[3], dict(notice=NOTICE, sha256_lf=source))


def main():
    if not __debug__:
        raise RuntimeError("Do not disable checks")
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--build', action='store_true')
    group.add_argument('--check', action='store_true')
    group.add_argument('--show', action='store_true')
    args = parser.parse_args()
    start = time.perf_counter()
    if args.build:
        build()
    if args.show:
        print((HERE/'summary.json').read_text(encoding='utf8'))
        return
    from .audit import verify
    report = verify()
    print(json.dumps({**report, 'seconds':round(time.perf_counter()-start,3)},ensure_ascii=False))


if __name__ == '__main__':
    main()
