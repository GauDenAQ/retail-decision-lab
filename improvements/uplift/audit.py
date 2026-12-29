"""Read-only ledger and paired comparison audit. Default to development markets."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from projects.P11.audit import ledger as p11_ledger

from . import __main__ as study
from .market import MODES, NOTICE, N, market, boundary
from .policy import allocate, p11, train

FEES = np.array([0, 10_000, 50_000])
POLICIES = ("none", "sales", "retain", "p11", "simple", "learned")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b, label, tolerance=1e-6):
    require(np.allclose(a, b, rtol=0, atol=tolerance), label)


def postings(book, reserve, days, copies):
    """Reconstruct both balances from the opening and the signed journal."""
    require(np.array_equal(book.day, days) and np.all(book.day <= book.seen), "dates")
    require(np.all((0 <= book.returns) & (book.returns <= book.deposits))
            and np.all(book.supplier >= 0), "invalid external payment")
    require(np.array_equal(book.postings, copies * (book.internal != 0))
            and np.all(book.internal % copies == 0), "split sweep")
    receipts = book.deposits - book.returns
    # Negative 'other' is an external receipt when an expiring arm is reset.
    net = receipts - book.supplier - book.other
    term = reserve[:, None] // 3 + book.internal.cumsum(axis=1)
    total = reserve[:, None] + net.cumsum(axis=1)
    current = total - term
    require(np.array_equal(book.term, term) and np.array_equal(book.current, current)
            and np.all(current >= 0) and np.all(term >= 0), "unbalanced account")
    return total, current, receipts


def history(x, past, reserve):
    total, current, receipts = postings(past, reserve, np.arange(-27, 1), 1)
    draw, transfer = boundary(past, reserve)
    require(np.array_equal(past.term[:, -1] - transfer, reserve // 3)
            and np.array_equal(current[:, -1] + transfer - draw, reserve - reserve // 3),
            "day-zero bridge")
    known = past.seen <= 0
    for feature, values in zip(x[3:], (receipts, abs(past.internal), receipts > 0, total,
                                      past.orders, past.returns), strict=True):
        same(feature, np.mean(values, axis=1, where=known), "cutoff", 1e-8)
    # The adapter's artificial gross-up cancels. Price external receipts
    # directly using the independent daily P11 recurrence in thousands.
    data = dict(digital=x.digital, activity=x.active, region=x.region,
                segment=np.minimum(2, np.floor(x.orders / 25)).astype(int),
                turnover=x.sales / 1000, internal=np.zeros(N))
    scores = np.empty((N, 2))
    for i, kind in np.ndindex(N, 2):
        profit, cost, *_ = p11_ledger(data, i, kind+1, 30, {"funding_rate": 2})
        scores[i, kind] = (profit + cost) * 1000 - FEES[kind+1]
    same(scores, p11(x), "P11 repricing")


def recalculate(seed, mode, x, books, reserve, plans):
    """Price selected transactions directly, without evaluation-layer totals."""
    accounts = [postings(b, reserve, np.arange(1, 91), 2 if mode == "reverse" else 1)
                for b in books]
    if mode == "expire":
        for balances in accounts[1:]:
            for a, b in zip(balances, accounts[0], strict=True):
                require(np.array_equal(a[:, 30:], b[:, 30:]), "carry after expiry")
    # Deltas in owner balance-days, current balance-days, net receipts and
    # owner balance-days after support. No reward for a transfer by itself.
    amounts = np.array([[total.sum(1), current.sum(1), receipts.sum(1), total[:, 30:].sum(1)]
                        for total, current, receipts in accounts])
    changes = (amounts - amounts[0]).transpose(1, 2, 0)
    groups = {"all": np.ones(N, bool), "sparse": x.orders < 20, "low": x.balance < 10_000_000}
    for name, a in plans.items():
        require(a.shape == (N,) and a.dtype.kind in "iu" and np.isin(a, (0, 1, 2)).all()
                and not np.any(a[~x.eligible]) and (a == 2).sum() <= 20
                and FEES[a].sum() <= 2_000_000, "infeasible plan")
        fingerprint = sha256(bytes(a.tolist())).hexdigest()
        chosen = changes[:, np.arange(N), a]
        for cohort, mask in groups.items():
            actions = a[mask]
            days, casa, receipts, post = (int(v) for v in chosen[:, mask].sum(1))
            fee = int(FEES[actions].sum())
            margin = receipts * 15 / 10000
            row = dict(n=int(mask.sum()), eligible=int(x.eligible[mask].sum()),
                       digital=int((actions == 1).sum()), staffed=int((actions == 2).sum()),
                       cost=fee, days=days, casa=casa, after=post / 60,
                       hurt=int((chosen[3, mask] < 0).sum()), margin=margin, plan=fingerprint)
            for rate in (0, 1, 2):
                row[f"value_{rate}"] = round(days * rate / 36500 + margin - fee, 5)
            yield (seed, mode, name, cohort), row


def indexed(rows):
    table = {}
    for r in rows:
        key = (int(r["seed"]), r["mode"], r["policy"], r["cohort"])
        require(key not in table, f"duplicate {key}")
        table[key] = r
    return table


def inspect(seed, model, archive=None, saved_plan=None):
    observations = None
    for mode in MODES:
        x, z, past, books, reserve = market(seed, mode, keep=True)
        if observations is None:
            observations = x
            history(x, past, reserve)
            plans = allocate(x, model)
            require(set(plans) == set(POLICIES) and not plans["none"].any(), "policy set")
            if saved_plan is not None:
                for name, a in plans.items():
                    require(saved_plan[name] == "".join(map(str, a)), f"plan {seed} {name}")
        else:
            require(all(np.array_equal(a, b) for a, b in zip(observations, x)), "pre-period drift")
        panel = archive if archive is not None else indexed(study.evaluate(seed, mode, x, z, plans))
        for key, expected in recalculate(seed, mode, x, books, reserve, plans):
            row = panel[key]
            for k, v in expected.items():
                if isinstance(v, float):
                    require(abs(float(row[k]) - v) <= 1.01e-5, f"{key} {k}")
                else:
                    require(str(row[k]) == str(v), f"{key} {k}")


def paired(table, summary, control):
    """Resample whole markets with the same draws for every comparator."""
    require(summary["control"] == control and summary["notice"] == NOTICE, "summary header")
    gates = []
    seeds = study.TEST
    for i, mode in enumerate(MODES):
        report = summary["results"][mode]
        for cohort in ("all", "sparse", "low"):
            for name in POLICIES:
                rows = [table[s, mode, name, cohort] for s in seeds]
                panel = report[cohort][name]
                count = sum(int(r["n"]) for r in rows)
                require(panel["n"] == count, "denominator")
                for k in ("cost", "days", "casa", "margin", "digital", "staffed", "eligible",
                          "hurt", "after", "value_0", "value_1", "value_2"):
                    same(panel["stats"][k], sum(float(r[k]) for r in rows), f"total {k}")
                same(panel["delta"], panel["stats"]["value_2"]/count, "value per owner")
                same(panel["hurt"], panel["stats"]["hurt"]/count, "harm rate", 1e-12)
        indices = np.random.default_rng(290500+i).integers(len(seeds), size=(20000, len(seeds)),
                                                          dtype=np.int32)
        lower = []
        for ref in {"none", control, "p11"}:
            diff = np.array([(float(table[s, mode, "learned", "all"]["value_2"])
                              - float(table[s, mode, ref, "all"]["value_2"]))/N for s in seeds])
            bound = np.percentile(diff[indices].mean(1), .5)
            test = report["tests"][ref]
            same([test["lower"], test["delta"], test["worst"]], [bound, diff.mean(), diff.min()],
                 "paired comparison")
            require(test["positive"] == (diff > 0).sum() and test["harmful"] == (diff < 0).sum(),
                    "paired counts")
            lower.append(bound)
        target = report["all"]["learned"]
        passed = min(lower) > 0 if i == 0 else target["delta"] >= 0 and target["hurt"] <= .02
        require(report["gate"] == passed, "mode gate")
        gates.append(passed)
    require(summary["expand"] == all(gates), "expansion gate")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--results", type=Path, help="verify a completed confirmation directory")
    choice.add_argument("--seed", type=int, help="inspect a single synthetic market")
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if args.results:
        model, control = study.parameters()
        rows = indexed(read_csv(args.results / "panels.csv"))
        plans = read_csv(args.results / "plans.csv")
        require([int(r["seed"]) for r in plans] == list(study.TEST)
                and len(rows) == len(plans)*len(POLICIES)*len(MODES)*3, "incomplete panel")
        for plan in plans:
            inspect(int(plan["seed"]), model, rows, plan)
        paired(rows, json.loads((args.results / "summary.json").read_bytes()), control)
        count = len(plans)
    else:
        seeds = study.DEV if args.seed is None else [args.seed]
        if args.seed is not None and (study.ROOT / "protocol.json").exists():
            model, _ = study.parameters()
        else:
            model = train(study.fit_data(study.DEV[:120]))
        for seed in seeds:
            inspect(seed, model)
        count = len(seeds)
    print("Verified markets:", count)


if __name__ == "__main__":
    main()
