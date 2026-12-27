"""Exact projection certificate for the counterexample, independent of LP/MIP solves."""

import gzip
import json
import sys
from math import isfinite
from pathlib import Path

import lab
from retail_lab import DISCLAIMER
from .audit import audit
from .study import saved_limit

HERE = Path(__file__).resolve().parent


def prove(record, *, max_points=3_000_000):
    """Enumerate completions with small total dual loss, using exact integer accounting.

    Staff is relaxed entirely for this upper bound. Stop with an error if this
    relaxation cannot certify optimality or the work limit is too low.
    """
    archive = saved_limit()
    errors = audit(record, expected_input=archive["input_hash"])
    if errors or record["market"] != archive["market"]:
        raise ValueError(errors or "different input")
    d, cert = record["market"], record["proofs"]["candidate"]
    if not cert["branches"]:
        raise ValueError("missing proof tree")
    raw = []
    for i, k, ch, _, net, exp, _, _ in d["offers"]:
        fee = (3., .7, .18)[ch]
        raw.append((i, net-fee, fee + (exp if k == 2 else exp/.6), ch))
    all_prices = [leaf["price"]["prices"] for leaf in cert["branches"]]
    numbers = [z for _, v, b, _ in raw for z in (v, b)] + [d["budget"], 1e-8]
    numbers += [p for vector in all_prices for p in vector]
    if not all(isfinite(x) for x in numbers):
        raise ValueError("non-finite input")
    # A common power of two represents the precise binary64 data as integers.
    scale = max(x.as_integer_ratio()[1] for x in numbers)

    def integer(x):
        a, b = x.as_integer_ratio()
        return a * (scale // b)

    offers = [(i, integer(v), integer(b), ch) for i, v, b, ch in raw]
    lower = sum(offers[j][1] for j, _ in record["decisions"]["candidate"])
    capacity = integer(d["budget"]) + integer(1e-8)
    c0, c1, c2 = d["capacities"]
    count = possible = 0
    results = []
    for branch, pp in zip(cert["branches"], all_prices, strict=True):
        # No staffing price used, so the relaxed problem only has four resources.
        price, *channel = map(integer, pp)
        forced = branch["forced"]
        menus = {}
        for j, (i, v, b, c) in enumerate(offers):
            if forced is None and j in cert["split"]:
                continue
            if forced is not None and i == offers[forced][0] and j != forced:
                continue
            gain = (v-channel[c])*scale - price*b
            menus.setdefault(i, []).append((gain, v, b, int(c == 0), int(c == 1), int(c == 2)))
        for i, choices in menus.items():
            if forced is None or i != offers[forced][0]:
                choices.append((0, 0, 0, 0, 0, 0))
            choices.sort(reverse=True)
        gain, value, cost, n0, n1, n2 = map(sum, zip(*(a[0] for a in menus.values())))
        upper = gain + price*capacity + scale*sum(a*b for a, b in zip(channel, (c0, c1, c2)))
        width = upper - lower*scale
        if width <= 0:
            results.append(dict(forced=forced, bound=upper/scale**2, checked=0))
            continue
        # Each change replaces a single client's best option. Ordered by loss,
        # at most one change per client, no repeated combination.
        moves = []
        for i, choices in menus.items():
            g, v, b, x, y, z = choices[0]
            for h, u, a, f, m, r in choices[1:]:
                if g-h <= width:
                    moves.append((g-h, i, u-v, a-b, f-x, m-y, r-z))
        moves.sort()
        used = set()
        before = count
        best = 0

        def visit(pos, slack, v, b, calls, sms, app):
            nonlocal count, possible, best
            count += 1
            if count > max_points:
                raise RuntimeError("Unfinished enumeration")
            if b <= capacity and calls <= c0 and sms <= c1 and app <= c2:
                possible += 1
                if v > best:
                    best = v
            for k in range(pos, len(moves)):
                loss, i, dv, db, dx, dy, dz = moves[k]
                if loss > slack:
                    break
                if i not in used:
                    used.add(i)
                    visit(k+1, slack-loss, v+dv, b+db, calls+dx, sms+dy, app+dz)
                    used.remove(i)

        visit(0, width, value, cost, n0, n1, n2)
        if best > lower:
            raise ArithmeticError("Relaxed oracle cannot certify this incumbent")
        results.append(dict(forced=forced, bound=upper/scale**2, checked=count-before,
                            moves=len(moves), best=best/scale))
    if not possible:
        raise ValueError("No feasible completion seen")
    return dict(disclaimer=DISCLAIMER, input_hash=record["input_hash"], unit=record["unit"],
                objective="forecast", value=lower/scale, exact_numerator=str(lower),
                exact_denominator=str(scale), visited=count, budget_channel_feasible=possible,
                leaves=results)


def main():
    try:
        path = HERE / "development/exception.json.gz"
        report = prove(json.loads(gzip.decompress(path.read_bytes())))
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (ValueError, RuntimeError, ArithmeticError, OSError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

