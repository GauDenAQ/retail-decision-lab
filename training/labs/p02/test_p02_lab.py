"""Cross-check menu enumeration, revenue, coursework and the JSON-only CLI."""
from __future__ import annotations

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import cli, starter
from .answers import experiments, solution
from .domain import DISCLAIMER, KEEP, canonical, checked_case, make_case, submission
from .grading import assess, charge, choice, evaluate, grade, grid, menus, points


def independent(case, code, world):
    """Unroll 90 balances and 12 monthly books. Use neither solver nor grade helpers."""
    packages = {v["code"]: v for v in case["packages"]}
    actions = [] if code == KEEP else [packages[k] for k in code.split("+")]
    s = case["scenarios"][world]
    bank = cash = previous = 0
    by_group = {}
    for _ in range(12):
        for v in actions:
            bank -= 1000 * v["fixed_k"]
            cash += 1000 * v["fixed_k"]
    for g in case["groups"]:
        history = [x for x in g["balance_30d_k"] for _ in range(30)]
        total = sum(history)
        for _ in range(g["count"]):
            options = []
            for key, u in (("OLD", g["old_net_k"]), ("SINGLE", g["single_net_k"]), ("OUT", 0)):
                if u is None:
                    continue
                fee, cost = case["outside"][key]
                options.append((1000 * u, key, 1000 * (fee - cost), 0))
            current = max(options, key=lambda x: x[0])
            if actions and g["eligible"]:
                cash += s["contact_k"] * 1000
                bank -= s["contact_k"] * 1000
                for v in actions:
                    k = "ABC".index(v["code"][0])
                    charged = 1000 * v["fee_k"] if total < v["threshold_k"] * 90 else 0
                    u = 1000 * g["value_k"][k] - charged * (g["weight_pct"] + s["weight_add"]) // 100
                    payout = v["reward_k"] * 1000 * min(g["redeem_pct"] + s["redemption_add"], 100) // 100
                    turnover = 1000 * g["usage_k"][k] * s["usage_pct"] // 100
                    net = charged + turnover - 1000 * v["service_k"] - payout
                    options.append((u, v["code"], net, payout))
            _, after, net, reward = max(options, key=lambda x: x[0])
            by_group[g["group"]] = after
            for _ in range(12):
                bank += net
                previous += current[2]
                cash += reward
    return previous, bank, cash, by_group


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.c = make_case(42)
        self.options = dict(menus(self.c))

    def test_manual_waiver_and_lost_fee(self):
        a = deepcopy(self.c["groups"][0])
        a["count"] = 1
        self.c["groups"] = [a]
        picks = self.options["A1+B1"]
        self.assertEqual(sum(a["balance_30d_k"]), 30000)
        self.assertEqual(charge(a, picks[0]), 0)
        m = evaluate(self.c, picks, "base")
        self.assertEqual(m["choices"], {"A": "A1"})
        self.assertEqual(m["fees_d"], 0)
        self.assertEqual(m["waived_face_d"], 216_000)
        self.assertEqual(m["lost_fees_d"], m["lost_old_fees_d"])
        self.assertEqual(m["lost_fees_d"], 360_000)
        self.assertEqual(m["saved_service_d"], 72_000)
        self.assertEqual(m["rewards_d"], 38_400)
        self.assertEqual(m["value_d"] + m["fixed_d"], -209_400)
        self.assertEqual(m["outreach_d"], 3_000)

    def test_just_below_waiver_and_demand_loss(self):
        b = self.c["groups"][1]
        picks = self.options["A1+B1"]
        self.assertEqual(sum(b["balance_30d_k"]), 29999)
        self.assertEqual(charge(b, picks[0]), 18)
        t = grid(self.c)
        a, b = (t[k]["base"] for k in ("A1+B1", "A2+B1"))
        self.assertEqual(a["choices"]["B"], "A1")
        self.assertEqual(b["choices"]["B"], "SINGLE")
        self.assertEqual(a["value_d"] - b["value_d"], 11_700_000)
        self.assertEqual(a["adopted"] - b["adopted"], 65)
        self.assertEqual(a["outreach_d"], b["outreach_d"])

    def test_enum_matches_expanded_individual_monthly_accounts(self):
        t = grid(self.c)
        self.assertEqual(len(t), 30)
        self.assertEqual(sum(row["safe"] for row in t.values()), 28)
        self.assertEqual(set(t), {name for name, _ in solution.policies(self.c)})
        for name, item in t.items():
            for world in ("base", "stress"):
                m = item[world]
                old, new, budget, choices = independent(self.c, name, world)
                self.assertEqual(m["choices"], choices)
                self.assertEqual(m["current_book_d"], old)
                self.assertEqual(m["with_menu_d"], new)
                self.assertEqual(m["value_d"], new - old)
                self.assertEqual(m["budget_use_d"], budget)
                self.assertEqual(m["adopted"], m["from_old"] + m["from_single"] + m["from_out"])
                self.assertLessEqual(m["waived"], m["adopted"])
                self.assertLessEqual(m["adopted"], m["contacted"])

    def test_current_book_and_ineligible_clients(self):
        t = grid(self.c)
        for world in ("base", "stress"):
            k = t[KEEP][world]
            self.assertEqual(k["value_d"], 0)
            self.assertEqual(k["budget_use_d"], 0)
            self.assertEqual(k["current_book_d"], 73_584_000)
            for row in t.values():
                self.assertEqual(row[world]["choices"]["I"], "SINGLE")
                self.assertEqual(row[world]["choices"]["H"], "SINGLE")
        self.assertEqual(t["A3+B3+C3"]["base"]["contacted"], 481)
        self.assertEqual(t["A3+B3+C3"]["base"]["outreach_d"], 1_443_000)

    def test_tie_order_and_zero_contact(self):
        q = self.c["groups"][0]
        p = self.options["A1+B1"]
        q.update(old_net_k=0, single_net_k=0, value_k=[0, 0, 0], balance_30d_k=[30000] * 3)
        world = self.c["scenarios"]["base"]
        self.assertEqual(choice(q, p, world), ("OLD", None))
        q.update(old_net_k=None)
        self.assertEqual(choice(q, p, world), ("SINGLE", None))
        q.update(single_net_k=-1)
        self.assertEqual(choice(q, p, world), ("OUT", None))
        q.update(value_k=[1, 1, 1])
        self.assertEqual(choice(q, p, world), ("OUT", 0))
        for g in self.c["groups"]:
            g["eligible"] = False
        m = evaluate(self.c, p, "base")
        self.assertEqual(m["adopted"], 0)
        self.assertEqual(m["outreach_d"], 0)
        self.assertEqual(m["value_d"], -m["fixed_d"])

    def test_budget_is_hard_in_both_worlds(self):
        bad = "A3+B2+C1"
        t = grid(self.c)[bad]
        self.assertEqual(t["base"]["budget_use_d"], 56_773_800)
        self.assertEqual(t["stress"]["budget_use_d"], 83_177_720)
        for a, b in [(bad, KEEP), (KEEP, bad), (bad, bad)]:
            result = grade(self.c, submission(self.c, a, b))
            self.assertEqual(result["score"], 0)
            self.assertFalse(result["passed"])
            self.assertIn("stress", result["feedback"][0])
        self.c["budget_d"] = 83_177_720
        self.assertTrue(assess(self.c, self.options[bad])["safe"])
        self.c["budget_d"] -= 1
        self.assertFalse(assess(self.c, self.options[bad])["safe"])

    def test_passing_boundary_on_submitted_decisions(self):
        for m, r, total, passed in [
            ("A2+B2+C2", "A3+B3+C2", 79, False),
            ("A3+B3", "A3+B2+C2", 80, True),
            ("A3+B3+C3", "A3+B3+C2", 100, True),
            (KEEP, KEEP, 0, False),
        ]:
            x = grade(self.c, submission(self.c, m, r))
            self.assertEqual((x["score"], x["passed"]), (total, passed))
        self.assertEqual(points(0, 0, 40), 40)
        self.assertEqual(points(-1, 0, 40), 0)
        self.assertEqual(points(-5, 100, 40), 0)

    def test_robust_ranking_is_not_posthoc_switching(self):
        answer = solution.solve(self.c)
        self.assertEqual(answer["base"], "A3+B3+C3")
        self.assertEqual(answer["robust"], "A3+B3+C2")
        m = grade(self.c, answer)["metrics"]
        self.assertEqual(m["base"]["value_d"], 193_351_800)
        self.assertEqual(m["base"]["ledgers"]["stress"]["value_d"], 30_667_000)
        self.assertEqual(m["robust"]["value_d"], 58_783_000)
        self.assertEqual(m["robust"]["ledgers"]["base"]["value_d"], 177_319_800)
        self.assertEqual(m["base"]["ledgers"]["stress"]["choices"]["K"], "SINGLE")
        self.assertEqual(m["robust"]["ledgers"]["stress"]["choices"]["K"], "C2")

    def test_scenarios_waiver_examples_and_scale(self):
        result = experiments.report()
        v = result["variants_seed_42"]
        self.assertEqual(v["low_usage"]["robust"], KEEP)
        self.assertEqual(v["low_usage"]["best_floor_d"], 0)
        self.assertEqual(v["larger_fund"]["robust"], "A3+B2+C1")
        self.assertEqual(v["easier_waiver"]["best_base_d"], 110_364_600)
        big = v["repeat_1000_identical_books"]
        self.assertEqual(big["customers"], 500_000)
        self.assertEqual(big["best_floor_d"], v["original"]["best_floor_d"] * 1000)
        u = result["standalone"][0]
        self.assertLess(u["feasible_base_d"], u["joint_best_d"])
        left, right, _ = result["separate_42"]
        self.assertGreater(left["joint_d"], right["joint_d"])
        self.assertLess(left["corrected_for_contacts_d"], right["corrected_for_contacts_d"])

    def test_all_waived_and_max_redemption_clamp(self):
        for g in self.c["groups"]:
            g["balance_30d_k"] = [99999] * 3
            g["redeem_pct"] = 99
        m = evaluate(self.c, self.options["A3+B3+C2"], "stress")
        self.assertEqual(m["fees_d"], 0)
        self.assertGreater(m["adopted"], 0)
        self.assertEqual(m["waived"], m["adopted"])
        costs = {p["code"]: p["reward_k"] for p in self.c["packages"]}
        expected = sum(costs.get(m["choices"][g["group"]], 0) * g["count"] for g in self.c["groups"])
        self.assertEqual(m["rewards_d"], 12000 * expected)

    def test_each_policy_against_independent_books_across_seeds(self):
        for seed in [0, 1, 2, 18, 49, 101, 2026, 2**31-1]:
            c = make_case(seed)
            self.assertEqual(c, make_case(seed))
            t = grid(c)
            for code, selection in solution.policies(c):
                for scenario in ("base", "stress"):
                    x = t[code][scenario]
                    self.assertEqual(solution.book(c, selection, scenario),
                                     (x["with_menu_d"], x["budget_use_d"], x["choices"]))
            self.assertEqual(grade(c, solution.solve(c))["score"], 100)

    def test_mutated_case_with_new_hash(self):
        valid = submission(self.c, KEEP, KEEP)
        for change in [
            lambda c: c.update(budget_d=300_000_000),
            lambda c: c["groups"][0].update(eligible=1),
            lambda c: c["groups"][0].update(count=1),
            lambda c: c.update(months=12.0),
            lambda c: c["packages"].pop(),
        ]:
            q = deepcopy(self.c)
            change(q)
            q.pop("case_id")
            q["case_id"] = sha256(canonical(q)).hexdigest()
            with self.assertRaises(ValueError):
                checked_case(q)
            self.assertFalse(grade(q, dict(valid, case_id=q["case_id"]))["passed"])
        for n in [True, "42", -1, 2**31, 4.0]:
            with self.assertRaises(ValueError):
                make_case(n)

    def test_invalid_submission_and_grader_independence(self):
        answer = solution.solve(self.c)
        with patch.object(solution, "solve", side_effect=AssertionError):
            self.assertEqual(grade(self.c, answer)["score"], 100)
            for bad in (None, [], {}, 5, False, "A1", "A3+B1", "A3+B3+C1", "A1+A1", "B1+A1",
                        "KEEP ", "B1+C2", "a1+b1", "A3+B2+C3+X"):
                self.assertEqual(grade(self.c, dict(answer, base=bad))["score"], 0)
            for item in (None, list(answer), dict(answer, case_id="bad"), dict(answer, score=100),
                         dict(answer, disclaimer=""), submission(self.c),
                         submission(make_case(1), KEEP, KEEP)):
                self.assertEqual(grade(self.c, item)["score"], 0)


class FileTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=Path(__file__).parent, prefix="ca thử ")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.case = self.folder / "case.json"
        self.blank = self.folder / "submission.json"
        self.solved = self.folder / "answer.json"
        self.new = ["new", "--seed", "42", "--out", str(self.folder)]

    def invoke(self, args, status, function=cli.main):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(function(args), status)
        result = json.loads(out.getvalue())
        self.assertEqual(result["disclaimer"], DISCLAIMER)
        return result

    def check(self, path, code):
        return self.invoke(["grade", "--case", str(self.case), "--submission", str(path)], code)

    def test_lifecycle_without_overwrite(self):
        self.invoke(self.new, 0)
        before = self.blank.read_bytes()
        self.invoke(self.new, 1)
        self.assertEqual(self.check(self.blank, 1)["score"], 0)
        local = self.folder / "student.json"
        attempt = ["--case", str(self.case), "--out", str(local)]
        self.invoke(attempt, 0, starter.main)
        self.invoke(attempt, 1, starter.main)
        self.assertEqual(self.check(local, 1)["metrics"]["base"]["menu"], KEEP)
        args = ["solve", "--case", str(self.case), "--out", str(self.solved)]
        self.invoke(args, 0)
        self.invoke(args, 1)
        self.assertEqual(self.check(self.solved, 0)["score"], 100)
        self.assertEqual(self.blank.read_bytes(), before)
        self.invoke(["solve", "--case", str(self.case), "--out", str(self.blank)], 1)
        self.assertEqual(self.blank.read_bytes(), before)

    def test_repeated_flags_and_parameter_errors(self):
        for args in [
            self.new + ["--seed", "44"], self.new + ["--seed=42"],
            self.new + ["--out=" + str(self.folder)], self.new + ["--help", "-h"],
            ["new", "--se", "42", "--out", str(self.folder)],
            ["new", "--seed", "-1", "--out", str(self.folder)],
            ["new", "--seed", "2147483648", "--out", str(self.folder)],
            ["solve", "--case=A", "--case=B", "--out", str(self.solved)],
            ["grade", "--case", "A", "--submission=X", "--submission", "Y"],
        ]:
            with patch.object(cli, "dispatch", wraps=cli.dispatch) as wrapped:
                self.invoke(args, 1)
                if any(flag in str(args) for flag in ("--case=", "--submission=", "--seed=", "--out=")):
                    wrapped.assert_not_called()
        self.assertFalse(self.case.exists())
        self.assertFalse(self.solved.exists())

    def test_non_json_numbers_duplicates_and_size(self):
        self.invoke(self.new, 0)
        good = json.dumps(solution.solve(make_case(42)))
        for data in [b"[", b"NaN", b'{"fund":1.0}', b"\xff", b" " * 65537, b"[" * 2000,
                     ('{"base":"KEEP",' + good[1:]).encode(), b'{"amount":12345678901234}']:
            self.solved.write_bytes(data)
            self.assertEqual(self.check(self.solved, 1)["score"], 0)
        self.solved.write_text(good, encoding="utf-8-sig")
        self.assertEqual(self.check(self.solved, 0)["score"], 100)


if __name__ == "__main__":
    unittest.main()
