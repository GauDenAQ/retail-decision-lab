"""Independent C24 replication. Verify local inputs and the audit table.

No imports from the submission. Enumerate all 3^6 seller choices in each
half and join all pairs satisfying hard constraints, without dominance or
a capacity sweep. Compute four conditional scores on each feasible plan.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from random import Random
import csv
import io
import json
import sys

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PROTOCOL = "1bed26ae96af9cbb4dfef1ef5556ab8f535bbfa6a3ddc34a0e4e01d7a08e03ba"
HEADER = "seed,budget,policy,ids,sellers,units,b0,b1,b2,b3,nominal,late30,two30,late10,late60"
BUDGETS = (16, 24, 32)
BUYERS = (0, 1, 2, 3)
SEEDS = range(74101, 74165)


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def simulate(seed):
    # Each tuple is a, d, m, c. The approved order is buyer, seller, alternative.
    rng = Random(seed)
    rows = []
    for buyer in BUYERS:
        for seller in range(3):
            for offer in range(2):
                rows.append((rng.randint(2, 7), rng.randint(15, 75),
                             rng.randint(1, 3), rng.randint(10, 55)))
    return rows


def half_choices(rows, start):
    """Enumerate first or second pair of buyers using six ternary digits."""
    for rank in range(3**6):
        costs = [0, 0]
        gross = 0
        codes = []
        for position in range(6):
            rank, digit = divmod(rank, 3)
            if digit == 0:
                continue
            code = start + 2 * position + digit - 1
            a, d, m, c = rows[code]
            costs[position // 3] += a
            gross += a * d * m - c
            codes.append(code)
        if costs[0] <= 10 and costs[1] <= 10:
            yield tuple(codes), gross, sum(costs), gross - 90 * costs[0], gross - 90 * costs[1]


def all_pairs(rows):
    """Score all feasible pairs, including the option to fund nothing.

    The lexicographic keys compare higher points, then lower capital and
    earlier IDs. For ties on the worst case, nominal points come first.
    """
    left = list(half_choices(rows, 0))
    right = list(half_choices(rows, 12))
    best_nominal = [None] * 33
    best_stress = [None] * 33
    freq = Counter()
    for x, v, w, late0, late1 in left:
        for y, p, q, late2, late3 in right:
            used = w + q
            if used > 32:
                continue
            freq[used] += 1
            # Only one buyer late in the full portfolio, never one in each half.
            stress = min(late0 + p, late1 + p, v + late2, v + late3)
            nominal = (-(v + p), used, x + y)
            robust = (-stress, *nominal)
            if best_nominal[used] is None or nominal < best_nominal[used]:
                best_nominal[used] = nominal
            if best_stress[used] is None or robust < best_stress[used]:
                best_stress[used] = robust
    for b in BUDGETS:
        yield (b, min(x for x in best_nominal[:b + 1] if x is not None)[-1],
               min(x for x in best_stress[:b + 1] if x is not None)[-1],
               sum(freq[i] for i in range(b + 1)))


def by_ratio(rows, budget):
    """Repeated choice of best feasible margin per unit via cross multiplication."""
    caps = [10] * 4
    selected = {}
    while True:
        top = None
        for i, (a, d, m, c) in enumerate(rows):
            if i // 2 in selected or caps[i // 6] < a or a > budget:
                continue
            net = a * d * m - c
            if net > 0 and (top is None or net * top[2] > top[1] * a):
                top = (i, net, a)  # ties: first visited, i.e. smallest ID
        if top is None:
            return tuple(sorted(selected.values()))
        i, _, a = top
        selected[i // 2] = i
        budget -= a
        caps[i // 6] -= a


def measured(rows, ids, b):
    ensure(all(type(i) is int and 0 <= i < 24 for i in ids), "Invalid IDs")
    ensure(ids == tuple(sorted(ids)), "Unsorted IDs")
    ensure(len({i // 2 for i in ids}) == len(ids), "Seller repeated")
    exposure = tuple(sum(rows[i][0] for i in ids if i // 6 == j) for j in BUYERS)
    ensure(max(exposure) <= 10 and sum(exposure) <= b, "Buyer or total budget violation")

    def lowest(days, count):
        scores = []
        for hit in combinations(BUYERS, count):
            total = 0
            for i in ids:
                a, d, m, c = rows[i]
                daily_loss = 3 * days if i // 6 in hit else 0
                total += a * (d * m - daily_loss) - c
            scores.append(total)
        return min(scores)

    return dict(ids=" ".join(map(str, ids)), sellers=len(ids), units=sum(exposure),
                **{"b" + str(j): value for j, value in enumerate(exposure)},
                nominal=lowest(0, 0), late30=lowest(30, 1), two30=lowest(30, 2),
                late10=lowest(10, 1), late60=lowest(60, 1))


def oracle():
    plans = {}
    feasible = Counter()
    for seed in SEEDS:
        rows = simulate(seed)
        for b, nominal, robust, n in all_pairs(rows):
            feasible[b] += n
            for label, ids in (("greedy", by_ratio(rows, b)), ("robust", robust),
                               ("nominal", nominal)):
                plans[seed, b, label] = measured(rows, ids, b)
    return plans, dict(feasible)


def verify_csv(blob, plans):
    f = io.StringIO(blob.decode("ascii"), newline="")
    lines = csv.reader(f, strict=True)
    columns = HEADER.split(",")
    ensure(next(lines, None) == columns, "Unexpected columns")
    seen = set()
    for ln, record in enumerate(lines, 2):
        ensure(len(record) == len(columns), f"Invalid width at line {ln}")
        key = (int(record[0]), int(record[1]), record[2])
        ensure(key in plans and key not in seen, f"Unknown/duplicate at line {ln}: {key}")
        seen.add(key)
        expected = dict(zip(columns[:3], key), **plans[key])
        for field, value in zip(columns, record):
            ensure(value == str(expected[field]),
                   f"Line {ln}, {key}, {field} expected {expected[field]!r}, got {value!r}")
    ensure(seen == set(plans), f"Missing {len(plans)-len(seen)} rows")
    return len(seen)


def stats(plans):
    detail = {}
    gate = []
    for b in BUDGETS:
        def values(method, field):
            return [plans[s, b, method][field] for s in SEEDS]
        result = {}
        for comparator in ("nominal", "greedy"):
            comparisons = result[comparator] = {}
            for key in ("nominal", "late10", "late30", "late60", "two30", "sellers"):
                a = values("robust", key)
                z = values(comparator, key)
                diff = [x - y for x, y in zip(a, z)]
                comparisons[key] = dict(total_candidate=sum(a), total_comparator=sum(z),
                                        mean_delta=sum(diff) / len(diff), min=min(diff), max=max(diff),
                                        wins=sum(x > 0 for x in diff), ties=diff.count(0),
                                        losses=sum(x < 0 for x in diff))
        lost = sum(values("nominal", "nominal")) - sum(values("robust", "nominal"))
        result["loss_pct"] = 100 * lost / sum(values("nominal", "nominal"))
        gates = result["gates"] = dict(
            nominal_loss_le_5pct=(lost * 100 <= 5 * sum(values("nominal", "nominal"))),
            two30_no_mean_loss=(sum(values("robust", "two30")) >= sum(values("nominal", "two30"))))
        if b == 24:
            gates["at_least_32_wins"] = result["nominal"]["late30"]["wins"] >= 32
        gate.extend(gates.values())
        detail[b] = result
    return detail, "CONTINUE" if all(gate) else "STOP"


def mutation_tests(blob, plans):
    """Drop or repeat a row, then alter each column of the same record in memory."""
    lines = blob.splitlines()

    def reject(data):
        try:
            verify_csv(data, plans)
        except ValueError:
            return
        raise AssertionError("Invalid ledger accepted")

    reject(b"\n".join(lines[:-1]))
    reject(b"\n".join(lines + [lines[1]]))
    fields = HEADER.split(",")
    for j, name in enumerate(fields):
        record = lines[1].split(b",")
        if name == "ids":
            record[j] = b"-1"
        elif name == "policy":
            record[j] = b"nominal" if record[j] != b"nominal" else b"robust"
        else:
            record[j] = str(1 + int(record[j])).encode("ascii")
        reject(b"\n".join(lines[:1] + [b",".join(record)] + lines[2:]))
    reverse = b"\n".join(lines[:1] + list(reversed(lines[1:])))
    ensure(verify_csv(reverse, plans) == len(plans), "Reordered ledger rejected")
    return 2 + len(fields)


def same_buyer(plans):
    """Diagnostic after the trial. Keep the policy and identity of the late buyer fixed."""
    changes = []
    changed_sign = []
    two_losers = {}
    example = []
    for seed in SEEDS:
        n, r = (plans[seed, 24, k] for k in ("nominal", "robust"))
        rows = simulate(seed)

        def fixed(plan, buyer):
            total = 0
            for invoice in map(int, plan["ids"].split()):
                a, d, m, c = rows[invoice]
                total += a * d * m - c
                if invoice // 6 == buyer:
                    total -= 90 * a
            return total

        base = [fixed(n, buyer) for buyer in BUYERS]
        alt = [fixed(r, buyer) for buyer in BUYERS]
        ensure((min(base), min(alt)) == (n["late30"], r["late30"]), "Worst case mismatch")
        delta = [y - x for x, y in zip(base, alt)]
        for j, value in enumerate(delta):
            diff = n[f"b{j}"] - r[f"b{j}"]
            ensure(value == r["nominal"] - n["nominal"] + 90 * diff,
                   f"Exposure mismatch for seed {seed}, buyer {j}")
        if seed == 74123:
            example = [(j, n[f"b{j}"], r[f"b{j}"], base[j], alt[j], delta[j]) for j in BUYERS]
        changes.extend(delta)
        if min(alt) > min(base) and min(delta) < 0:
            changed_sign.append(seed)
        if r["two30"] < n["two30"]:
            two_losers[seed] = r["two30"] - n["two30"]
    return dict(budget=24, supplementary_only=True, example_74123=example,
                wins=sum(v > 0 for v in changes), ties=changes.count(0),
                losses=sum(v < 0 for v in changes), min=min(changes), max=max(changes),
                late30_wins_with_loss_for_some_common_buyer=changed_sign,
                two30_losses=two_losers)


def signed(value):
    return f"{value:+d}".replace("-", "−")


def audited_lines(report):
    """Numbers reproduced in AUDIT.md, independent of the supplied Markdown."""
    extra = report["post_hoc"]
    main = report["stats"][24]["nominal"]["late30"]
    for j, n, r, base, alt, delta in extra["example_74123"]:
        yield f"| {j} | {n} | {r} | {base} | {alt} | {signed(delta)} |"
    yield (
        f"Với cùng bên trễ, có {extra['wins']} chênh lệch dương, {extra['ties']} bằng 0 "
        f"và {extra['losses']} âm. Khoảng chênh từ {signed(extra['min'])} "
        f"đến {signed(extra['max'])} nghìn đồng."
    )
    n_changed = len(extra["late30_wins_with_loss_for_some_common_buyer"])
    yield (f"Trong {main['wins']} lượt cải thiện điểm xấu nhất, {n_changed} lượt có ít nhất "
           "một bên mua mà nếu chính họ trễ thì phương án phòng ngừa kém hơn.")


def review(folder):
    protocol = (folder / "PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")
    ensure(sha256(protocol).hexdigest() == PROTOCOL, "Protocol version mismatch")
    plans, feasible = oracle()
    ensure(len(plans) == 576, "Incomplete oracle")
    detail, conclusion = stats(plans)
    post_hoc = same_buyer(plans)
    csv_bytes = (folder / "outputs.csv").read_bytes().replace(b"\r\n", b"\n")
    count = verify_csv(csv_bytes, plans)
    mutations = mutation_tests(csv_bytes, plans)
    report = dict(notice=NOTICE, python=sys.version.split()[0], protocol_sha256_lf=PROTOCOL,
                  outputs_sha256_lf=sha256(csv_bytes).hexdigest(), rows_equal=count,
                  feasible_per_budget=feasible, rejected_mutations=mutations, gate=conclusion,
                  stats=detail, post_hoc=post_hoc,
                  case_74123={k: plans[74123, 24, k] for k in ("nominal", "robust")})
    lines = (folder / "AUDIT.md").read_text(encoding="utf-8").splitlines()
    for expected in audited_lines(report):
        ensure(lines.count(expected) == 1, f"AUDIT.md requires exactly one line: {expected}")
    return report


def main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", required=True,
                        help="Regenerate the decisions and compare all fields")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable results")
    args = parser.parse_args()
    try:
        result = review(Path(__file__).resolve().parent)
    except OSError:
        parser.exit(1, "Không đọc được PROTOCOL.md, outputs.csv hoặc AUDIT.md.\n")
    except (ValueError, csv.Error, AssertionError) as exc:
        parser.exit(1, f"FAILED: {exc}\n")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return
    print(NOTICE)
    print(f"Đã kiểm {result['rows_equal']} dòng × 15 trường.")
    print(f"Đã phát hiện {result['rejected_mutations']} bản lỗi. Đảo thứ tự dòng vẫn khớp.")
    print("Hạt 74123, mỗi lần cùng một bên trễ 30 ngày.")
    print("Vốn theo đơn vị 10 triệu đồng. Điểm và chênh lệch tính bằng nghìn đồng.")
    print("| Bên trễ | Vốn danh nghĩa | Vốn phòng ngừa | Điểm danh nghĩa | Điểm phòng ngừa | Chênh |")
    print(*audited_lines(result), sep="\n")
    print(result["gate"])


if __name__ == "__main__":
    main()
