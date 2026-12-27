"""Post-decision integration over latent states and signals only. No planning calls."""

from collections import defaultdict
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import mean
import sys

import lab
import numpy as np

from .ledger import prepare, transact
from .spec import CASES, DISCLAIMER, METHODS, UNIT, Rule, digest, instance, observed, path
from .study import SEEDS, check, effect

HERE = Path(__file__).resolve().parent
SAVED = HERE / "development"
DEN = 10 * 100**3 * 40**3
SETTINGS = (*CASES, "uninformative", "accurate")
P = (5,3,2)
G = tuple(product(range(3), repeat=3))
Z = tuple(product(range(3), repeat=4))


def weight(case, states, signals):
    mass = P[states[0]]
    for i, j in zip(states, states[1:]):
        if case == "shift":
            mass *= 100*int(j==2)
        elif case == "reversal":
            mass *= 100*int(j==int(i==0))
        elif case == "iid":
            mass *= 10*P[j]
        else:
            mass *= 70*int(i==j) + 3*P[j]
    for i, j in zip(states, signals):
        if case == "accurate":
            mass *= 40*int(i==j)
        elif case == "uninformative":
            mass *= 4*P[j]
        else:
            mass *= 30*int(i==j) + P[j]
    return mass


def decisions(tree, s):
    history = "".join(map(str,s))
    return tuple(tree[history[:t]] for t in range(4))


def scores(seed, rules, policies):
    """Period pairs share carry only inside each pair. All cards share the same regime."""
    data, truth = instance(seed)
    draws = path(truth, "base").noise
    samples = [[prepare(data,z,tape) for z in range(3)] for tape in draws]
    seq = {(s,k): decisions(policies[k],s) for s in G for k in METHODS}
    schedules = set(seq.values())
    beginnings, ends = {}, {}

    def block(t, z, a, y, b):
        first, both = (t,z,a), (t,z,a,y,b)
        if both not in ends:
            if first not in beginnings:
                tape = samples[t][z]
                initial = np.zeros_like(tape.bill, dtype=bool)
                v, moved = transact(tape, rules[a], initial, True)
                beginnings[first] = int(v.sum()), moved
            v, moved = beginnings[first]
            w, next_carry = transact(samples[t+1][y], rules[b], moved, False)
            check(not next_carry.any(), "unsettled timing")
            ends[both] = v + int(w.sum())
        return ends[both]

    payoff = {}
    for z,y,x,w in Z:
        for a,b,c,d in schedules:
            payoff[(z,y,x,w),(a,b,c,d)] = block(0,z,a,y,b) + block(2,x,c,w,d)
    return seq, payoff


def analyze(records):
    reference = records["base"]
    seed = reference["seed"]
    policies = reference["policies"]
    rules = [Rule(*a) for a in reference["menu"]]
    seq, payoff = scores(seed, rules, policies)
    for key, r in records.items():
        d, truth = instance(seed)
        check(r["input_hash"] == digest(observed(d)) and r["policies"] == policies
              and r["menu"] == reference["menu"], "changed inputs or decisions")
        actual = path(truth,key)
        for method in METHODS:
            choice = seq[tuple(actual.signals[:3]), method]
            check(list(choice) == r["decisions"][method]
                  and payoff[tuple(actual.states), choice] == r["methods"][method]["score"],
                  "conditional path replay")
    outputs = {}
    for label in SETTINGS:
        totals, losses, total_weight = defaultdict(int), defaultdict(int), 0
        for z,s in product(Z,G):
            w = weight(label,z,s)
            if not w:
                continue
            total_weight += w
            for name in METHODS:
                value = payoff[z,seq[s,name]]
                totals[name] += value*w
                losses[name] += w*(value < 0)
        check(total_weight == DEN, "probability mass")
        outputs[label] = {k: dict(score_num=totals[k], loss_num=losses[k]) for k in METHODS}
    for k in ("none","baseline","reference","v1","static","threshold"):
        check(outputs["base"][k] == outputs["uninformative"][k] == outputs["accurate"][k],
              "fixed schedule depends on signal")
    return dict(seed=seed, cases=outputs)


def stats(rows):
    report = {}
    for s in SETTINGS:
        case = [r["cases"][s] for r in rows]
        averages = {k:dict(score_vnd=mean(r[k]["score_num"] for r in case)/DEN,
                           loss_probability=mean(r[k]["loss_num"] for r in case)/DEN)
                    for k in METHODS}
        differences = {k:effect([(r["candidate"]["score_num"]-r[k]["score_num"])/DEN for r in case])
                       for k in METHODS if k != "candidate"}
        report[s] = dict(means=averages, candidate_minus=differences)
    return report


def compute():
    manifest = json.loads((SAVED/"manifest.json").read_bytes())
    blob = (SAVED/"records.jsonl.gz").read_bytes()
    check(sha256(blob).hexdigest()==manifest["files"]["records.jsonl.gz"], "archived decisions")
    grouped = defaultdict(dict)
    for line in gzip.decompress(blob).splitlines():
        r = json.loads(line)
        check(r["scenario"] not in grouped[r["seed"]], "duplicate case")
        grouped[r["seed"]][r["scenario"]] = r
    check(sorted(grouped)==list(SEEDS) and all(set(v)==set(CASES) for v in grouped.values()),
          "incomplete histories")
    rows = [analyze(grouped[i]) for i in SEEDS]
    return dict(disclaimer=DISCLAIMER, unit=UNIT, denominator=DEN,
                input_hash=sha256(blob).hexdigest(), groups=rows, results=stats(rows))


def main():
    try:
        result = compute()
        dst = HERE/"conditional.json"
        if sys.argv[1:] == ["--create"]:
            with dst.open("xb") as handle:
                handle.write((json.dumps(result, ensure_ascii=False, allow_nan=False,
                                         separators=(",",":"))+"\n").encode())
        elif sys.argv[1:]:
            return 2
        else:
            check(result == json.loads(dst.read_bytes()), "result changed")
        print(DISCLAIMER, len(result["groups"]), "groups verified")
        return 0
    except (ValueError, ArithmeticError, OSError, KeyError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

