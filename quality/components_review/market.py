"""Optional slower witness replay for the 30 development campaigns.

All published v3 scores on these cases tie v2 and inherit the same proof.
Reconstruct that exact result from v2, check both published hashes and recompute
the integer feasibility ledger and public ceiling without running v3.
"""

# ruff: noqa: E402

import argparse
from hashlib import sha256
import json
import os

for env in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[env] = "1"

from dispatch import market, optimizer
from research.portfolio_solver import solver as archive

from . import NOTICE, panel
from .certificate import stamp
from .oracle import need

OUTPUT = panel.HERE / "market.json"


def revised(p, rows, seed):
    def first(kind, n, count):
        priority = sorted(
            (sha256(f"redispatch/{kind}/{seed}/{i}".encode()).hexdigest(), i) for i in range(n)
        )
        return sorted(i for _, i in priority[:count])

    staff = [dict(w) for w in p["staff"]]
    (absent,) = first("staff", len(staff), 1)
    staff[absent]["minutes"] = 0
    return dict(
        p,
        prior=[r[:] for r in rows],
        budget=p["budget"] * 4 // 5,
        staff=staff,
        blocked=first("withdraw", p["n"], p["n"] * 3 // 50),
    )


def evaluate(p, x):
    items = p["offers"]
    old = {items[j]["client"]: (j, a) for j, a in p["prior"]}
    blocked = set(p["blocked"])
    drop, switch, move = p["penalties"]
    account = [-drop if i in old and i not in blocked else 0 for i in range(p["n"])]
    prices = x["proof"]
    pb, pc, pw = prices["budget"], prices["capacity"], prices["staff"]
    need(
        len(pc) == 3
        and len(pw) == len(p["staff"])
        and all(type(q) is int and 0 <= q <= 10**18 for q in [pb, *pc, *pw]),
        "Price schema",
    )
    D = 1_000_000
    gross = (
        p["budget"] * pb
        + sum(a * b for a, b in zip(pc, p["capacity"], strict=True))
        + sum(w["minutes"] * z for w, z in zip(p["staff"], pw, strict=True))
    )
    envelope = [s * D for s in account]
    valid = {}
    by_type = {(r, k): [] for r in range(4) for k in range(3)}
    for a, w in enumerate(p["staff"]):
        for k in w["skills"]:
            if 12 + k * 4 <= w["minutes"]:
                by_type[w["region"], k].append(a)
    for j, item in enumerate(items):
        i, c = item["client"], item["channel"]
        cost = item["reserve"]
        if i in blocked or not p["capacity"][c] or cost > p["budget"]:
            continue
        k = item["product"]
        t = 0 if c else 12 + k * 4
        need(item["minutes"] == t, "Duration")
        for a in [None] if c else by_type[item["region"], k]:
            score = item["gain"]
            if i in old and old[i] != (j, a):
                score -= move if old[i][0] == j else switch
            after = score * D - pb * cost - pc[c] - (pw[a] * t if a is not None else 0)
            valid[j, a] = (score, t)
            envelope[i] = max(envelope[i], after)
    ceiling = (gross + sum(envelope)) // D
    seen = set()
    last = -1
    calls = [0] * len(p["staff"])
    count = [0] * 3
    spend = 0
    for j, a in x["rows"]:
        need(
            type(j) is int and last < j and (a is None or type(a) is int) and (j, a) in valid,
            "Identity",
        )
        o = items[j]
        i = o["client"]
        need(i not in seen, "Duplicate")
        seen.add(i)
        last = j
        spend += o["reserve"]
        count[o["channel"]] += 1
        account[i], minutes = valid[j, a]
        if a is not None:
            calls[a] += minutes
    need(
        spend <= p["budget"]
        and all(i <= j for i, j in zip(count, p["capacity"], strict=True))
        and all(t <= w["minutes"] for t, w in zip(calls, p["staff"], strict=True)),
        "Overloaded",
    )
    score = sum(account)
    need(x["score"] == score <= ceiling == x["ceiling"], "Arithmetic")
    return dict(score=score, ceiling=ceiling, spend=spend, contacts=sum(count), minutes=sum(calls))


def inspect(p, r):
    need(stamp(p) == r["problem_sha256"], "Different market problem")
    a = optimizer.solve(p)
    b, e = archive.run(p, mode="guard", strict=True)
    need(stamp(p) == r["problem_sha256"], "Mutation")
    need(
        r["v3"]["winner"] == "v2" and r["v3"]["certificate"] in ("portfolio", "open"),
        "Cannot infer this result from v2",
    )
    c = dict(b, strategy=r["v3"]["strategy"])
    summary = {k: r["v3"][k] for k in ("winner", "basis", "upper", "certificate")}
    support = dict(plan=b, portfolio=e, summary=summary)
    need(
        stamp(e) == r["v2"]["record_sha256"] and stamp(support) == r["v3"]["record_sha256"],
        "Proof digest",
    )
    need(all(e["summary"][k] == r["v2"][k] for k in e["summary"]), "Prior summary")
    need(r["v2"]["upper"] == r["v3"]["upper"], "Unexpected secondary claim")
    out = dict(profile=r["profile"], seed=r["seed"], case=r["case"])
    for name, x in zip(panel.METHODS, (a, b, c), strict=True):
        need(stamp(x) == r[name]["plan_sha256"], "Plan digest")
        need(
            all(x[k] == r[name][k] for k in ("strategy", "score", "ceiling", "status")),
            "Plan mismatch",
        )
        out[name] = evaluate(p, x)
    return out, a["rows"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if args.write and OUTPUT.exists():
        raise FileExistsError("Market replay exists")
    f = panel.read(panel.REPORT)
    before = panel.fingerprint(f)
    panel.check_panel(f)
    out = []
    for i in range(0, 30, 2):
        r, q = f["rows"][i : i + 2]
        print(r["profile"], r["seed"], flush=True)
        p, source = market.eligible(r["seed"], r["profile"])
        del source
        first, rows = inspect(p, r)
        second, _ = inspect(revised(p, rows, r["seed"]), q)
        out.extend([first, second])
    need(panel.fingerprint(panel.read(panel.REPORT)) == before, "Source drift")
    data = dict(disclaimer=NOTICE, unit=panel.UNITS, sources=stamp(before), markets=out)
    if args.write:
        with OUTPUT.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
    else:
        need(stamp(data) == stamp(panel.read(OUTPUT)), "Unexpected replay")
    print(len(out), "markets checked")


if __name__ == "__main__":
    main()
