"""Independent oracles, arithmetic boundaries and full command-line replay for P03."""

from copy import deepcopy
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import cli
from .answers.solution import solve
from .domain import DISCLAIMER, MAX_SEED, KEEP, canonical, checked_case, make_case, submission
from .grading import grade, optimum, points, price, term_days

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def form(case, **selected):
    return submission(case, {g["group"]: selected.get(g["group"], KEEP) for g in case["groups"]})


def oracle_42(case):
    """Include even dominated offers. Independently tabulated elapsed days for the six dates."""
    days = [(90, 182, 366), (91, 182, 366), (90, 182, 365),
            (91, 181, 365), (89, 181, 365), (90, 182, 365)]
    menus = []
    for row, elapsed in zip(case["groups"], days):
        p = row["principal_k"]
        baseline = p * row["p0_pct"] // 100
        options = [(0, 0, 0, 0, 0)]
        for offer in row["offers"]:
            j = [3, 6, 12].index(offer["months"])
            renewed = p * offer["p1_pct"] // 100
            internal = min(row["other_k"], (renewed - baseline) * row["internal_pct"] // 100)
            margin = [200, 215, 235][j]
            objective = ((renewed - baseline - internal) * margin
                         - renewed * offer["bonus_bp"]) * elapsed[j]
            booked = p * offer["bonus_bp"] * elapsed[j]
            principal = [0, 0, 0]
            principal[j] = p
            options.append((objective, booked, *principal))
        menus.append(options)
    limits = [case["budget_k"] * 3_650_000] + [t["cap_k"] for t in case["terms"]]
    best = count = 0
    for plan in product(*menus):
        count += 1
        value, *usage = map(sum, zip(*plan))
        if all(q <= cap for q, cap in zip(usage, limits)):
            best = max(best, value)
    return count, Fraction(best, 3_650_000)


class TestP03Numbers(unittest.TestCase):
    def setUp(self):
        self.case = make_case(42)

    def test_all_117649_plans(self):
        count, expected = oracle_42(self.case)
        self.assertEqual(count, 7**6)
        self.assertEqual(optimum(self.case), expected)
        result = grade(self.case, solve(self.case))
        self.assertEqual(result["metrics"]["value_k"], round(float(expected), 6))
        self.assertEqual(result["score"], 100)

    def test_calendar_and_manual_cashflows(self):
        for d, m, result in [("2024-01-31", 3, 90), ("2024-02-29", 12, 365),
                             ("2023-11-30", 3, 91), ("2024-01-31", 12, 366),
                             ("2025-01-31", 3, 89), ("2024-08-31", 6, 181)]:
            self.assertEqual(term_days(d, m), result)
        g, t = self.case["groups"][0], self.case["terms"][0]
        p = price(g, t, g["offers"][0], 365)
        self.assertEqual([p[x] for x in ("product_k", "internal_k", "net_k")],
                         [15000, 3000, 12000])
        self.assertEqual(p["reserve_k"], Fraction(9000, 365))
        self.assertEqual(p["bonus_cost_k"], Fraction(5850, 365))
        self.assertEqual(p["funding_k"], Fraction(21600, 365))
        self.assertEqual(p["value_k"], Fraction(15750, 365))
        self.assertEqual(price(dict(g, other_k=200), t, g["offers"][0], 365)["net_k"], 14800)
        zero = price(dict(g, other_k=20000, internal_pct=100), t, g["offers"][0], 365)
        self.assertEqual(zero["value_k"], -zero["bonus_cost_k"])
        self.assertEqual(price(g, t, g["offers"][0], 360)["reserve_k"], 25)

    def test_budget_on_full_principal_and_cap_separately(self):
        c = self.case
        report = grade(c, form(c, D="12M+25"))
        self.assertEqual(report["metrics"]["bonus_cost_k"], 320)
        self.assertEqual(report["metrics"]["reserve_k"], 400)
        self.assertEqual(c["budget_k"], 364)
        self.assertEqual(report["score"], 0)
        self.assertFalse(report["passed"])
        self.assertIn("ngân sách", report["feedback"][0])
        report = grade(c, form(c, B="3M+10", C="3M+10"))
        self.assertLess(report["metrics"]["reserve_k"], c["budget_k"])
        self.assertIn("trần gốc", report["feedback"][0])
        self.assertFalse(report["passed"])
        self.assertEqual(report["score"], 0)

    def test_keep_and_auto_renew(self):
        c = self.case
        keep = grade(c, form(c))
        self.assertEqual(keep["score"], 0)
        self.assertEqual(keep["metrics"]["reserve_k"], 0)
        auto = grade(c, form(c, F="3M+10"))
        self.assertEqual(auto["metrics"]["product_k"], 0)
        self.assertLess(auto["metrics"]["value_k"], 0)
        self.assertEqual(auto["score"], 0)

    def test_passing_boundary_on_actual_decisions(self):
        c = self.case
        below = grade(c, form(c, C="3M+10", D="6M+25", E="6M+10"))
        at = grade(c, form(c, C="3M+10", D="6M+10", E="12M+10", F="3M+25"))
        self.assertEqual((below["score"], below["passed"]), (79, False))
        self.assertEqual((at["score"], at["passed"]), (80, True))

    def test_exact_boundaries_on_small_custom_instance(self):
        c = deepcopy(self.case)
        c["basis"] = 360
        c["groups"] = c["groups"][:1]
        c["groups"][0]["offers"] = c["groups"][0]["offers"][:1]
        prior = Fraction(0)
        for budget in (0, 24, 25, 26):
            c["budget_k"] = budget
            optimal = optimum(c)
            self.assertGreaterEqual(optimal, prior)
            self.assertEqual(optimal, Fraction(175, 4) if budget >= 25 else 0)
            prior = optimal
        c["terms"][0]["cap_k"] = 99999
        self.assertEqual(optimum(c), 0)
        c["terms"][0]["cap_k"] = 100000
        self.assertEqual(optimum(c), Fraction(175, 4))
        self.assertEqual(points(0, 0), 100)
        self.assertEqual(points(-1, 0), 0)
        self.assertEqual(points(Fraction(799999, 10000), 100), 79)
        self.assertEqual(points(80, 100), 80)
        self.assertEqual(points(1, 3), 33)

    def test_various_seeds(self):
        for seed in (0, 1, 2, 3, 7, 11, 42, 79, 500, 12345, MAX_SEED):
            with self.subTest(seed=seed):
                c = make_case(seed)
                before = deepcopy(c)
                r = solve(c)
                self.assertEqual(grade(c, r)["score"], 100)
                self.assertGreater(optimum(c), 0)
                r["decisions"].reverse()
                self.assertTrue(grade(c, r)["passed"])
                self.assertEqual(c, before)
                self.assertEqual(c, make_case(seed))

    def test_regeneration_not_just_checksum(self):
        for bad in (True, 0.0, -1, MAX_SEED+1, None, "42"):
            with self.assertRaises(ValueError):
                make_case(bad)
        for field, value in [("seed", True), ("budget_k", 999999), ("basis", 360),
                             ("default", 42), ("schema", "other")]:
            forged = dict(self.case, **{field: value})
            del forged["case_id"]
            forged["case_id"] = sha256(canonical(forged)).hexdigest()
            with self.assertRaises(ValueError):
                checked_case(forged)
        c = make_case(1)
        c["seed"] = True
        with self.assertRaises(ValueError):
            checked_case(c)

    def test_malformed_and_wrong_case(self):
        c = self.case
        valid = solve(c)
        bad_rows = [[], "A", None, {}, valid["decisions"][:-1],
                    valid["decisions"]+[valid["decisions"][0]]]
        for bad in [None, {}, dict(group="A", choice=True), dict(group=[], choice="KEEP"),
                    dict(group="A", choice=["KEEP"]), dict(group="Z", choice="KEEP"),
                    dict(group="A", choice="3M+11"), dict(group="A", choice="KEEP", score=100)]:
            bad_rows.append([bad] + valid["decisions"][1:])
        for raw in [None, [], {}, solve(make_case(0)), dict(valid, score=100),
                    dict(valid, disclaimer=""), submission(c),
                    *(dict(valid, decisions=x) for x in bad_rows)]:
            result = grade(c, raw)
            self.assertIs(result["passed"], False)
            self.assertEqual(result["score"], 0)
            self.assertTrue(result["feedback"])

    def test_grader_independent_from_answer(self):
        with patch("training.labs.p03.answers.solution.solve", side_effect=AssertionError):
            report = grade(self.case, form(self.case, A="3M+10"))
            self.assertGreater(report["metrics"]["optimum_k"], 0)
            self.assertEqual(report["score"], 5)


class TestP03Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(dir=HERE, prefix="p03 thử ")
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.case = self.folder / "case.json"
        self.sub = self.folder / "submission.json"

    def call(self, expected, *params):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        command = [sys.executable, "-m", "training.labs.p03.cli", *map(str, params)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, env=env, timeout=10)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertEqual(result.stderr, b"")
        value = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(value["disclaimer"], DISCLAIMER)
        if params[0] == "grade" or expected:
            self.assertIs(value["passed"], expected == 0)
            self.assertEqual(value["score"] >= 80, expected == 0)
            self.assertTrue(value["feedback"])
        return value

    def test_end_to_end(self):
        args = ["new", "--seed", 42, "--out", self.folder]
        self.call(0, *args)
        blank = json.loads(self.sub.read_text(encoding="utf-8"))
        self.assertTrue(all(r["choice"] is None for r in blank["decisions"]))
        self.assertEqual(set(p.name for p in self.folder.iterdir()), {"case.json", "submission.json"})
        self.call(1, "grade", "--case", self.case, "--submission", self.sub)
        self.call(1, *args)
        path = self.folder / "answer.json"
        self.call(0, "solve", "--case", self.case, "--out", path)
        original = path.read_bytes()
        self.call(1, "solve", "--case", self.case, "--out", path)
        self.assertEqual(path.read_bytes(), original)
        result = self.call(0, "grade", "--case", self.case, "--submission", path)
        self.assertEqual(result["score"], 100)
        self.assertEqual(blank, json.loads(self.sub.read_text(encoding="utf-8")))
        changed = json.loads(original)
        changed["decisions"][0]["choice"] = KEEP
        self.sub.write_text(json.dumps(changed), encoding="utf-8-sig")
        partial = self.call(0, "grade", "--case", self.case, "--submission", self.sub)
        self.assertLess(partial["score"], 100)
        forged = make_case(42)
        forged["groups"][0]["offers"][0]["p1_pct"] += 1
        self.case.write_text(json.dumps(forged), encoding="utf-8")
        self.call(1, "grade", "--case", self.case, "--submission", path)
        self.call(1, "solve", "--case", self.case, "--out", self.folder / "other.json")
        self.assertFalse((self.folder / "other.json").exists())

    def test_bad_files_never_execute(self):
        self.call(0, "new", "--seed", 0, "--out", self.folder)
        marker = self.folder / "should-not-exist"
        for payload in (b"\xff", b"{}", b'{"a":1,"a":2}', b"NaN", b"1e9999", b"null",
                        b"["*2000+b"]"*2000, b"0"*65537, b"1"*5000,
                        f"open({str(marker)!r}, 'w')".encode()):
            self.sub.write_bytes(payload)
            self.call(1, "grade", "--case", self.case, "--submission", self.sub)
        self.assertFalse(marker.exists())
        self.case.write_bytes(b'{"schema":"wrong"}')
        self.call(1, "grade", "--case", self.case, "--submission", self.sub)

    def test_duplicate_key_in_an_otherwise_optimal_answer(self):
        self.call(0, "new", "--seed", MAX_SEED, "--out", self.folder)
        original = json.dumps(solve(make_case(MAX_SEED)))
        duplicate = original.replace('"choice":', '"choice": null, "choice":', 1)
        self.assertEqual(json.loads(original), json.loads(duplicate))
        self.sub.write_text(duplicate, encoding="utf-8")
        self.call(1, "grade", "--case", self.case, "--submission", self.sub)

    def test_cli_input_and_non_overwrite(self):
        for seed in ("-1", "1.5", "2147483648", "0x2a", "True"):
            self.call(1, "new", "--seed", seed, "--out", self.folder)
        self.call(1, "new", "--seed", "1", "--seed", "2", "--out", self.folder)
        self.call(1, "grade", "--case", self.case)
        self.call(1, "grade", "--case", self.case, "--submission", self.sub)
        self.sub.write_bytes(b"protected")
        self.call(1, "new", "--seed", 2, "--out", self.folder)
        self.assertEqual(self.sub.read_bytes(), b"protected")
        self.assertFalse(self.case.exists())

    def test_each_flag_and_mixed_spellings_fail_before_dispatch(self):
        def option(key, value, joined):
            return [f"--{key}={value}"] if joined else [f"--{key}", value]

        commands = {"new": ("seed", "out"), "grade": ("case", "submission"),
                    "solve": ("case", "out")}
        with patch.object(cli, "dispatch", side_effect=AssertionError("unexpected I/O")) as dispatch:
            for cmd, pair in commands.items():
                for key, other in (pair, pair[::-1]):
                    for a, b in product((False, True), repeat=2):
                        args = [cmd, *option(key, "0", a), "--" + other, "42",
                                *option(key, "42", b)]
                        with self.subTest(args=args), redirect_stdout(StringIO()) as capture:
                            self.assertEqual(cli.main(args), 1)
                            result = json.loads(capture.getvalue())
                            self.assertEqual(result["disclaimer"], DISCLAIMER)
                            self.assertIs(result["passed"], False)
                            self.assertEqual(result["score"], 0)
                            self.assertIn("lặp", result["feedback"][0])
            dispatch.assert_not_called()

    def test_repeats_cannot_hide_behind_help(self):
        for args in [("--help", "-h"), ("new", "-hh"), ("solve", "--help", "--help"),
                     ("grade", "--case=x", "--help", "--case", "y")]:
            with self.subTest(args=args):
                result = self.call(1, *args)
                self.assertIn("lặp", result["feedback"][0])
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_repeated_flags_do_not_replace_the_submission_or_write_files(self):
        answer = self.folder / "answer.json"
        self.call(0, "new", "--seed=42", "--out", self.folder)
        self.call(0, "solve", "--case", self.case, f"--out={answer}")
        self.call(0, "grade", f"--case={self.case}", f"--submission={answer}")
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        fresh = self.folder / "new"
        for args in [
            ("grade", "--case", self.case, "--submission", self.sub, "--submission", answer),
            ("grade", "--case", self.case, f"--submission={self.sub}", "--submission", answer),
            ("grade", "--case", fresh, f"--case={self.case}", "--submission", answer),
            ("new", "--seed=2147483648", "--seed", 42, "--out", fresh),
            ("new", "--seed", 42, "--out", fresh, f"--out={fresh}"),
            ("solve", "--case", self.case, f"--out={self.sub}", "--out", fresh / "new.json"),
            ("solve", "--case=", "--case", self.case, "--out", fresh / "new.json"),
        ]:
            with self.subTest(args=args):
                result = self.call(1, *args)
                self.assertEqual(result["score"], 0)
                self.assertIn("lặp", result["feedback"][0])
                self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})
