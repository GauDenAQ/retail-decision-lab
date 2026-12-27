"""Read-only replay of RDL-56 from the archived commitments and decisions."""

from collections import Counter
from hashlib import sha256
import gzip
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
import sys

from .cash import (CASES, FUND, METHODS, N, NOTICE, UNIT, account, book, check, draw,
                   legacy, menu, sample, tickets)
from .belief import DEN, LEAVES, SETTINGS, conditional, follow, proxies, replan, schedule

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research/cashback_cycles"
DEV = SRC / "development"
SEEDS = range(5101, 5131)
PIN = {
    "development/manifest.json": "2f3e58befe60e9eaca3c370ce1a1f725e4b2606321d501c96c0e9cff9ee242ad",
    "conditional.json": "545ebe00b1a401ef9e1265e55ae4e646d159b2c8f58967ba5dca3c5e1b8570e3",
    "conditional.py": "975b85ac7a9b1943035455883381167283e4acca8db9324cf0a42bd549f0163a",
    "CONDITIONAL.md": "afb69e08b2d79dfd49315b1d9d03523c81ac60767cae406139a2d615e27cdce4",
    "METHODS.md": "48736d9343f02117661ad368d94abb00996294a0848d3b3f6574d2b1db57b763",
    "README.md": "2adb8232cc658a62413071a26e9ca623a7247a403af1d41c937267d29a362847",
    "verify.py": "b4f9e91497830a2c53936f5006031ef8549ffba8c869f0922e779da077d44b6e",
}


def unique(items):
    result = dict(items)
    check(len(items) == len(result), "duplicate key")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def equal(actual, expected, where, *, approx=False):
    """No tolerance for integer ledger fields. Only summaries and forecasts use floats."""
    if approx and type(expected) is float:
        tol = 1e-12 if where.endswith(".loss_probability") else 1e-5
        check(type(actual) in (int, float) and isfinite(actual)
              and abs(expected-actual) <= tol, where)
        return
    check(type(actual) is type(expected), where + " type")
    if type(expected) is dict:
        check(actual.keys() == expected.keys(), where + " keys")
        for k, v in expected.items():
            equal(actual[k], v, where+"."+str(k), approx=approx)
    elif type(expected) is list:
        check(len(actual) == len(expected), where + " length")
        for i, v in enumerate(expected):
            equal(actual[i], v, where+"."+str(i), approx=approx)
    else:
        check(actual == expected, where)


def versions():
    def pin(path, expected):
        data = path.read_bytes()
        if path.suffix != ".gz":
            data = data.replace(b"\r\n", b"\n")
        check(sha256(data).hexdigest() == expected, "version " + path.name)
    for name, expected in PIN.items():
        pin(SRC/name, expected)
    files = decode((DEV/"manifest.json").read_bytes())["files"]
    for name, expected in files.items():
        pin(DEV/name, expected)
    for name, expected in decode((DEV/"setup.json").read_bytes())["sources"].items():
        pin(ROOT/name, expected)
    return files["records.jsonl.gz"]


def limits(tree, rules):
    for h in LEAVES:
        remaining = FUND
        for a in schedule(tree, h):
            check(type(a) is int and 0 <= a < len(rules), "action")
            remaining -= N * rules[a][2]
            check(remaining >= 0, "overspend " + h)


def inspect(record, seed, case, fingerprint, anchors, rules, trees, draws, packs):
    z, signals = follow(draws, case)
    prefix = f"{seed}.{case}"
    terms = list(map(list, rules))
    # Replay the archived decisions rather than pricing a replacement solution.
    fields = dict(disclaimer=NOTICE, seed=seed, scenario=case, n=N, unit=UNIT, budget_vnd=FUND,
                  input_hash=fingerprint, anchors={k:list(a) for k,a in anchors.items()},
                  menu=terms, signals=signals, policies=trees)
    for key, value in fields.items():
        equal(record[key], value, prefix+"."+key)
    check(set(record) == set(fields) | {"methods", "statements", "recoveries", "decisions",
                                        "policy_hashes", "explanation"}, "record shape")
    check(type(record["explanation"]) is str and record["explanation"].strip(), "description")
    for field in ("methods", "statements", "recoveries", "decisions", "policy_hashes"):
        check(type(record[field]) is dict and set(record[field]) == set(METHODS), field)
    path = [packs[t][state] for t, state in enumerate(z)]
    stats, forbidden = {}, {}
    for k in METHODS:
        tag = prefix+"."+k
        tree = record["policies"][k]
        limits(tree, rules)
        equal(record["policy_hashes"][k], digest([fingerprint, k, terms, tree]), tag+".hash")
        ids = record["decisions"][k]
        equal(ids, list(schedule(tree, signals)), tag+".history")
        terms_used = [rules[j] for j in ids]
        summary, rows, postings = book(path, terms_used)
        equal(record["statements"][k], rows, tag+".cycles")
        equal(record["recoveries"][k], postings, tag+".recovery")
        equal(record["methods"][k], summary, tag+".totals")
        stats[k] = summary
        if k in ("candidate", "threshold"):
            forbidden[k] = sum(int(account(t, a)[0].sum()) for t, a in zip(path, terms_used))
    return dict(input_hash=fingerprint, methods=stats, states=z, signals=signals, no_pull=forbidden,
                selected=[terms[j] for j in record["decisions"]["candidate"]],
                state_repeat=sum(x == y for x, y in zip(z, z[1:])),
                signal_errors=sum(x != y for x, y in zip(z, signals)))


def group(seed, archive):
    inputs, cards, hidden = sample(seed)
    anchors, old = legacy(inputs, cards, hidden)
    rules = menu(anchors)
    trees, predicted = replan(cards, rules, anchors)
    alternate, prices = replan(cards, rules, anchors, exact=True)
    equal(alternate, trees, f"{seed}.radical_inverse_trees")
    equal(prices, predicted, f"{seed}.radical_inverse_forecasts")
    u, rounds = draw(hidden)
    packs = [[tickets(cards, noise, z) for z in range(3)] for noise in rounds]
    cases = {}
    for case in CASES:
        raw = archive.readline()
        r = decode(raw)
        row = inspect(r, seed, case, digest(inputs), anchors, rules, trees, u, packs)
        row["record_sha256"] = sha256(raw).hexdigest()
        cases[case] = row
    integral = conditional(packs, rules, r["policies"])
    extra = integral.pop("reversal_exact")
    # Direct check on all three nonzero paths, independently of the weight matrix.
    for k in ("candidate", "reference"):
        expected = 0
        for path, probability in (((0,1,0,1),5), ((1,0,1,0),3), ((2,0,1,0),2)):
            chosen = schedule(trees[k], path)
            booked, _, _ = book([packs[t][z] for t,z in enumerate(path)], [rules[i] for i in chosen])
            expected += probability*booked["score"]
        check(expected*(DEN//10) == extra[k]["score_num"], "exact signal paths")
    return (dict(seed=seed, legacy=old, predicted=predicted, cases=cases),
            dict(seed=seed, cases=integral), extra)


def avg(xs):
    values = list(xs)
    return fsum(values)/len(values)


def contrast(d):
    check(len(d) == 30, "pair count")
    m = avg(d)
    sd = sqrt(fsum((x-m)**2 for x in d)/29)
    half = 2.045229642132703*sd/sqrt(30)
    ordered = sorted(d)
    return dict(mean=m, sd=sd, median=avg(ordered[14:16]),
                p10=(ordered[2]+9*ordered[3])/10, minimum=min(d), maximum=max(d),
                ci95=[m-half, m+half] if sd else None, worst_seed=5101+d.index(min(d)),
                best_seed=5101+d.index(max(d)), wins=sum(x>0 for x in d),
                losses=sum(x<0 for x in d), ties=sum(x==0 for x in d))


def full_summary(entries):
    old = [row["legacy"] for row in entries]
    one = dict(matches=sum(row["v1"] == row["reference"] for row in old),
               rules=dict(Counter(str(row["v1"]["rule"]) for row in old)))
    for name in ("baseline", "reference", "v1", "same", "best_positive"):
        data = [item[name] for item in old]
        one[name] = {k: avg(row[k] for row in data) for k in data[0] if k != "rule"}
        if name in ("same", "best_positive"):
            one[name].update(n=len(data), rules=dict(Counter(str(row["rule"]) for row in data)))
    report = dict(n=N, seeds=30, disclaimer=NOTICE, unit=UNIT, v1_single=one,
                  predicted={k: avg(row["predicted"][k] for row in entries) for k in METHODS})
    for c in CASES:
        rows = [e["cases"][c] for e in entries]
        metrics, versus, timing = {}, {}, {}
        for k in METHODS:
            values = [r["methods"][k] for r in rows]
            means = {key: avg(v[key] for v in values) for key in values[0]}
            losses = [v for v in values if v["profit_vnd"] < 0]
            means.update(losses=len(losses),
                         loss_after_positive=sum(v["interim_profit_vnd"] > 0 for v in losses),
                         skip_count=120-sum(v["active_cycles"] for v in values))
            metrics[k] = means
            if k != "candidate":
                versus[k] = contrast([row["methods"]["candidate"]["profit_vnd"]-v["profit_vnd"]
                                      for row,v in zip(rows, values)])
            if k in ("candidate", "threshold"):
                timing[k] = contrast([v["profit_vnd"]-row["no_pull"][k]
                                      for row,v in zip(rows, values)])
        report[c] = dict(mean_metrics=metrics, candidate_minus=versus,
                         state_repeat=sum(r["state_repeat"] for r in rows),
                         signal_errors=sum(r["signal_errors"] for r in rows),
                         with_minus_without_pull=timing,
                         chosen_rules=dict(Counter(str(a) for row in rows for a in row["selected"])))
    return report


def integrated(data):
    means, vs = {}, {}
    for k in METHODS:
        means[k] = dict(score_vnd=sum(r[k]["score_num"] for r in data)/(30*DEN),
                        loss_probability=sum(r[k]["loss_num"] for r in data)/(30*DEN))
        if k != "candidate":
            vs[k] = contrast([(r["candidate"]["score_num"]-r[k]["score_num"])/DEN for r in data])
    return dict(means=means, candidate_minus=vs)


def review():
    source_hash = versions()
    pairs, groups, extra = [], [], []
    with gzip.open(DEV/"records.jsonl.gz", "rb") as f:
        for seed in SEEDS:
            row, integral, stress = group(seed, f)
            pairs.append(row)
            groups.append(integral)
            extra.append(stress)
        check(not f.read(1), "unexpected record")
    equal(decode((DEV/"pairs.json").read_bytes()), dict(entries=pairs, disclaimer=NOTICE),
          "pairs", approx=True)
    summary = full_summary(pairs)
    equal(decode((DEV/"summary.json").read_bytes()), summary, "summary", approx=True)
    results = {case: integrated([row["cases"][case] for row in groups]) for case in SETTINGS}
    expected = dict(input_hash=source_hash, unit=UNIT, disclaimer=NOTICE,
                    groups=groups, denominator=DEN, results=results)
    equal(decode((SRC/"conditional.json").read_bytes()), expected, "conditional", approx=True)
    check(versions() == source_hash, "source changed")
    stress = integrated(extra)
    delta = contrast([(x["candidate"]["score_num"]-g["cases"]["reversal"]["candidate"]["score_num"])
                      / DEN for x, g in zip(extra, groups)])
    drift = sum(int((a != b).sum()) for x,y in zip(proxies(), proxies(True))
                for a,b in zip(x,y))
    return dict(disclaimer=NOTICE, verified=True, records=120, ledgers=1080, statements=4320,
                unit=UNIT, v1=summary["v1_single"], predicted=summary["predicted"],
                proxy_different_coordinates=drift, exact_same_trees_and_forecasts=True,
                main={c: summary[c]["candidate_minus"]["reference"] for c in CASES},
                simple_shift=summary["shift"]["candidate_minus"]["simple"],
                integrated_vs_reference={k:v["candidate_minus"]["reference"]["mean"]
                                         for k,v in results.items()},
                reversal_exact_vs_reference=stress["candidate_minus"]["reference"],
                reversal_exact_minus_noisy=delta,
                negative_seeds=[e["seed"] for e in pairs if e["cases"]["base"]["methods"]
                                ["candidate"]["score"] < e["cases"]["base"]["methods"]["reference"]["score"]])


def main():
    try:
        print(json.dumps(review(), ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ArithmeticError, ValueError, TypeError, LookupError, EOFError) as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, issue=str(exc)), ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
