"""Cross-check the public lab. All expected numbers come from oracle.py."""
from collections import Counter

from training.labs.p02 import domain, grading
from training.labs.p02.answers import solution

from .oracle import (CODES, NOTICE, TEACHING, WORLDS, check, evaluate,
                     fingerprint, optima, score)

EXHAUSTIVE = (42, 0)


def same(observed, expected, context):
    """Require exact integer types, including when observed True equals 1."""
    if type(observed) is not type(expected):
        raise ValueError(f"{context} sai kiểu")
    if type(expected) is dict:
        check(observed.keys() == expected.keys(), f"{context} sai trường")
        for key in expected:
            same(observed[key], expected[key], f"{context}/{key}")
    elif observed != expected:
        raise ValueError(f"{context} thực tế {observed!r}, cần {expected!r}")


def checked_table(case):
    expected = evaluate(case)
    observed = grading.grid(case)
    same(observed, expected, str(case["seed"]))
    ref = {key: (base, floor) for key, base, floor in solution.candidates(case)}
    feasible = {code: (r["base_value"], r["robust_value"])
                for code, r in expected.items() if r["safe"]}
    check(ref == feasible, f'{case["seed"]}/tập ứng viên của bài giải')
    return expected


def check_grade(c, table, best, base, robust):
    submission = dict(disclaimer=NOTICE, case_id=c["case_id"], base=base, robust=robust)
    total, passed, earned = score(table, best, base, robust)
    result = grading.grade(c, submission)
    context = f'{c["seed"]}/{base}/{robust}'
    for key, expected in (("score", total), ("passed", passed), ("keep_d", 0), ("disclaimer", NOTICE)):
        same(result[key], expected, context + "/" + key)
    for field, menu in (("base", base), ("robust", robust)):
        row = table[menu]
        expected = dict(menu=menu, value_d=row[field + "_value"], optimum_d=best[field],
                        points=earned[field], ledgers={w: row[w] for w in WORLDS})
        same(result["metrics"][field], expected, context + "/" + field)
    return total


def scan_pairs(c, table, best):
    """Send every syntactically valid pair to the actual, unmodified grader."""
    histogram = Counter()
    rejected = 0
    for a in CODES:
        for b in CODES:
            total = check_grade(c, table, best, a, b)
            histogram[total] += 1
            rejected += not (table[a]["safe"] and table[b]["safe"])
    return dict(pairs=sum(histogram.values()), budget_rejections=rejected,
                passed=sum(n for points, n in histogram.items() if points >= 80),
                at_79=histogram[79], at_80=histogram[80], at_100=histogram[100])


def review():
    records = {}
    exhaustive = {}
    samples = {}
    feasible = 0
    for seed in TEACHING:
        c = domain.make_case(seed)
        table = checked_table(c)
        best = optima(table)
        answer = solution.solve(c)
        check(answer["case_id"] == c["case_id"] and answer["disclaimer"] == NOTICE, "Bài mẫu")
        result = check_grade(c, table, best, answer["base"], answer["robust"])
        check(result == 100, f"Đáp án mẫu đề {seed}")
        records[str(seed)] = [c["case_id"], fingerprint(table)]
        count = sum(item["safe"] for item in table.values())
        feasible += count
        if seed in EXHAUSTIVE:
            exhaustive[str(seed)] = scan_pairs(c, table, best)
        if seed in (*EXHAUSTIVE, TEACHING[-1]):
            samples[str(seed)] = dict(
                customers=sum(g["count"] for g in c["groups"]),
                feasible=count, base=answer["base"], robust=answer["robust"],
                best_base_d=best["base"], best_floor_d=best["robust"],
                current_book_d=table["KEEP"]["base"]["current_book_d"])
    return dict(disclaimer=NOTICE, scope="Hạt tự học 0–100 và 2147483647",
                unit="đồng mô phỏng trên cả danh mục trong 12 tháng",
                cases=len(records), menus=len(CODES)*len(records),
                ledgers=len(records)*len(CODES)*len(WORLDS), feasible=feasible,
                cases_and_ledgers_sha256=fingerprint(records), samples=samples,
                exhaustive_grades=exhaustive)


def inspect(seed):
    c = domain.make_case(seed)
    table = checked_table(c)
    return dict(disclaimer=NOTICE, seed=seed,
                unit="đồng mô phỏng trên cả danh mục trong 12 tháng",
                optima=optima(table), table=table)
