"""Regression fixtures use in-memory copies only. Neither ZIP nor release files are edited."""

import copy
import json
import unittest
from unittest.mock import patch

from . import NOTICE, digest, lf, parse, read, replacement, table
from .__main__ import collect, match
from .adaptive import cluster
from .challenge import nominal
from .cohorts import SCENES
from .dispatch import ORDER, contrast
from .office import check_adaptive, check_dispatch, check_studio, extract, pieces
from .revisions import changed
from .scale import ledger
from .statistics import CRITICAL, holm, probability, stats


class Inputs(unittest.TestCase):
    def test_deposit_cost_and_quota(self):
        people = [(i, 1, 1.0, 0.01, 10_000_000, 0) for i in range(3)]
        one = [dict(group=0, months=12, bp=10)]
        score, reserved, n = nominal(people, one)
        self.assertAlmostEqual(score, -100.4)
        self.assertAlmostEqual(reserved, 100.4)
        self.assertEqual(n, 1)
        with self.assertRaisesRegex(ValueError, "P03 quota"):
            nominal(people, [dict(group=i, months=3, bp=10) for i in (0, 1)])
        with self.assertRaisesRegex(ValueError, "P03 budget"):
            nominal(people, [dict(group=0, months=12, bp=30)])

    def test_duplicate_field_or_nonfinite(self):
        for data in ('{"x":1,"x":2}', "[NaN]", "[Infinity]"):
            with self.assertRaises(ValueError):
                parse(data)

    def test_same_digest_but_malformed(self):
        for text in ("a,a\n1,2\n", "a,b\n1\n", "a,b\n1,2,3\n"):
            data = text.encode()
            with (
                patch(f"{__package__}.lf", return_value=data),
                self.assertRaises(ValueError),
            ):
                table("fixture.csv", digest(data), 1)

    def test_changed_cell(self):
        with (
            patch(f"{__package__}.lf", return_value=b"a,b\n1,2\n"),
            self.assertRaisesRegex(ValueError, "changed CSV"),
        ):
            table("fixture.csv", digest(b"a,b\n1,3\n"), 1)

    def test_discarded_seed_or_reordered_unchanged_panel(self):
        old = {"a": list(range(1, 101)), "b": list(range(101, 201))}
        final = {"a": old["a"][:], "b": list(range(201, 301))}
        replacement(old, final, ("a", "b"), "b")
        final["b"][5] = 106
        with self.assertRaisesRegex(ValueError, "reused failed"):
            replacement(old, final, ("a", "b"), "b")
        final["b"][5] = 206
        final["a"].reverse()
        with self.assertRaisesRegex(ValueError, "non-replaced"):
            replacement(old, final, ("a", "b"), "b")

    def test_block_chain_and_ledger(self):
        root = "reports/scale/split/P01/"
        published = read("reports/scale/split.json")
        rows = lf(root + "blocks.jsonl").splitlines(keepends=True)
        cfg = lf(root + "config.json")
        ledger(rows, cfg, published)
        with self.assertRaisesRegex(ValueError, "ranges"):
            ledger(rows[::-1], cfg, published)
        with self.assertRaisesRegex(ValueError, "record chain"):
            ledger([r + b" " for r in rows], cfg, published)
        row = parse(rows[0])
        row["methods"]["solve"]["charged"][3] += 10**8
        rows[0] = json.dumps(row).encode()
        with self.assertRaisesRegex(ValueError, "resources"):
            ledger(rows, cfg, published)

    def test_cannot_upgrade_feasible_to_optimal(self):
        root = "reports/scale/split/P01/"
        pub = read("reports/scale/split.json")
        pub["metrics"]["status"] = "OPTIMAL"
        with self.assertRaisesRegex(ValueError, "optimality"):
            ledger(
                lf(root + "blocks.jsonl").splitlines(keepends=True),
                lf(root + "config.json"),
                pub,
            )

    def test_posthoc_is_not_an_excuse_to_edit_means(self):
        old = read("research/sequential/development.json")
        new = read("research/trial_revision/corrected.json")["payload"]
        self.assertEqual(changed(old, new), 27)
        new["methods"]["benefit"]["fixed"]["trial_loss_k"]["mean"] += 0.1
        with self.assertRaisesRegex(ValueError, "P12 corrections"):
            changed(old, new)


class Statistics(unittest.TestCase):
    def test_condition_is_not_independent_sample(self):
        for n in (99, 101, 200, 300, 400):
            with self.assertRaisesRegex(ValueError, "100 clusters"):
                stats([0.25] * n)
        self.assertIsNone(stats([1.0] * 100)["p_two_sided"])

    def test_tail(self):
        self.assertAlmostEqual(CRITICAL, 1.9842169515864, places=11)
        self.assertEqual(probability(0.0), 1.0)
        self.assertGreater(probability(60), 0)
        self.assertGreater(probability(1.49999), probability(1.50001))
        self.assertAlmostEqual(probability(-1.9842169515864), 0.05, places=11)

    def test_holm_monotone(self):
        original = dict(a=0.01, b=0.012, c=0.0125, d=0.8)
        result = holm({k: dict(p_two_sided=v) for k, v in original.items()})
        self.assertEqual(result, dict(a=0.04, b=0.04, c=0.04, d=0.8))

    def test_minima_can_belong_to_different_scenarios(self):
        case = {
            s: dict(candidate=a, reference=b)
            for s, a, b in zip(SCENES, (7, 3, 6), (2, 5, 6), strict=True)
        }
        self.assertEqual(cluster(case), (1.0, 1))
        self.assertEqual(
            min(x["candidate"] - x["reference"] for x in case.values()), -2
        )


class Dispatch(unittest.TestCase):
    def setUp(self):
        entry = dict(
            input_hash="fixture",
            bound=200,
            strategy="s",
            reference="protect",
            recommendation="protect",
            score=100,
            realized=100,
            contacts=1,
            gross=100,
            spend=0,
            reserve=10,
            gain=100,
            friction=0,
            kept=1,
            moved=0,
            changed=0,
            dropped=0,
            added=0,
            withdrawn=1,
            calls=1,
            sms=0,
            app=0,
        )
        self.book = {k: entry.copy() for k in ORDER}

    def test_no_lookahead_and_protect_breaks_tie(self):
        self.book["value"].update(gross=500, realized=500)
        self.assertEqual(contrast(self.book)["ref"], "protect")
        for row in self.book.values():
            row["reference"] = "value"
        with self.assertRaisesRegex(ValueError, "look-ahead"):
            contrast(self.book)

    def test_reversal(self):
        self.book["candidate"].update(gain=105, score=105, realized=50, gross=50)
        for row in self.book.values():
            row["recommendation"] = "candidate"
        pair = contrast(self.book)
        self.assertEqual((pair["plan"], pair["delta"]), (5, -50))

    def test_compulsory_removal_is_free(self):
        self.book["value"].update(score=-500, realized=-500, friction=600)
        with self.assertRaisesRegex(ValueError, "ledger"):
            contrast(self.book)


class Releases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = read("publication/claims/results.json")["tables"]

    def test_all_tables_without_third_party_dependencies(self):
        actual = collect()
        self.assertEqual(actual["notice"], NOTICE)
        match(actual, self.saved)

    def test_snapshot_detects_a_small_p_change(self):
        altered = copy.deepcopy(self.saved)
        altered["v2_1_adaptive"]["studies"]["holm_p"]["refill"] *= 2
        with self.assertRaisesRegex(ValueError, "holm_p"):
            match(altered, self.saved)

    def test_join_split_text_runs(self):
        xml = '<d xmlns:t="urn:test"><t:p><t:t>1.</t:t><t:t>200</t:t></t:p></d>'
        self.assertEqual(list(pieces(xml)), ["1.200"])

    def test_stale_studio_slide_and_speaker_notes(self):
        doc, slides, notes = extract("studio")
        data = self.saved["v2_studio"]
        before = slides[3]
        for text in ("600 bộ dữ liệu", "Mỗi bộ dữ liệu được chấm hai lần"):
            with self.assertRaisesRegex(ValueError, "seed and input"):
                check_studio(doc, slides, notes + " " + text, data)
        slides[3] = before.replace("600 hạt", "600 bộ dữ liệu")
        with self.assertRaisesRegex(ValueError, "seed and input"):
            check_studio(doc, slides, notes, data)

    def test_stale_dispatch_and_wrong_fee(self):
        doc, slides, notes = extract("dispatch")
        args = self.saved["v2_2_dispatch"], self.saved["development_example"]
        with self.assertRaisesRegex(ValueError, "blocked"):
            check_dispatch(doc + " 44 người khác rút", slides, notes, *args)
        old = slides[2]
        slides[2] = old.replace("60 mã bị chặn", "60 khách rút đồng ý")
        with self.assertRaisesRegex(ValueError, "blocked"):
            check_dispatch(doc, slides, notes, *args)
        slides[2] = old
        slides[4] = slides[4].replace("|1.900|", "|1.901|")
        with self.assertRaisesRegex(ValueError, "missing report"):
            check_dispatch(doc, slides, notes, *args)

    def test_office_wrong_sign_even_when_elsewhere_correct(self):
        doc, slides, notes = extract("adaptive")
        slides[3] = slides[3].replace("−594,38", "+594,38") + "|−594,38"
        with self.assertRaisesRegex(ValueError, "slide P02"):
            check_adaptive(doc, slides, notes, self.saved["v2_1_adaptive"])


if __name__ == "__main__":
    unittest.main()
