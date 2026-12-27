"""Standard-library P04 practice tests. No access to production or study datasets."""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.labs.p04 import cli
from training.labs.p04.answers.solution import solve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def independent_options(p):
    """Decimal arithmetic, independent of the integer grader's recurrence."""
    def rnd(x):
        return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    options = [(0, 0, 0, 0)]
    if not p["eligible"]:
        return options
    options.append((0, 0, 1, p["info_k"] - 12))
    for multiplier, extra in (("0.2", 0), ("0.5", 100)):
        change = int(Decimal(multiplier)*p["old_k"])
        if change > p["room_k"]:
            continue
        drawn = rnd(Decimal(change) * p["draw_bp"] * p["use_bp"] / 10**8)
        ead = rnd(Decimal(".31") * change + Decimal(".69") * drawn)
        capital = rnd(Decimal(".12") * ead)
        loss = rnd(Decimal(".48") * (p["pd_bp"]+extra) * ead / 10000)
        value = rnd(Decimal(".083") * drawn) - rnd(Decimal(".1") * capital) - 9 - loss
        options.append((capital, loss, 0, value))
    return options


def oracle(case):
    """Enumerate all 98,304 legal action tuples before imposing common constraints."""
    groups = [[j for j, p in enumerate(case["profiles"]) if p["region"] == region]
              for region in ("A", "B", "C")]
    best = count = 0
    for rows in product(*(independent_options(p) for p in case["profiles"])):
        count += 1
        k, loss, reviews, value = map(sum, zip(*rows))
        if k > 1800 or loss > 165 or reviews > 2:
            continue
        if all(sum(rows[j][0] for j in block) <= 780 for block in groups):
            best = max(best, value)
    return count, best


def answered(case, **updates):
    return cli.submission(case, {p["id"]: updates.get(p["id"], "keep") for p in case["profiles"]})


class P04Classroom(unittest.TestCase):
    def setUp(self):
        self.case = cli.make_case(42)

    def test_independent_oracle_and_reference(self):
        for seed in (0, 42, 2147483647):
            c = cli.make_case(seed)
            n, target = oracle(c)
            self.assertEqual(n, 98304)
            self.assertEqual(target, cli.optimum(c))
            actions = solve(c, cli.menu)
            answer = cli.submission(c, actions)
            answer["decisions"].reverse()
            out = cli.grade(c, answer)
            self.assertEqual(out["score"], 100)
            self.assertEqual(out["totals"]["net_k"], target)
            self.assertTrue(out["passed"])

    def test_action_cashflows_and_rounding(self):
        for seed in (1, 5, 42, 190, 2026, cli.MAX_SEED):
            c = cli.make_case(seed)
            for p in c["profiles"]:
                self.assertEqual(list(cli.menu(p, c["terms"]).values()), independent_options(p))
        self.assertEqual(cli.rounded(124999), 12)
        self.assertEqual(cli.rounded(125000), 13)
        self.assertEqual(cli.menu(self.case["profiles"][0], self.case["terms"])["low"],
                         (301, 36, 0, 85))

    def test_rubric_and_no_answer_dependency(self):
        c = self.case
        for kwargs, expected in [
            ({}, 0),
            (dict(H02="low", H03="low", H05="low", H06="high", H07="review",
                  H08="low", H09="review"), 79),
            (dict(H02="low", H03="low", H05="low", H06="high", H07="review", H08="review"), 80)
        ]:
            with patch("training.labs.p04.answers.solution.solve", side_effect=AssertionError):
                out = cli.grade(c, answered(c, **kwargs))
            self.assertEqual(out["score"], expected)
            self.assertIs(out["passed"], expected >= 80)

    def test_hard_limits(self):
        c = self.case
        for kwargs, reason in [
            (dict(H01="high", H02="high", H03="high"), "Vốn tổng"),
            (dict(H01="high", H04="low"), "Vốn vùng A"),
            (dict(H01="high", H02="high"), "EL"),
            (dict(H01="review", H02="review", H09="review"), "Lượt rà soát"),
            (dict(H08="high"), "H08"), (dict(H09="low"), "H09"),
            (dict(H10="review"), "H10"), (dict(H01=True), "H01"),
            (dict(H01=["keep", "low"]), "H01")]:
            out = cli.grade(c, answered(c, **kwargs))
            self.assertEqual(out["score"], 0)
            self.assertFalse(out["passed"])
            self.assertIn(reason, out["feedback"])

    def test_exact_threshold_and_one_above(self):
        examples = [
            (15, dict(H01="high", H02="high", H03="low", H06="low", H08="low"),
             "capital_k", 1800, ""),
            (166, dict(H03="high", H04="low", H05="high", H07="low"),
             "capital_k", 1801, "Vốn tổng"),
            (42, dict(H05="high", H06="high", H07="low"), "loss_k", 165, ""),
            (42, dict(H05="low", H07="high"), "loss_k", 166, "EL"),
            (0, dict(H04="high", H07="high"), "region_k", 780, ""),
            (3, dict(H03="high"), "region_k", 781, "Vốn vùng C"),
            (42, dict(H01="review", H02="review"), "reviews", 2, ""),
            (42, dict(H01="review", H02="review", H03="review"), "reviews", 3, "Lượt rà soát"),
        ]
        for seed, choices, field, expected, violation in examples:
            c = cli.make_case(seed)
            report = cli.grade(c, answered(c, **choices))
            actual = report["totals"][field]
            self.assertEqual(max(actual.values()) if field == "region_k" else actual, expected)
            if violation:
                self.assertEqual(report["score"], 0)
                self.assertIn(violation, report["feedback"])
            else:
                self.assertIn("optimum_k", report)

    def test_duplicate_missing_untrusted_fields(self):
        c = self.case
        for change in [lambda d: d.update(score=100),
                       lambda d: d["decisions"][0].update(net_k=99999),
                       lambda d: d["decisions"].pop(),
                       lambda d: d["decisions"][1].update(id="H01", action="review"),
                       lambda d: d["decisions"][2].update(id="H00"),
                       lambda d: d.update(decisions=None), lambda d: d.pop("disclaimer")]:
            answer = answered(c, H01="low")
            change(answer)
            self.assertFalse(cli.grade(c, answer)["passed"])

    def test_forged_and_invalid_cases(self):
        c = self.case
        for change in [lambda d: d["limits"].update(capital_k=10**6),
                       lambda d: d["profiles"][0].update(eligible=1),
                       lambda d: d["profiles"][1].update(pd_bp=0),
                       lambda d: d.update(version="RDL-30.P04.v999"),
                       lambda d: d.update(seed=False),
                       lambda d: d["profiles"].pop()]:
            forged = deepcopy(c)
            change(forged)
            forged.pop("case_sha256")
            forged["case_sha256"] = sha256(cli.canonical(forged)).hexdigest()
            out = cli.grade(forged, answered(forged))
            self.assertEqual(out["score"], 0)
            self.assertFalse(out["passed"])
        for bad in [None, {}, [], "x", {"seed": 1.0}]:
            self.assertFalse(cli.grade(bad, {})["passed"])
        self.assertFalse(cli.grade(c, answered(cli.make_case(43)))["passed"])
        for seed in (False, None, -1, 2**31, 42., "42"):
            with self.assertRaises(ValueError):
                cli.make_case(seed)

    def invoke(self, code, *args):
        proc = subprocess.run([sys.executable, "-B", "-m", "training.labs.p04.cli", *map(str, args)],
                              cwd=ROOT, capture_output=True, timeout=10, check=False)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertFalse(proc.stderr)
        report = json.loads(proc.stdout.decode("utf8"))
        self.assertEqual(report["disclaimer"], cli.NOTICE)
        self.assertTrue(report["feedback"])
        if code == 1:
            self.assertIs(report["passed"], False)
            self.assertIn(report["score"], range(80))
        return report

    def test_cli_lifecycle_and_collision(self):
        with TemporaryDirectory(dir=HERE) as tmp:
            folder = Path(tmp) / "Thực hành 04"
            case, blank, answer = (folder / name for name in ("case.json", "submission.json", "answer.json"))
            self.invoke(0, "new", "--seed", 42, "--out", folder)
            self.assertEqual(set(folder.iterdir()), {case, blank})
            self.assertEqual(cli.read_json(case), self.case)
            self.assertTrue(all(r["action"] is None for r in cli.read_json(blank)["decisions"]))
            self.invoke(1, "grade", "--case", case, "--submission", blank)
            before = [p.read_bytes() for p in (case, blank)]
            self.invoke(1, "new", "--seed", 4, "--out", folder)
            self.invoke(1, "solve", "--case", case, "--out", blank)
            self.invoke(1, "solve", "--case", case, "--out", case)
            self.invoke(0, "solve", "--case", case, "--out", answer)
            self.assertEqual(before, [p.read_bytes() for p in (case, blank)])
            report = self.invoke(0, "grade", "--case", case, "--submission", answer)
            self.assertEqual(report["score"], 100)
            self.assertTrue(report["passed"])
            case.unlink()
            self.invoke(1, "new", "--seed", 42, "--out", folder)
            self.assertFalse(case.exists())

    def test_bad_cli_json_and_seed(self):
        with TemporaryDirectory(dir=HERE) as tmp:
            folder = Path(tmp)
            for seed in ("-1", "1.5", "True", "2_4", "2147483648"):
                self.invoke(1, "new", "--seed", seed, "--out", folder)
            self.invoke(1, "grade", "--case", "missing")
            self.assertFalse(list(folder.iterdir()))
            case, bad = folder/"case.json", folder/"bad.json"
            cli.write_new(case, self.case)
            for raw in (b"\xff", b'{"id":"x","id":"y"}', b"null", b"{", b"NaN", b"1.0",
                        b"["*1500+b"]"*1500, b" "*(cli.MAX_BYTES+1), b'__import__("sys")'):
                bad.write_bytes(raw)
                out = self.invoke(1, "grade", "--case", case, "--submission", bad)
                self.assertEqual(out["score"], 0)
            self.invoke(1, "solve", "--case", bad, "--out", folder/"answer.json")
            self.assertFalse((folder/"answer.json").exists())
            self.invoke(1, "grade", "--case", bad, "--submission", case)

    def test_repeat_options_rejected_before_io_or_answer_import(self):
        commands = {
            "new": {"--seed": "42", "--out": "class"},
            "solve": {"--case": "c.json", "--out": "a.json"},
            "grade": {"--case": "c.json", "--submission": "s.json"},
        }

        def option(key, val, joined):
            return [key + "=" + val] if joined else [key, val]

        with (patch.object(cli, "make_case", side_effect=AssertionError("case created")),
              patch.object(cli, "read_json", side_effect=AssertionError("file opened")),
              patch.object(cli, "write_new", side_effect=AssertionError("write attempted")),
              patch.dict(sys.modules, {"training.labs.p04.answers.solution": None})):
            for command, flags in commands.items():
                for key, value in flags.items():
                    other = [item for k, v in flags.items() if k != key for item in (k, v)]
                    for first, second, same in product((False, True), repeat=3):
                        last = value if same else ("43" if key == "--seed" else "other.json")
                        args = [command, *option(key, value, first), *other, *option(key, last, second)]
                        with self.subTest(argv=args), self.assertRaisesRegex(ValueError, "lặp"):
                            cli.dispatch(args)
            for args in (["-h", "--help"], ["grade", "--help", "-h"],
                         ["new", "--help", "--seed=0", "--seed", "1"], ["solve", "-hh"]):
                with self.subTest(argv=args), self.assertRaises(ValueError):
                    cli.dispatch(args)

    def test_last_submission_cannot_replace_blank_or_redirect_output(self):
        with TemporaryDirectory(dir=HERE) as tmp:
            folder = Path(tmp) / "case=42"
            case, blank, answer = (folder / name for name in ("case.json", "submission.json", "answer.json"))
            self.invoke(0, "new", "--seed=42", "--out", folder)
            self.invoke(0, "solve", "--case", case, f"--out={answer}")
            self.assertEqual(self.invoke(0, "grade", f"--case={case}",
                                         f"--submission={answer}")["score"], 100)
            before = {p: p.read_bytes() for p in folder.iterdir()}
            for flags in (["--submission", blank, f"--submission={answer}"],
                          [f"--submission={blank}", "--submission", answer],
                          ["--submission", blank, "--submission", answer],
                          [f"--submission={blank}", f"--submission={answer}"]):
                report = self.invoke(1, "grade", "--case", case, *flags)
                self.assertEqual(report["score"], 0)
                self.assertIn("lặp", report["feedback"])
                self.assertNotIn("totals", report)
            self.invoke(1, "new", "--seed", "42", "--out", folder/"x", f"--out={folder/'y'}")
            self.invoke(1, "solve", "--case", case, f"--out={folder/'a'}", "--out", folder/"b")
            self.invoke(1, "solve", "--case", case, f"--case={case}", "--out", folder/"other.json")
            self.assertEqual(before, {p: p.read_bytes() for p in folder.iterdir()})


if __name__ == "__main__":
    unittest.main()
