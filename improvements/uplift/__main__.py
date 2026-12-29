"""Blocked training and a precommitted three-regime evaluation."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
from .market import COST, MODES, NOTICE, N, market, boundary
from .policy import allocate, randomize, train

ROOT = Path(__file__).parent
DEV = range(290000, 290160)
TEST = range(2901000, 2901300)
INDEX = np.arange(N)
RATES = (.02, .01, 0.)
BASES = ("sales", "retain", "p11")


def canonical(x):
    return (json.dumps(x, ensure_ascii=False, indent=2, sort_keys=True)+"\n").encode()


def assignment(x, plan):
    if not np.issubdtype(plan.dtype, np.integer) or plan.shape != (N,) or not np.isin(plan, [0, 1, 2]).all():
        raise ValueError("bad choices")
    if (np.any(plan[~x.eligible]) or np.sum(plan == 2) > 20 or
            COST[plan].sum() > 2000000):
        raise ValueError("infeasible plan")


def fit_data(seeds):
    for seed in seeds:
        x, z = market(seed)
        a = randomize(seed, x.eligible)
        assignment(x, a)
        if COST[a].sum() > 1750000 or np.sum(a == 1) > 75:
            raise ValueError("lottery cap")
        # Only one assigned outcome and status per household reach training.
        yield x, a, z.value(.02)[INDEX, a], z.active[INDEX, a]


def gain(v, a):
    return v[INDEX, a]-v[:, 0]


def evaluate(seed, mode, x, z, plans):
    low = x.balance < 10000000
    sparse = x.orders < 20
    for name, a in plans.items():
        assignment(x, a)
        amount = COST[a]
        db = gain(z.balances, a)
        dc = gain(z.demand_balance, a)
        dm = gain(z.margins, a)
        after = gain(z.post_balance, a)
        groups = {"all": np.ones(N, bool), "low": low, "sparse": sparse}
        fingerprint = sha256(np.asarray(a, dtype=np.int8).tobytes()).hexdigest()
        for cohort, group in groups.items():
            n = int(group.sum())
            if n == 0:
                raise ValueError("empty stratum")
            row = dict(seed=seed, mode=mode, policy=name, cohort=cohort, n=n,
                       eligible=int(x.eligible[group].sum()), digital=int((a[group] == 1).sum()),
                       staffed=int((a[group] == 2).sum()), cost=int(amount[group].sum()),
                       days=int(db[group].sum()), casa=int(dc[group].sum()),
                       margin=round(float(dm[group].sum()), 5), after=float(after[group].sum()),
                       hurt=int((after[group] < 0).sum()), plan=fingerprint)
            for rate in RATES:
                vs = rate*db/365+dm-amount
                if not np.allclose(vs, gain(z.value(rate), a), atol=1e-6, rtol=0):
                    raise ValueError("pricing discrepancy")
                row["value_"+str(int(100*rate))] = round(float(vs[group].sum()), 5)
            yield row


def develop():
    model = train(fit_data(DEV[:120]))
    records = []
    for seed in DEV[120:]:
        x, z = market(seed)
        records.extend(evaluate(seed, MODES[0], x, z, allocate(x, model)))
    vals = {m: sum(r["value_2"] for r in records if r["cohort"] == "all" and r["policy"] == m)
            /(40*N) for m in BASES+("learned", "none", "simple")}
    best = max(BASES+("simple",), key=vals.get)
    lock = dict(notice=NOTICE, train=[DEV[0], DEV[119]], calibration=[DEV[120], DEV[-1]],
                confirm=[TEST[0], TEST[-1]], control=best, dev=vals,
                response=model.response.tolist(), retention=model.retention.tolist())
    return lock, records


def save(dest, name, rows):
    with (dest/name).open("x", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def confirm(model, dest):
    results, plan_rows = [], []
    for seed in TEST:
        context = baseline = plans = None
        for mode in MODES:
            x, z = market(seed, mode)
            if context is None:
                context = x
                plans = allocate(x, model)
                baseline = z.value(.02)
                plan_rows.append(dict(seed=seed, **{k:"".join(map(str, a)) for k, a in plans.items()}))
            elif any(not np.array_equal(u, v) for u, v in zip(context, x)):
                raise ValueError("pre-period drift")
            if mode == "expire":
                if not np.allclose(z.post_balance, z.post_balance[:, :1]):
                    raise ValueError("carry after expiry")
            if mode == "reverse":
                pair = z.value(.02)+baseline
                if np.max(pair[:, 1:]-pair[:, :1]) >= 0:
                    raise ValueError("unexpected benefit over the two signs")
            results.extend(evaluate(seed, mode, x, z, plans))
        _, placebo = market(seed, null=True)
        if not np.allclose(placebo.value(.02)+COST, placebo.value(.02)[:, :1], atol=1e-6, rtol=0):
            raise ValueError("placebo leak")
        if seed % 50 == 49:
            print("markets", seed-TEST[0]+1, flush=True)
    save(dest, "plans.csv", plan_rows)
    save(dest, "panels.csv", results)
    return results

def summarize(rows, main):
    results = {}
    for i, mode in enumerate(MODES):
        blocks = results[mode] = {}
        for cohort in ("all", "sparse", "low"):
            data = [r for r in rows if r["mode"] == mode and r["cohort"] == cohort]
            panel = blocks[cohort] = {}
            for policy in ("none", *BASES, "learned", "simple"):
                part = [r for r in data if r["policy"] == policy]
                if [r["seed"] for r in part] != list(TEST):
                    raise ValueError("seed mismatch")
                count = sum(r["n"] for r in part)
                total = {k: sum(r[k] for r in part) for k in ("cost", "days", "casa", "margin",
                         "digital", "staffed", "hurt", "eligible", "after", "value_0", "value_1", "value_2")}
                panel[policy] = dict(n=count, stats=total, delta=total["value_2"]/count,
                                     hurt=total["hurt"]/count)
        all_rows = [r for r in rows if r["mode"] == mode and r["cohort"] == "all"]
        all_panel = blocks["all"]
        rng = np.random.default_rng(290500+i)
        indices = rng.integers(len(TEST), size=(20000, len(TEST)), dtype=np.int32)
        effect = np.array([r["value_2"]/N for r in all_rows if r["policy"] == "learned"])
        tests = {}
        for m in dict.fromkeys(("none", main, "p11")):
            diff = effect - np.array([r["value_2"]/N for r in all_rows if r["policy"] == m])
            ci = np.quantile(diff[indices].mean(axis=1), .005)
            tests[m] = dict(delta=float(diff.mean()), lower=float(ci), worst=float(diff.min()),
                            positive=int(sum(diff > 0)), harmful=int(sum(diff < 0)))
        blocks["tests"] = tests
        blocks["gate"] = (all(t["lower"] > 0 for t in tests.values()) if i == 0 else
                          all_panel["learned"]["delta"] >= 0 and all_panel["learned"]["hurt"] <= .02)
    return dict(notice=NOTICE, control=main, results=results, expand=all(v["gate"] for v in results.values()))


def verify_lock():
    manifest = json.loads((ROOT/"protocol.json").read_bytes())
    for name, expected in manifest["hashes"].items():
        b = (ROOT/name).read_bytes().replace(b"\r\n", b"\n")
        if sha256(b).hexdigest() != expected:
            raise ValueError("lock changed: "+name)
    if manifest["modes"] != list(MODES) or list(TEST) != manifest["seeds"]:
        raise ValueError("protocol changed")


def parameters():
    verify_lock()
    from .policy import Model
    lock = json.loads((ROOT/"lock.json").read_bytes())
    return Model(np.array(lock["response"]), np.array(lock["retention"])), lock["control"]


def example(seed, dest, mode):
    model, _ = parameters()
    x, z, past, books, reserve = market(seed, mode, keep=True)
    plans = allocate(x, model)
    out, internal = boundary(past, reserve)
    save(dest, "value.csv", list(evaluate(seed, mode, x, z, plans)))
    save(dest, "choices.csv", [dict(owner=i, eligible=int(x.eligible[i]), reserve=int(reserve[i]),
         draw=int(out[i]), transfer_back=int(internal[i]), **{m: int(v[i]) for m,v in plans.items()})
         for i in INDEX])
    # Once the choices are final, export both accounts and the counterfactual
    # books for hand checks. A duplicated sweep amounts to two equal postings.
    fields = list(past.__dataclass_fields__)[1:]
    with (dest/"ledger.csv").open("x", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["arm", "owner", "day", *fields])
        for arm, b in enumerate([past]+books, -1):
            for i in INDEX:
                for t, day in enumerate(b.day):
                    w.writerow([arm, i, day]+[int(getattr(b, k)[i, t]) for k in fields])


def main():
    p = argparse.ArgumentParser(description=NOTICE)
    p.add_argument("command", choices=["example", "develop", "confirm"])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, default=2901000)
    p.add_argument("--mode", choices=MODES, default=MODES[0])
    args = p.parse_args()
    print(NOTICE, flush=True)
    dest = args.out
    dest.mkdir(parents=True, exist_ok=False)
    if args.command == "develop":
        lock, rows = develop()
        (dest/"lock.json").write_bytes(canonical(lock))
        save(dest, "development.csv", rows)
        print(lock["dev"], lock["control"])
    elif args.command == "example":
        example(args.seed, dest, args.mode)
    else:
        model, main_control = parameters()
        rows = confirm(model, dest)
        outcome = summarize(rows, main_control)
        (dest/"summary.json").write_bytes(canonical(outcome))
        print("Pass all three modes", outcome["expand"])


if __name__ == "__main__":
    main()
