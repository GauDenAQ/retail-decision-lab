"""Black-box CLI, tampering, exact cross-checks and scheduling boundaries for P07."""

from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import cli
from .answers.sample import solve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def decision(case, rows):
    picked = {r[0] for r in rows}
    return dict(case_id=case["case_id"],
                rows=[dict(id=i, staff=j, start=t) for i, j, t in rows],
                queue=[q["id"] for q in case["jobs"] if q["id"] not in picked])


def exhaustive(case):
    """Independent enumeration of queue/worker choices and every within-worker order."""
    jobs = case["jobs"]
    feasible = []
    for worker in case["staff"]:
        open_minutes = {t for a, b in worker["windows"] for t in range(a, b)}
        table = {(): 0}
        ids = [q["id"] for q in jobs if q["skill"] in worker["skills"]]
        for k in range(1, len(ids) + 1):
            for group in itertools.combinations(ids, k):
                if sum(jobs[i]["minutes"] for i in group) > len(open_minutes):
                    continue
                for order in itertools.permutations(group):
                    free = 0
                    for i in order:
                        q = jobs[i]
                        for start in range(max(free, q["release"]), q["due"] - q["minutes"] + 1):
                            if set(range(start, start + q["minutes"])) <= open_minutes:
                                free = start + q["minutes"]
                                break
                        else:
                            break
                    else:
                        table[group] = sum(jobs[i]["value"] - (jobs[i]["switch"]
                            if jobs[i]["previous"] == 1 - worker["id"] else 0) for i in group)
                        break
        feasible.append(table)
    return max(x + y for a, x in feasible[0].items()
               for b, y in feasible[1].items() if set(a).isdisjoint(b))


class P07ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.case = cli.make_case(42)

    def check_error(self, submission, message):
        result = cli.grade(self.case, submission)
        self.assertFalse(result["passed"])
        self.assertEqual(result["score"], 0)
        self.assertIn(message, " ".join(result["feedback"]))

    def test_p07_exact_across_seeds(self):
        for seed in [0, 1, 2, 42, 99, cli.LIMIT]:
            c = cli.make_case(seed)
            original = deepcopy(c)
            value = exhaustive(c)
            self.assertEqual(cli.optimal_value(c), value)
            report = cli.grade(c, solve(c))
            self.assertEqual((report["net"], report["score"], report["passed"]), (value, 100, True))
            self.assertEqual(c, original)

    def test_p07_grading_does_not_use_sample_solution(self):
        c = self.case
        with patch("training.labs.p07.answers.sample.solve", side_effect=AssertionError):
            lower = [(2, 0, 60), (3, 1, 30), (4, 0, 0), (6, 0, 40), (7, 1, 0)]
            upper = [(2, 0, 60), (4, 0, 0), (5, 1, 60), (6, 0, 40), (7, 1, 0)]
            for rows, value, score in [(lower, 505, 79), (upper, 510, 80)]:
                result = cli.grade(c, decision(c, rows))
                self.assertEqual((result["net"], result["score"], result["optimum"]), (value, score, 635))
                self.assertEqual(result["passed"], score >= 80)
            all_wait = cli.grade(c, decision(c, []))
            self.assertEqual((all_wait["score"], all_wait["waiting"]), (0, 8))
            self.assertFalse(all_wait["passed"])

    def test_p07_valid_clock_boundaries_and_switch_cost(self):
        c = self.case
        good = decision(c, [(0, 1, 1), (6, 0, 40), (4, 0, 10), (3, 1, 30), (2, 0, 60)])
        result = cli.grade(c, good)
        # Exact break edges, release, non-grid minute, deadline and touching jobs.
        self.assertEqual((result["gross"], result["fees"], result["net"]), (505, 15, 490))
        good["rows"].reverse()
        good["queue"].reverse()
        self.assertEqual(cli.grade(c, good), result)

    def test_p07_violations(self):
        for rows, why in [
            ([(6, 1, 20)], "kỹ năng"), ([(4, 0, 11)], "giờ nghỉ"),
            ([(6, 0, 0)], "sẵn sàng"), ([(6, 0, 51)], "sau hạn"),
            ([(0, 1, 0), (3, 1, 19)], "trùng giờ"), ([(3, 1, 20), (3, 0, 10)], "lặp"),
            ([(0, 2, 0)], "chuyên viên"), ([(0, True, 0)], "chuyên viên"),
            ([(0, 0, False)], "phút bắt đầu"), ([(0, 1, -1)], "ngoài ca"),
            ([(0, 0, 0.0)], "phút bắt đầu"), ([(False, 0, 0)], "mã hồ sơ"),
            ([(8, 0, 0)], "ngoài đề"),
        ]:
            with self.subTest(rows=rows):
                self.check_error(decision(self.case, rows), why)
        s = solve(self.case)
        for extra in ({"net": 1000}, {"code": "print(123)"}, {"score": 100}):
            self.check_error({**s, **extra}, "ba trường")
        self.check_error({**s, "case_id": "wrong"}, "Mã đề")
        self.check_error({**s, "rows": None}, "danh sách")
        self.check_error({**s, "queue": []}, "Thiếu")
        self.check_error({**s, "queue": [True, 2]}, "sai kiểu")
        self.check_error({**s, "queue": s["queue"] + [s["rows"][0]["id"]]}, "lặp")
        s["rows"][0]["end"] = 5
        self.check_error(s, "cần đúng")

    def test_p07_position_tampering_and_changed_content(self):
        for bad in (None, {}, [], {"seed": False}, {"seed": 2**31},
                    {**self.case, "seed": 1}, {**self.case, "version": "foreign"}):
            with self.assertRaises(ValueError):
                cli.validate_case(bad)
        for row, key, replacement in [("jobs", "id", False), ("jobs", "minutes", 1),
                                      ("staff", "skills", ["A"]), ("staff", "windows", [[0, 90]])]:
            case = deepcopy(self.case)
            case[row][0][key] = replacement
            case.pop("case_id")
            raw = json.dumps(case, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            case["case_id"] = hashlib.sha256(raw.encode("utf8")).hexdigest()
            with self.assertRaises(ValueError):
                cli.validate_case(case)

    def test_p07_seed_domain_and_determinism(self):
        for x in (-1, True, 42.0, 2**31, "42"):
            with self.assertRaises(ValueError):
                cli.make_case(x)
        for x in ("-1", "True", "42.0", "1e1", "2147483648", "", "0x2a"):
            with self.assertRaises(ValueError):
                cli.seed_number(x)
        self.assertEqual(self.case, cli.make_case(42))
        self.assertNotEqual(self.case["case_id"], cli.make_case(41)["case_id"])


class P07CommandTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="lớp thử ", dir=HERE)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "class_p07"
        self.case = self.folder / "case.json"
        self.sub = self.folder / "submission.json"
        self.answer = self.folder / "answer.json"

    def command(self, code, *args):
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "training.labs.p07.cli", *map(str, args)],
            cwd=ROOT, capture_output=True, timeout=10, check=False,
        )
        self.assertEqual(proc.returncode, code, (args, proc.stderr, proc.stdout))
        self.assertEqual(proc.stderr, b"")
        raw = proc.stdout.decode("utf8")
        self.assertIn(cli.NOTICE, raw)
        data = json.loads(raw)
        self.assertEqual(data["disclaimer"], cli.NOTICE)
        if code == 1 or args[0] == "grade":
            self.assertIs(type(data["score"]), int)
            self.assertTrue(0 <= data["score"] <= 100)
            self.assertIs(data["passed"], code == 0)
            self.assertTrue(data["feedback"])
        return data

    def test_p07_full_cli_and_no_clobber(self):
        self.command(0, "new", "--seed", "42", "--out", self.folder)
        blank = json.loads(self.sub.read_text(encoding="utf8"))
        self.assertEqual((blank["rows"], blank["queue"]), ([], []))
        self.assertEqual(set(self.folder.iterdir()), {self.case, self.sub})
        self.command(1, "grade", "--case", self.case, "--submission", self.sub)
        self.command(0, "solve", "--case", self.case, "--out", self.answer)
        result = self.command(0, "grade", "--case", self.case, "--submission", self.answer)
        self.assertEqual((result["score"], result["net"]), (100, 635))
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        self.command(1, "solve", "--case", self.case, "--out", self.answer)
        self.command(1, "solve", "--case", self.case, "--out", self.case)
        self.command(1, "new", "--seed", "0", "--out", self.folder)
        self.assertTrue(all(p.read_bytes() == old for p, old in before.items()))

    def test_p07_cli_bad_inputs(self):
        self.command(1, "new", "--seed", "-1", "--out", self.folder)
        self.command(1, "new", "--seed", "2147483648", "--out", self.folder)
        self.assertFalse(self.folder.exists())
        self.command(1, "grade", "--case", self.case)
        self.command(1, "grade", "--case", self.case, "--submission", self.sub)
        self.command(0, "new", "--seed", str(cli.LIMIT), "--out", self.folder)
        self.command(0, "solve", "--case", self.case, "--out", self.answer)
        for payload in [b"null", b"\xff", b"[" * 1100, b"{}" * 40000, b'{"rows": [], "rows": []}',
                        b'{"x": 0.0}', b'{"x": NaN}', b'{"x": Infinity}', b'print(42)']:
            self.sub.write_bytes(payload)
            self.command(1, "grade", "--case", self.case, "--submission", self.sub)
        self.sub.write_bytes(b"\xef\xbb\xbf" + self.answer.read_bytes())
        self.command(0, "grade", "--case", self.case, "--submission", self.sub)
        damaged = json.loads(self.case.read_bytes())
        damaged["jobs"][0]["due"] += 1
        self.case.write_text(json.dumps(damaged), encoding="utf8")
        self.command(1, "grade", "--case", self.case, "--submission", self.answer)
        other = self.folder / "other.json"
        self.command(1, "solve", "--case", self.case, "--out", other)
        self.assertFalse(other.exists())

    def test_p07_existing_submission_without_case(self):
        self.folder.mkdir()
        self.sub.write_bytes(b"keep")
        self.command(1, "new", "--seed", "0", "--out", self.folder)
        self.assertEqual(self.sub.read_bytes(), b"keep")
        self.assertFalse(self.case.exists())

    def test_p07_duplicate_submission_never_grades_last_file(self):
        self.command(0, "new", "--seed=42", f"--out={self.folder}")
        self.command(0, "solve", f"--case={self.case}", f"--out={self.answer}")
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        for options in [
            ["--submission", self.sub, "--submission", self.answer],
            ["--submission", self.sub, f"--submission={self.answer}"],
            [f"--submission={self.sub}", "--submission", self.answer],
            [f"--submission={self.sub}", f"--submission={self.answer}"],
            ["--submission", self.answer, f"--submission={self.answer}"],
        ]:
            with self.subTest(options=options):
                data = self.command(1, "grade", "--case", self.case, *options)
                self.assertEqual(data["score"], 0)
                self.assertIn("lặp", data["feedback"][0])
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.iterdir()})
        report = self.command(0, "grade", f"--case={self.case}", f"--submission={self.answer}")
        self.assertEqual(report["score"], 100)

    def test_p07_repeated_flags_fail_before_io(self):
        variants = [
            ("new", "--seed", "42", ["--out", str(self.folder)]),
            ("new", "--out", str(self.folder), ["--seed", "42"]),
            ("grade", "--case", str(self.case), ["--submission", str(self.sub)]),
            ("grade", "--submission", str(self.sub), ["--case", str(self.case)]),
            ("solve", "--case", str(self.case), ["--out", str(self.answer)]),
            ("solve", "--out", str(self.answer), ["--case", str(self.case)]),
        ]
        with patch.object(cli, "read_json", side_effect=AssertionError("read")), \
                patch.object(cli, "write_new", side_effect=AssertionError("write")), \
                patch.object(cli, "make_case", side_effect=AssertionError("generate")), \
                patch("training.labs.p07.answers.sample.solve", side_effect=AssertionError("solve")):
            for action, flag, value, other in variants:
                for left, right in itertools.product(([flag, value], [f"{flag}={value}"]), repeat=2):
                    with self.subTest(action=action, flag=flag, left=left, right=right):
                        with self.assertRaisesRegex(ValueError, "lặp"):
                            cli.execute([action, *left, *other, *right])
        self.assertFalse(self.folder.exists())

    def test_p07_duplicate_help_does_not_bypass_validation(self):
        for args in (["--help", "-h"], ["grade", "--help", "--help"], ["new", "-hh"],
                     ["solve", "-h", "--case=a", "--case", "b"]):
            with self.subTest(args=args):
                self.command(1, *args)


if __name__ == "__main__":
    unittest.main()
