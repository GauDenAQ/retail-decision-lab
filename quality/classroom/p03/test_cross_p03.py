"""Independent review of the offline P03 lab, including non-dominant decisions."""

from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

from training.labs.p03 import cli, domain, grading
from training.labs.p03.answers import solution

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAB = ROOT / "training" / "labs" / "p03"
SOURCES = {
    "__init__.py": "abd79982a5d0a62e9a2d99a6ccfbd2c8c6e1d3bb3cd18ca99f7ec39e5082bf7c",
    "answers/__init__.py": "ef19f7d3e4bf079f6bd7b65e4521ef56220a54db2938a7f123ca7f8a476bdc17",
    "answers/solution.py": "655515379d92f011965020d77b1cf3c9c48a2e907b984e8bdb8201168c468598",
    "cli.py": "14187d1212ba5a005f541b3dbf35a3f442e501b05a7ff47b7f0d20930545edee",
    "domain.py": "9c57703a23d514f5b50c83ee98e4c49e5ad389263340f16f814471b2f1b7defd",
    "grading.py": "25c84d34de881e617467d929f25b39402c78307bc69112a2e5f1a39c0a40ae45",
}
SEEDS = (0, 42, 2147483647, *Random(32003).sample(range(101, 2147483647), 20))
MONTHS = (3, 6, 12)
SCALE = 365 * 10000
FIELDS = ("product_k", "internal_k", "net_k", "reserve_k", "bonus_cost_k", "funding_k", "value_k")
KEEP = "KEEP"


def test_p03_reviewed_source_revision():
    assert Path(cli.__file__).resolve() == LAB / "cli.py"
    assert Path(domain.__file__).resolve() == LAB / "domain.py"
    assert Path(grading.__file__).resolve() == LAB / "grading.py"
    assert Path(solution.__file__).resolve() == LAB / "answers" / "solution.py"
    actual = {p: sha256((LAB / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              for p in SOURCES}
    assert actual == SOURCES, "P03 source changed. Repeat the cross-check before changing the pins."


@lru_cache(maxsize=None)
def elapsed(iso, months):
    """Walk the calendar. Stop at the matching day or last day of the target month."""
    cursor = date.fromisoformat(iso)
    wanted = cursor.day
    days = 0
    step = timedelta(days=1)
    while months > 0 or (cursor.day < wanted and (cursor + step).day != 1):
        cursor += step
        days += 1
        if cursor.day == 1:
            months -= 1
    return days


def independent_menu(case):
    """Use actual cash balances, not the pricing/term helpers of the owner."""
    assert case["disclaimer"] == NOTICE and case["basis"] == 365
    assert tuple(g["group"] for g in case["groups"]) == tuple("ABCDEF")
    assert [(t["months"], t["replacement_bp"], t["base_bp"]) for t in case["terms"]] == [
        (3, 600, 400), (6, 670, 455), (12, 735, 500)]
    total = sum(g["principal_k"] for g in case["groups"])
    assert [t["cap_k"] for t in case["terms"]] == [total * pct // 100 for pct in (35, 42, 32)]
    assert case["budget_k"] in [total * pct // 10000 for pct in (3, 4, 5)]
    menus = []
    for g in case["groups"]:
        menu = {KEEP: ((0,) * 7, (0, 0, 0))}
        principal = Decimal(g["principal_k"])
        before = principal * g["p0_pct"] / 100
        for offer in g["offers"]:
            months, bp = map(int, offer["code"].split("M+"))
            assert offer["months"] == months and offer["bonus_bp"] == bp
            assert 0 <= g["p0_pct"] <= offer["p1_pct"] <= 100
            days = elapsed(g["start"], months)
            after = principal * offer["p1_pct"] / 100
            extra = after - before
            diverted = min(Decimal(g["other_k"]), extra * g["internal_pct"] / 100)
            net = extra - diverted
            reserve = principal * bp * days
            cost = after * bp * days
            funding = net * {3: 200, 6: 215, 12: 235}[months] * days
            # Keep exact numerators for all reported fields until displaying metrics.
            amounts = (extra * SCALE, diverted * SCALE, net * SCALE,
                       reserve, cost, funding, funding - cost)
            assert all(x == int(x) for x in amounts)
            menu[offer["code"]] = (tuple(map(int, amounts)),
                                   tuple(int(principal) if m == months else 0 for m in MONTHS))
        assert set(menu) == {KEEP} | {f"{m}M+{b}" for m in MONTHS for b in (10, 25)}
        menus.append(menu)
    return menus


def triples(menus):
    """343 rows per side, with all feasible and infeasible combinations retained."""
    rows = []
    for plan in product(*(list(menu.values()) for menu in menus)):
        amounts, used = zip(*plan)
        rows.append((sum(row[6] for row in amounts), sum(row[3] for row in amounts),
                     *map(sum, zip(*used))))
    assert len(rows) == 343
    return rows


@lru_cache(maxsize=None)
def census(seed):
    c = domain.make_case(seed)
    menu = independent_menu(c)
    first = triples(menu[:3])
    second = triples(menu[3:])
    budget = SCALE * c["budget_k"]
    cap3, cap6, cap12 = [t["cap_k"] for t in c["terms"]]
    best = count = 0
    for v, r, x, y, z in first:
        for w, s, a, b, d in second:
            if r+s <= budget and x+a <= cap3 and y+b <= cap6 and z+d <= cap12:
                count += 1
                best = max(best, v+w)
    assert best > 0
    return best, count


def form(c, codes):
    assert len(codes) == 6
    return dict(case_id=c["case_id"], disclaimer=NOTICE, decisions=[
        dict(group=k, choice=v) for k, v in zip("ABCDEF", codes)
    ])


def reconcile(c, sub, report):
    assert sub["case_id"] == c["case_id"] and sub["disclaimer"] == NOTICE
    assert sorted(q["group"] for q in sub["decisions"]) == list("ABCDEF")
    choices = {q["group"]: q["choice"] for q in sub["decisions"]}
    amounts, used = zip(*(row[choices[k]] for k, row in zip("ABCDEF", independent_menu(c))))
    ledger = tuple(map(sum, zip(*amounts)))
    loads = tuple(map(sum, zip(*used)))
    over_budget = ledger[3] > c["budget_k"] * SCALE
    over_terms = [m for m, u, t in zip(MONTHS, loads, c["terms"]) if u > t["cap_k"]]
    best, _ = census(c["seed"])
    score = 0 if over_budget or over_terms else max(0, 100 * ledger[6] // best)
    assert report["disclaimer"] == NOTICE
    assert type(report["score"]) is int and report["score"] == score
    assert report["passed"] is (score >= 80)
    assert type(report["feedback"]) is list and report["feedback"]
    if over_budget:
        assert "ngân sách" in " ".join(report["feedback"])
    for m in over_terms:
        assert f"kỳ {m} tháng" in " ".join(report["feedback"])
    numbers = dict(zip(FIELDS, ledger), optimum_k=best)
    actual = report["metrics"]
    assert actual["used_k"] == {str(m): n for m, n in zip(MONTHS, loads)}
    for key, numerator in numbers.items():
        assert Decimal(str(actual[key])) == round(Decimal(numerator) / SCALE, 6), key
    return ledger[6], best, over_budget, over_terms


def test_p03_census_includes_dominated_actions():
    assert len(set(SEEDS)) == 23
    assert sum(census(seed)[1] for seed in SEEDS) == 64094
    assert census(42)[1] == 2393
    assert elapsed("2024-01-31", 12) == 366
    assert elapsed("2024-02-29", 12) == 365
    assert elapsed("2024-08-31", 6) == 181
    assert elapsed("2025-01-31", 3) == 89


@pytest.mark.parametrize("seed", [0, 42])
def test_p03_isolated_cashflows_all_offers(seed):
    case = domain.make_case(seed)
    for i, group in enumerate(case["groups"]):
        for offer in group["offers"]:
            codes = [KEEP] * 6
            codes[i] = offer["code"]
            sub = form(case, codes)
            report = grading.grade(case, sub)
            reconcile(case, sub, report)
            m = report["metrics"]
            if group["group"] == "F":
                assert m["product_k"] == m["internal_k"] == m["net_k"] == 0
                assert m["value_k"] == -m["reserve_k"] < 0
                reject(report)
            if seed == 0 and i == 1 and offer["bonus_bp"] == 25:
                assert m["internal_k"] == 25000
            if seed == 42 and i == 1:
                assert m["internal_k"] == 0


@pytest.mark.parametrize("seed", SEEDS)
def test_p03_sample_and_independent_decisions(seed):
    c = domain.make_case(seed)
    pristine = deepcopy(c)
    answer = solution.solve(c)
    answer["decisions"].reverse()
    result = grading.grade(c, answer)
    actual, best, budget_bad, term_bad = reconcile(c, answer, result)
    assert actual == best and not budget_bad and not term_bad
    assert result["score"] == 100
    # A separate choice for each group, mixing terms and including negative returns.
    rng = Random(seed + 13)
    codes = [rng.choice(list(menu)) for menu in independent_menu(c)]
    for selected in [codes, [KEEP]*6, [KEEP]*5 + ["3M+10"]]:
        trial = form(c, selected)
        saved = deepcopy(trial)
        report = grading.grade(c, trial)
        reconcile(c, trial, report)
        assert trial == saved
    assert c == pristine


@pytest.mark.parametrize("seed,plan,points,over,terms", [
    (642748700, "KEEP 12M+10 KEEP KEEP 6M+10 KEEP", 79, False, []),
    (153657074, "6M+10 KEEP 12M+10 3M+25 6M+10 KEEP", 80, False, []),
    (42, "KEEP KEEP 3M+10 6M+10 12M+10 3M+25", 80, False, []),
    (0, "3M+10 6M+10 12M+10 12M+10 3M+10 KEEP", 82, False, []),
    (42, "KEEP 6M+10 12M+10 KEEP 6M+10 KEEP", 0, True, []),
    (1562661647, "3M+10 3M+10 6M+10 3M+10 6M+10 KEEP", 0, False, [3]),
    (1821473061, "6M+10 6M+10 6M+10 12M+10 6M+10 KEEP", 0, False, [6]),
    (0, "KEEP KEEP 12M+10 12M+10 12M+10 KEEP", 0, False, [12]),
    (1562661647, "12M+25 6M+25 12M+25 3M+10 6M+10 KEEP", 0, True, []),
    (42, "12M+25 12M+25 12M+25 12M+25 12M+25 12M+25", 0, True, [12]),
])
def test_p03_boundary_and_false_winners(seed, plan, points, over, terms):
    c = domain.make_case(seed)
    sub = form(c, plan.split())
    with patch.object(solution, "solve", side_effect=AssertionError("grading loaded solve")):
        report = grading.grade(c, sub)
    value, best, broken, excess = reconcile(c, sub, report)
    assert (report["score"], broken, excess) == (points, over, terms)
    if terms or over:
        assert value * 5 > best * 4  # would pass if a hard limit was discarded
    if seed == 42 and over and not terms:
        assert report["metrics"]["reserve_k"] == 364.054795
        assert report["metrics"]["bonus_cost_k"] < 364
    if seed == 42 and not over:
        assert report["metrics"]["reserve_k"] == c["budget_k"]
    if seed == 0 and not terms:
        assert report["metrics"]["used_k"]["12"] == c["terms"][2]["cap_k"]
    if seed in (642748700, 153657074):
        assert abs(value * 100 - 80 * best) * 100 < best


def reject(report):
    assert report["score"] == 0 and report["passed"] is False
    assert report["feedback"] and report["disclaimer"] == NOTICE


def test_p03_one_edit_cannot_hide_a_missing_or_invalid_choice():
    c = domain.make_case(42)
    good = solution.solve(c)
    for i in range(6):
        no_row = deepcopy(good)
        del no_row["decisions"][i]
        reject(grading.grade(c, no_row))
        for field, bad in (("choice", None), ("choice", "KEEP "), ("choice", False),
                           ("choice", []), ("group", "ABCDEF"[i-1]), ("group", {}), ("value_k", 1)):
            forged = deepcopy(good)
            forged["decisions"][i][field] = bad
            reject(grading.grade(c, forged))
    reject(grading.grade(c, {**good, "score": 100}))
    reject(grading.grade(c, {**good, "case_id": domain.make_case(0)["case_id"]}))
    reject(grading.grade(c, {**good, "disclaimer": ""}))
    reject(grading.grade(c, domain.submission(c)))


def test_p03_altered_input_even_with_new_digest():
    original = domain.make_case(42)
    for keys, value in [
        (("groups", 0, "principal_k"), 200000), (("groups", 2, "internal_pct"), 0),
        (("groups", 4, "offers", 4, "p1_pct"), 100), (("terms", 1, "cap_k"), 999999),
        (("terms", 2, "base_bp"), 0), (("budget_k",), 99999), (("seed",), True),
        (("basis",), 366), (("groups", 0, "start"), "2024-02-01"),
    ]:
        changed = deepcopy(original)
        del changed["case_id"]
        target = changed
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        wire = json.dumps(changed, separators=(",", ":"), ensure_ascii=True, sort_keys=True)
        changed["case_id"] = sha256(wire.encode("ascii")).hexdigest()
        assert changed["case_id"] != original["case_id"]
        sub = dict(solution.solve(original), case_id=changed["case_id"])
        reject(grading.grade(changed, sub))


def invoke(code, *args):
    result = subprocess.run([sys.executable, "-S", "-B", "-m", "training.labs.p03.cli", *map(str, args)],
                            capture_output=True, cwd=ROOT, check=False, timeout=10)
    assert result.returncode == code and result.stderr == b"", result.stderr
    report = json.loads(result.stdout.decode("utf-8"))
    assert report["disclaimer"] == NOTICE
    if code == 1:
        reject(report)
    return report


def test_p03_cli_modified_sample_and_malformed_files():
    with TemporaryDirectory(dir=HERE, prefix="p03 kiểm tra ") as folder:
        root = Path(folder)
        c, s, a = (root / x for x in ("case.json", "submission.json", "answer.json"))
        invoke(0, "new", "--seed", 42, "--out", root)
        assert set(root.iterdir()) == {c, s}
        case = json.loads(c.read_bytes())
        assert all(d["choice"] is None for d in json.loads(s.read_bytes())["decisions"])
        invoke(1, "grade", "--case", c, "--submission", s)
        invoke(0, "solve", "--case", c, "--out", a)
        raw = a.read_bytes()
        answer = json.loads(raw)
        report = invoke(0, "grade", "--case", c, "--submission", a)
        reconcile(case, answer, report)
        assert report["score"] == 100
        # One valid code substitution pushes an otherwise optimal submission above budget.
        altered = deepcopy(answer)
        next(row for row in altered["decisions"] if row["group"] == "F")["choice"] = "3M+10"
        s.write_text(json.dumps(altered), encoding="utf-8-sig")
        report = invoke(1, "grade", "--case", c, "--submission", s)
        _, _, over, _ = reconcile(case, altered, report)
        assert over
        assert report["metrics"]["reserve_k"] == 390.876712
        assert report["metrics"]["bonus_cost_k"] == 326.413425
        assert report["metrics"]["value_k"] == 698.899616
        duplicate = raw.replace(b'"choice":', b'"choi\\u0063e": "KEEP", "choice":', 1)
        assert duplicate != raw and json.loads(duplicate) == answer
        for bad in (duplicate, raw[:-3], raw+b" 1", b"\xff", b"[", b"null", b"NaN",
                    raw + b" " * (65537 - len(raw)), b"{" + b'"score":100}', b'{"choice":0.0}'):
            s.write_bytes(bad)
            invoke(1, "grade", "--case", c, "--submission", s)
        s.write_bytes(raw + b" " * (65536 - len(raw)))
        assert invoke(0, "grade", "--case", c, "--submission", s)["score"] == 100
        invoke(1, "new", "--seed", 42, "--out", root)
        invoke(1, "solve", "--case", c, "--out", a)
        assert a.read_bytes() == raw and json.loads(c.read_bytes()) == case
        for bad in (b"{}", b"null", c.read_bytes()[:-20],
                    json.dumps({**case, "seed": True}).encode(),
                    json.dumps({**case, "budget_k": 365}).encode(),
                    json.dumps({**case, "schema": "rdl.p03.v2"}).encode()):
            c.write_bytes(bad)
            invoke(1, "grade", "--case", c, "--submission", a)
        invoke(1, "solve", "--case", c, "--out", root / "unexpected.json")
        assert not (root / "unexpected.json").exists()


def flag_args(name, value, joined):
    return [f"--{name}={value}"] if joined else [f"--{name}", str(value)]


@pytest.mark.parametrize("command,duplicate,other", [
    ("new", "seed", "out"), ("new", "out", "seed"),
    ("grade", "case", "submission"), ("grade", "submission", "case"),
    ("solve", "case", "out"), ("solve", "out", "case"),
])
@pytest.mark.parametrize("left,right", list(product((False, True), repeat=2)))
def test_p03_repeated_flag_before_io(command, duplicate, other, left, right):
    # Same value, different values, and help interrupting either form must all fail.
    # Trap the actual work instead of accepting an unrelated missing-file error.
    with ExitStack() as traps:
        for obj, name in [(cli, "make_case"), (cli, "read_json"), (cli, "_save"),
                          (cli, "grade"), (solution, "solve"), (Path, "mkdir"), (Path, "open")]:
            traps.enter_context(patch.object(obj, name, side_effect=AssertionError(name)))
        for second, help_args in [("42", []), ("0", []), ("0", ["--help"]), ("42", ["-h"])]:
            argv = [command, *flag_args(duplicate, "42", left), *help_args,
                    *flag_args(other, "42", not left), *flag_args(duplicate, second, right)]
            with redirect_stdout(StringIO()) as out:
                code = cli.main(argv)
            assert code == 1
            report = json.loads(out.getvalue())
            reject(report)
            assert "lặp" in " ".join(report["feedback"])


def test_p03_help_aliases_and_valid_help():
    for argv in (["--help", "-h"], ["new", "-hh"], ["grade", "-h", "--help"],
                 ["solve", "--help", "--help"], ["-h", "grade", "--help"]):
        result = invoke(1, *argv)
        assert "lặp" in " ".join(result["feedback"])
    for argv in (["-h"], ["new", "--help"], ["grade", "-h"], ["solve", "--help"]):
        with redirect_stdout(StringIO()) as out, pytest.raises(SystemExit) as exit_info:
            cli.main(argv)
        assert exit_info.value.code == 0 and "usage:" in out.getvalue()


def test_p03_actual_files_repeated_flags_never_choose_last_or_write():
    with TemporaryDirectory(dir=HERE, prefix="p03 lặp = ") as tmp:
        root = Path(tmp)
        case, blank, answer = [root / f for f in ("case.json", "submission.json", "answer.json")]
        invoke(0, "new", "--seed=42", f"--out={root}")
        invoke(0, "solve", "--case", case, f"--out={answer}")
        assert invoke(0, "grade", f"--case={case}", "--submission", answer)["score"] == 100
        invoke(1, "grade", "--case", case, "--submission", blank)
        original = {p.name: p.read_bytes() for p in root.iterdir()}
        fresh = root / "unintended"
        cases = [
            ("grade", "submission", blank, answer, ["--case", case]),
            ("grade", "case", blank, case, ["--submission", answer]),
            ("new", "seed", 0, 42, ["--out", fresh]),
            ("new", "out", root, fresh, ["--seed", 42]),
            ("solve", "case", blank, case, ["--out", fresh / "answer.json"]),
            ("solve", "out", blank, fresh / "answer.json", ["--case", case]),
        ]
        for command, key, first, last, other in cases:
            for left, right in product((False, True), repeat=2):
                args = [command, *flag_args(key, first, left), *other, *flag_args(key, last, right)]
                result = invoke(1, *args)
                assert "lặp" in " ".join(result["feedback"])
                assert set(p.name for p in root.iterdir()) == set(original)
                assert all((root / name).read_bytes() == raw for name, raw in original.items())
