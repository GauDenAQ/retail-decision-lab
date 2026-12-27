"""Synthetic supplier funding experiment. No input files, network or third-party libraries."""
from dataclasses import dataclass
from fractions import Fraction
import csv
import io
import itertools
from pathlib import Path
import random
import sys


@dataclass(frozen=True)
class Invoice:
    code: int
    buyer: int
    seller: int
    units: int
    days: int
    spread: int
    fixed: int

    @property
    def value(self):
        return self.units * self.days * self.spread - self.fixed


def generate(seed):
    rng = random.Random(seed)
    return tuple(
        Invoice(i, i // 6, i // 2, rng.randint(2, 7), rng.randint(15, 75),
                rng.randint(1, 3), rng.randint(10, 55))
        for i in range(24)
    )


def ledger(data, plan, budget):
    plan = tuple(plan)
    # A negative index in Python would otherwise select a valid invoice from the end.
    if any(type(i) is not int or not 0 <= i < len(data) for i in plan):
        raise ValueError("Invalid invoice ID")
    items = [data[i] for i in plan]
    if len({x.seller for x in items}) != len(plan):
        raise ValueError("Duplicate seller")
    exposure = [sum(x.units for x in items if x.buyer == b) for b in range(4)]
    if sum(exposure) > budget or max(exposure) > 10:
        raise ValueError("Exposure exceeded")
    return sum(x.value for x in items), exposure


def greedy(data, budget):
    left, used = [10] * 4, set()
    selected = []
    for x in sorted(data, key=lambda i: (-Fraction(i.value, i.units), i.code)):
        if x.value <= 0 or x.seller in used or x.units > min(left[x.buyer], budget):
            continue
        left[x.buyer] -= x.units
        budget -= x.units
        used.add(x.seller)
        selected.append(x.code)
    return tuple(sorted(selected))


def offer(table, weight, value, plan):
    if weight not in table or (-value, plan) < table[weight]:
        table[weight] = (-value, plan)


def local_choices(data, buyer):
    table = {}
    groups = [[None] + [x for x in data if x.seller == s]
              for s in range(3 * buyer, 3 * buyer + 3)]
    for choices in itertools.product(*groups):
        picks = [x for x in choices if x is not None]
        w = sum(x.units for x in picks)
        if w <= 10:
            offer(table, w, sum(x.value for x in picks), tuple(x.code for x in picks))
    return table


def optimize(data, budget):
    # Keep the best partial plan at each exact weight, with its ordered invoice IDs.
    choices = [local_choices(data, b) for b in range(4)]
    candidates = []
    for cap in range(11):
        states = {0: (0, ())}
        for table in choices:
            nxt = {}
            for total, (neg, plan) in states.items():
                for w, (cost, sub) in table.items():
                    if w <= cap and w + total <= budget:
                        offer(nxt, total + w, -neg - cost, plan + sub)
            states = nxt
        neg, used, plan = min((n, w, p) for w, (n, p) in states.items())
        actual = ledger(data, plan, budget)
        if actual[0] != -neg or sum(actual[1]) != used or max(actual[1]) > cap:
            raise ArithmeticError("Ledger mismatch")
        candidates.append((neg + 90 * max(actual[1]), neg, used, plan))
    return {"greedy": greedy(data, budget), "nominal": candidates[-1][-1],
            "robust": min(candidates)[-1]}


def rows():
    for seed in range(74101, 74165):
        data = generate(seed)
        for limit in (24, 16, 32):
            for policy, plan in optimize(data, limit).items():
                value, exposure = ledger(data, plan, limit)
                x, y = sorted(exposure, reverse=True)[:2]
                yield dict(seed=seed, budget=limit, policy=policy,
                           ids=" ".join(map(str, plan)), sellers=len(plan),
                           units=sum(exposure), **{f"b{i}": w for i, w in enumerate(exposure)},
                           nominal=value, late30=value - 90*x, two30=value - 90*(x+y),
                           late10=value - 30*x, late60=value - 180*x)


def table(records):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return buf.getvalue().encode("ascii")


def summary(records):
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print("budget vs metric mean min max wins ties losses")
    passed = True
    for budget in (24, 16, 32):
        data = {(r["seed"], r["policy"]): r for r in records if r["budget"] == budget}
        seeds = range(74101, 74165)
        for ref in ("nominal", "greedy"):
            for name in ("late30", "nominal", "sellers", "two30", "late10", "late60"):
                diff = [data[s, "robust"][name] - data[s, ref][name] for s in seeds]
                wins = sum(v > 0 for v in diff)
                print(budget, ref, name, sum(diff)/64, min(diff), max(diff),
                      wins, diff.count(0), sum(v < 0 for v in diff))
                if ref == "nominal":
                    if name == "late30" and budget == 24:
                        passed &= wins >= 32
                    if name == "two30":
                        passed &= sum(diff) >= 0
                    if name == "nominal":
                        total = sum(data[s, ref][name] for s in seeds)
                        print("loss %", -100*sum(diff)/total)
                        passed &= -20 * sum(diff) <= total
    print("CONTINUE" if passed else "STOP")


if __name__ == "__main__":
    results = list(rows())
    path = Path(__file__).with_name("outputs.csv")
    if sys.argv[1:] == ["--write"]:
        with path.open("xb") as out:
            out.write(table(results))
    elif sys.argv[1:] != ["--check"]:
        sys.exit("Use --write for first export or --check for replay")
    if table(results) != path.read_bytes().replace(b"\r\n", b"\n"):
        sys.exit("Mismatch in outputs.csv")
    summary(results)
