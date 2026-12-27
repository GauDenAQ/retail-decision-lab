"""Synthetic evidence only. Mutation probes stay entirely in memory.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from copy import deepcopy
from math import atan, pi, sqrt
from pathlib import Path
import json
import unittest
from unittest.mock import patch

from . import N, NOTICE, ROOT
from .inference import critical, describe, event, gates, student_tail
from .ledger import HEADER, INTEGERS, check_fallback, check_row, read_panel
from .verify import HISTORY, PINS, canonical, check_plan, compare, execution, pinned, verify


class TestsInference(unittest.TestCase):
    def test_boundary(self):
        self.assertLess(event(38)["p"], .05)
        self.assertTrue(event(38)["threshold_met"])
        self.assertGreater(event(39)["p"], .05)
        self.assertGreater(event(39)["upper95"], .05)
        self.assertAlmostEqual(event(0)["upper95"], 1-.05**(1/N), places=14)
        self.assertEqual(event(N)["upper95"], 1.)
        for x in (True, -1, 39., N+1):
            with self.assertRaises(ValueError):
                event(x)

    def test_student_integral(self):
        for x in (-4., 0., 1., 2.99, 3., 10.):
            self.assertAlmostEqual(student_tail(x, 1), .5-atan(x)/pi, places=14)
        self.assertAlmostEqual(critical(), 1.6463803454276, places=11)
        self.assertAlmostEqual(student_tail(critical()), .05, places=13)
        # scipy.stats.t.sf(10, 999) with SciPy 1.15.3, used as an external test fixture only.
        self.assertAlmostEqual(student_tail(10.) / 8.354109413435773e-23, 1., places=10)
        self.assertLess(student_tail(3.), student_tail(2.999999))

    def test_sequential_gates(self):
        for a, b in [(38, 39), (39, 0), (39, 39)]:
            g = gates(dict(scalar=a, conditional=b), describe([1., 2.] * 500))
            self.assertFalse(g["passed"])
            self.assertEqual(g["economic"]["status"], "NOT_OPENED")
            self.assertIsNone(g["economic"]["p"])
        counts = dict(conditional=38, scalar=38)
        self.assertEqual(gates(counts, describe([1.] * N))["economic"]["status"], "ZERO_VARIANCE")
        self.assertEqual(gates(counts, describe([1., -1.] * 500))["economic"]["status"], "FAIL")
        self.assertTrue(gates(counts, describe([1., 2.] * 500))["passed"])

    def test_trim_and_ties(self):
        v = [1., -1.] * 499 + [1e-8, -1e-8]
        x = describe(v)
        self.assertEqual(x["removed_positions"], list(range(1, 11)))
        self.assertEqual(x["ties"], 2)
        self.assertEqual(x["mean"], x["trimmed_mean"])
        self.assertAlmostEqual(x["se"], sqrt(998/(999*1000)))
        self.assertAlmostEqual(describe(list(range(N)))["p10"], 99.9)
        with self.assertRaises(ValueError):
            describe(v[:-1])


class TestsRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {k: (ROOT/k).read_bytes() for k in PINS}
        cls.text = {k: pinned(k, v) for k, v in cls.raw.items()}
        cls.seeds = json.loads(cls.text["reserve-plan.json"])
        cls.manifest = json.loads(cls.text["manifest.json"])
        cls.log = cls.text[HISTORY]
        cls.first = cls.text["scores.csv"].split("\n", 16)[:16]

    def test_full_panel_and_post_hoc(self):
        result = verify()
        self.assertTrue(result["verified"])
        self.assertEqual(result["rows"], 15_000)
        self.assertEqual(result["execution"]["batches"], 40)
        self.assertEqual(result["disclaimer"], NOTICE)
        self.assertTrue(result["gates"]["passed"])
        self.assertEqual(result["primary"]["wins"], 679)
        self.assertAlmostEqual(result["primary"]["mean"], 106.138939434432)
        self.assertAlmostEqual(result["gates"]["economic"]["lower95"], 88.58472641744)
        h = result["post_hoc"]
        self.assertEqual(h["event_scalar_conditional"], {"00":965, "01":7, "10":2, "11":26})
        self.assertEqual(h["tradeoffs"]["wins_higher_es"], 619)
        self.assertEqual(h["tradeoffs"]["wins_higher_frequency"], 577)
        self.assertEqual(h["tradeoffs"]["wins_higher_frequency_and_shortfall"], 571)
        self.assertEqual(h["conditional_groups"]["fallback"]["wins"], 0)
        self.assertEqual(h["conditional_groups"]["fallback"]["n"], 41)
        self.assertEqual(len(h["economic_shortfalls"]), 1)
        self.assertEqual(h["economic_shortfalls"][0]["position"], 260)
        self.assertAlmostEqual(h["es_break_even"], .29891384346494)
        case = next(v for v in h["es_price_sensitivity"] if v["price"] == .30)
        self.assertAlmostEqual(case["mean"], -.3856746859058)
        self.assertEqual(case["wins"], 519)

    def test_windows_checkout_single_read(self):
        data = {name: buf if name == HISTORY else buf.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                for name, buf in self.raw.items()}
        reads = []
        def read(path):
            reads.append(path)
            return data[path.name]
        with patch.object(Path, "read_bytes", read):
            self.assertTrue(verify()["verified"])
        self.assertCountEqual(reads, [ROOT/name for name in PINS])

    def test_hash_and_endings(self):
        for name, data in self.raw.items():
            with self.assertRaises(ValueError):
                pinned(name, b"x" + data[1:])
        with self.assertRaisesRegex(ValueError, "execution CRLF"):
            pinned(HISTORY, self.raw[HISTORY].replace(b"\r\n", b"\n"))
        with self.assertRaisesRegex(ValueError, "mixed"):
            pinned("scores.csv", self.text["scores.csv"].encode().replace(b"\n", b"\r\n", 1))

    def test_plan_order_and_identity(self):
        for x in (self.seeds[1:], self.seeds[::-1], [self.seeds[-1], *self.seeds[1:]],
                  [True, *self.seeds[1:]], [2_100_000_000, *self.seeds[1:]]):
            with self.assertRaises(ValueError):
                check_plan(canonical(x), self.manifest)
        with self.assertRaises(ValueError):
            check_plan(canonical(self.seeds), dict(self.manifest, mode="dry"))

    def test_execution_invariants_after_decoding(self):
        rows = [json.loads(v) for v in self.log.splitlines()]
        for i, key, x in [(1, "before", 0), (1, "complete", True), (-1, "complete", False),
                          (-1, "summary_sha256", "0"*64), (-1, "tail_sha256", "1"*64),
                          (1, "tail_sha256", rows[0]["tail_sha256"]), (2, "seed_times_s", []),
                          (2, "captured", rows[0]["captured"]), (1, "wall_s", .001)]:
            altered = deepcopy(rows)
            altered[i][key] = x
            with self.assertRaises(ValueError):
                execution("".join(map(canonical, altered)))
        with self.assertRaises(ValueError):
            execution("".join(map(canonical, rows[:-1])))

    def test_order_and_content_after_decoding(self):
        for j, value in ((0,"2"), (1,str(self.seeds[1])), (2,"candidate"), (3,"2"),
                         (4,"1"), (5,"165001"), (6,"15001"), (7,"nan"), (8,"-1"),
                         (9,"61"), (-2,"0.989"), (-1,"")):
            item = self.first[1].split(",")
            item[j] = value
            with self.assertRaisesRegex(ValueError, "CSV 1/baseline"):
                read_panel(self.first[0]+"\n"+",".join(item), self.seeds)
        with self.assertRaisesRegex(ValueError, "CSV schema"):
            read_panel(self.first[0]+",x", self.seeds)
        with self.assertRaisesRegex(ValueError, "CSV 2/baseline"):
            read_panel("\n".join(self.first), self.seeds)

    def test_fee_loss_and_sensitivities(self):
        row = {k:(int(x) if k in INTEGERS else float(x))
               for k, x in zip(HEADER[3:-1], self.first[1].split(",")[3:-1])}
        check_row(row, "baseline")
        for key in ("base", "shift", "reversal", "fee_k", "reserve_pct", "score", "wide_score",
                    "avg_net_k", "avg_shortfall_k", "weight0", "weight50", "penalty0", "penalty2"):
            with self.assertRaisesRegex(ValueError, "derived"):
                check_row({**row, key:row[key]+1e-6}, "baseline")
        with self.assertRaisesRegex(ValueError, "derived field base"):
            check_row(dict(row, base=row["base"]-row["base_el_k"]), "baseline")
        for key, bad in [("aux_es95_k", 0.), ("aux_union", 0.), ("aux_total", .1),
                         ("aux_more_use", 0.), ("aux_shortfall_k", -1.)]:
            with self.assertRaises(ValueError):
                check_row({**row, key:bad}, "baseline")

    def test_saturation_equality_on_all_fields(self):
        sat = {k:(int(x) if k in INTEGERS else float(x))
               for k, x in zip(HEADER[3:-1], self.first[6].split(",")[3:-1])}
        x = dict(sat, fallback=1)
        check_fallback(dict(saturation=sat, conditional=x))
        for k in ("event", "score", "aux_union", "base_el_k"):
            with self.assertRaises(ValueError):
                check_fallback(dict(saturation=sat, conditional={**x, k:x[k]+1}))

    def test_report_rejects_rounded_tails_and_missing_pairs(self):
        src = json.loads(self.text["summary.json"])
        for key, field, value in [("primary", "n", 1000.), ("primary", "mean", 0.),
                                  ("primary", "removed_positions", [])]:
            bad = deepcopy(src)
            bad[key][field] = value
            with self.assertRaises(ValueError):
                compare(src, bad)
        bad = deepcopy(src)
        bad["gates"]["economic"]["p"] = 0.
        with self.assertRaisesRegex(ValueError, "tail"):
            compare(src, bad)
        bad = deepcopy(src)
        del bad["paired"]["score"]
        with self.assertRaisesRegex(ValueError, "keys"):
            compare(src, bad)
