"""Independent public checks. No temporary lab files, optimizer or hidden data."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from training.labs.p02 import domain, grading
from training.labs.p02.answers import experiments

from .audit import check_grade, checked_table, review, same
from .oracle import (CODES, NOTICE, WORLDS, bill, choose, evaluate, fingerprint,
                     ledger, optima, points, score)


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = domain.make_case(42)
        cls.t = evaluate(cls.c)
        cls.best = optima(cls.t)
        cls.g = {row["group"]: row for row in cls.c["groups"]}
        cls.p = {row["code"]: row for row in cls.c["packages"]}

    def test_rebuild_6120_ledgers_and_1800_submissions(self):
        saved = Path(__file__).with_name("evidence.json").read_text(encoding="utf-8")
        actual = review()
        same(actual, json.loads(saved), "evidence")
        self.assertEqual((actual["ledgers"], actual["feasible"]), (6120, 2544))
        self.assertEqual(sum(v["pairs"] for v in actual["exhaustive_grades"].values()), 1800)
        self.assertEqual(actual["exhaustive_grades"]["42"]["at_80"], 4)
        self.assertEqual(actual["exhaustive_grades"]["42"]["at_79"], 2)

    def test_structure_two_tiers_three_tiers_and_keep(self):
        self.assertEqual(len(set(CODES)), 30)
        self.assertEqual([sum(k.count("+") == n for k in CODES) for n in (0, 1, 2)],
                         [1, 8, 21])
        for menu in ("C1", "A3+B1", "A3+B1+C3", "A3+B3+C1", "A1+B1+C1+C2",
                     "A1+B1+KEEP", "A1+B1 ", "A1+B1+A1", "A1 + B1"):
            result = grading.grade(self.c, domain.submission(self.c, "A3+B3+C3", menu))
            self.assertEqual((result["score"], result["passed"]), (0, False))

    def test_ninety_days_include_equality_not_rounding(self):
        a1 = self.p["A1"]
        self.assertEqual(bill(self.g["A"], a1), 0)
        self.assertEqual(bill(self.g["B"], a1), 18)
        self.assertEqual(round(Fraction(29999, 3)), 10000)
        self.assertEqual(self.t["A1+B1"]["base"]["choices"]["A"], "A1")
        self.assertEqual(self.t["A1+B1"]["base"]["choices"]["B"], "A1")
        self.assertEqual(self.t["A2+B1"]["base"]["choices"]["B"], "SINGLE")
        self.assertEqual(self.t["A1+B1"]["base_value"] - self.t["A2+B1"]["base_value"],
                         65 * 12 * (21000 - 6000))

    def test_frozen_terms_reject_corrections_even_with_recomputed_case_id(self):
        for field, value in (("months", 11), ("records_days", 31), ("budget_d", 90_000_000)):
            case = deepcopy(self.c)
            del case["case_id"]
            case[field] = value
            case["case_id"] = fingerprint(case)
            with self.assertRaises(ValueError):
                evaluate(case)
            attempt = domain.submission(case, "A3+B3+C3", "A3+B3+C2")
            self.assertFalse(grading.grade(case, attempt)["passed"])

    def test_outside_tie_and_contact_once(self):
        for row in self.t.values():
            for state in WORLDS:
                x = row[state]
                # I is ineligible, H prefers SINGLE at parity with OUT.
                self.assertEqual((x["choices"]["I"], x["choices"]["H"]), ("SINGLE", "SINGLE"))
                self.assertEqual(x["adopted"], x["from_old"] + x["from_single"] + x["from_out"])
        for state, per_person in (("base", 3000), ("stress", 5000)):
            keep = self.t["KEEP"][state]
            self.assertEqual(keep["with_menu_d"], 73_584_000)
            self.assertEqual((keep["value_d"], keep["budget_use_d"], keep["contacted"]), (0, 0, 0))
            for code in ("A1+B1", "A3+B3+C2"):
                self.assertEqual(self.t[code][state]["outreach_d"], 481 * per_person)

    def test_package_ties_do_not_optimize_bank_margin_or_depend_on_input_order(self):
        c = deepcopy(self.c)
        g = dict(self.g["A"], count=1, old_net_k=None, single_net_k=0,
                 balance_30d_k=[90000]*3, value_k=[15]*3, usage_k=[10, 100, 200])
        s = c["scenarios"]["base"]
        menu = [self.p[k] for k in ("A1", "B1", "C1")]
        offers = {v["code"]: v for v in reversed(menu)}
        self.assertEqual(choose(g, offers, s), ("SINGLE", "A1"))
        self.assertEqual(grading.choice(g, menu, s), ("SINGLE", 0))
        g.update(old_net_k=15)
        self.assertEqual(choose(g, offers, s), ("OLD", "OLD"))
        self.assertEqual(grading.choice(g, menu, s), ("OLD", None))
        c["groups"] = [g]
        charged = ledger(c, "A1+B1+C1", "base")
        same(grading.evaluate(c, menu, "base"), charged, "gói không ai chọn")
        self.assertEqual(charged["value_d"], -(12 * 590_000 + 3000))

    def test_balance_of_books_and_double_counting_traps(self):
        model = self.t["A3+B3+C3"]["base"]
        self.assertEqual(model["lost_old_fees_d"], 85 * 30_000 * 12)
        self.assertEqual(model["lost_fees_d"], (85 * 30_000 + 155 * 9000) * 12)
        self.assertEqual(model["saved_service_d"], (85 * 6000 + 155 * 3000) * 12)
        self.assertEqual(model["fees_d"] + model["waived_face_d"], 238_632_000)
        self.assertEqual(model["fees_d"], 183_408_000)
        self.assertEqual(model["budget_use_d"], 43_729_200 + 7_080_000 + 1_443_000)
        self.assertEqual(model["value_d"], 266_935_800 - 73_584_000)
        self.assertEqual(model["value_d"], 193_351_800)

    def test_mismatch_detected_even_if_total_stays_same(self):
        for key, delta in (("fees_d", 1), ("lost_old_fees_d", 1), ("saved_service_d", -1),
                           ("service_d", 1000), ("usage_d", 10), ("waived_face_d", 1)):
            table = deepcopy(self.t)
            table["A3+B3+C3"]["base"][key] += delta
            with patch.object(grading, "grid", return_value=table):
                with self.assertRaisesRegex(ValueError, key):
                    checked_table(self.c)
        with self.assertRaises(ValueError):
            same(True, 1, "bool")

    def test_switch_of_c_tier_exact_group_decomposition(self):
        a, b = self.t["A3+B3+C2"], self.t["A3+B3+C3"]
        # In base, only F, J and K pay for C. G is waived either way.
        self.assertEqual(a["base_value"]-b["base_value"], -(42+68+57)*8000*12)
        # In stress the switch loses 8k for F but gains 47k for each K.
        self.assertEqual(a["stress"]["choices"]["K"], "C2")
        self.assertEqual(b["stress"]["choices"]["K"], "SINGLE")
        self.assertEqual(a["robust_value"]-b["robust_value"], (57*47_000 - 42*8000)*12)
        self.assertEqual(a["robust_value"]-b["robust_value"], 28_116_000)

    def test_score_79_is_not_80_even_when_unrounded_sum_exceeds_80(self):
        a, b = "A1+B3+C3", "A3+B2+C2"
        v = Fraction(40 * 119_587_800, 193_351_800) + Fraction(60 * 54_175_000, 58_783_000)
        self.assertTrue(80 < v < 81)
        self.assertEqual(score(self.t, self.best, a, b), (79, False, {"base": 24, "robust": 55}))
        self.assertEqual(check_grade(self.c, self.t, self.best, a, b), 79)
        self.assertEqual(check_grade(self.c, self.t, self.best, "A1+B1+C2", b), 80)
        self.assertEqual(points(0, 0, 60), 60)
        self.assertEqual(points(-1, 0, 60), 0)

    def test_only_stress_breaks_budget_and_global_score_must_be_zero(self):
        for code, spend in (("A1+B1+C1", 81_615_800), ("A3+B2+C1", 83_177_720)):
            self.assertLess(self.t[code]["base"]["budget_use_d"], self.c["budget_d"])
            self.assertEqual(self.t[code]["stress"]["budget_use_d"], spend)
            for pair in ((code, "A3+B3+C2"), ("A3+B3+C3", code)):
                self.assertEqual(check_grade(self.c, self.t, self.best, *pair), 0)

    def test_all_extensions_are_separate_from_the_graded_case(self):
        rows = experiments.report()["variants_seed_42"]
        for name, settings in (("price_sensitive", {"weight_add": 65}),
                               ("rich_rewards", {"redemption_add": 65}),
                               ("low_usage", {"usage_pct": 10, "weight_add": 80, "redemption_add": 90}),
                               ("larger_fund", {}), ("easier_waiver", {}),
                               ("repeat_1000_identical_books", {})):
            c = deepcopy(self.c)
            c["scenarios"]["stress"].update(settings)
            if name == "larger_fund":
                c["budget_d"] = 90_000_000
            if name == "easier_waiver":
                for v in c["packages"]:
                    v["threshold_k"] //= 2
            if name == "repeat_1000_identical_books":
                for g in c["groups"]:
                    g["count"] *= 1000
                for v in c["packages"]:
                    v["fixed_k"] *= 1000
                c["budget_d"] *= 1000
            all_rows = {code: [ledger(c, code, w) for w in WORLDS] for code in CODES}
            scores = {code: min(r["value_d"] for r in pair) for code, pair in all_rows.items()
                      if max(r["budget_use_d"] for r in pair) <= c["budget_d"]}
            row = rows[name]
            self.assertEqual(len(scores), row["feasible"])
            self.assertEqual(scores[row["robust"]], max(scores.values()))
            self.assertEqual(max(scores.values()), row["best_floor_d"])
            if name == "low_usage":
                self.assertEqual((row["robust"], row["best_floor_d"]), ("KEEP", 0))
                self.assertEqual(all_rows["A3+B3+C3"][1]["value_d"], -49_217_000)
            attempt = dict(disclaimer=NOTICE, case_id=c["case_id"], base=row["base"], robust=row["robust"])
            self.assertEqual(grading.grade(c, attempt)["score"], 0)


if __name__ == "__main__":
    unittest.main()
