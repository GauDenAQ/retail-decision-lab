"""Regression checks using only the published rehearsal and arithmetic boundary examples."""
from copy import deepcopy
import gzip
import math
import json
import unittest

from . import build as b


class Publication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.view = b.project()
        cls.first = b.document(gzip.decompress((b.DRY / "records" / "0001.json.gz").read_bytes()))["body"]

    def test_published_dry_data(self):
        data = self.view
        self.assertIsNone(data["approved"])
        self.assertEqual(data["notice"], b.NOTICE)
        self.assertEqual(data["dry"]["tail"], b.TAIL)
        self.assertEqual(len(data["dry"]["cases"]), 10)
        self.assertEqual(data["dry"]["primary"]["wins"], 7)
        self.assertEqual(data["dry"]["primary"]["losses"], 3)
        self.assertAlmostEqual(data["dry"]["primary"]["mean"], 103.50684299049674)
        saved = b.FILE.read_bytes()
        doc = json.loads(saved.removeprefix(b"const RESERVE_DATA = ").removesuffix(b";\n"))
        self.assertEqual(saved, b.javascript(doc))
        self.assertEqual(dict(doc, approved=None), data)
        self.assertTrue(doc["approved"] is None or doc["approved"]["mode"] == "trial")
        for field in ("seed", "selected_hash", "picks", "runtime", "streams", "plan_sha256", "prices"):
            self.assertNotIn(f'"{field}":'.encode(), b.javascript(data))
        self.assertNotIn(b"\r", b.javascript(data))

    def test_all_fields_and_actions(self):
        for case in self.view["dry"]["cases"]:
            self.assertEqual(len(case["plans"]), 43)
            self.assertEqual(set(case["methods"]), set(b.ARMS))
            self.assertNotIn("seed", case)
            for key, m in case["methods"].items():
                self.assertEqual(set(m), set(b.METRICS), key)
                for sc in b.SCENES:
                    self.assertAlmostEqual(m[sc], m[sc+"_net_k"]-m[sc+"_shortfall_k"]-m["fee_k"])
                self.assertAlmostEqual(m["score"], m["avg_net_k"] - m["fee_k"] - m["avg_shortfall_k"])
                self.assertGreaterEqual(m["aux_es95_k"] + 1e-8, m["aux_shortfall_k"])
            self.assertEqual(case["methods"]["keep"]["score"], -3300)
            self.assertEqual(case["methods"]["saturation"]["event"], 0)

    def test_dry_references_never_trigger_inference(self):
        self.assertEqual(self.view["dry"]["gates"]["risk"], {"status": "DISABLED"})
        self.assertEqual(self.view["dry"]["gates"]["economic"], {"status": "DISABLED"})
        with self.assertRaises(ValueError):
            b.summary((b.DRY / "summary.json").read_bytes(), b.SUMMARY, b.TAIL, "trial")
        with self.assertRaises(ValueError):
            b.summary((b.DRY / "summary.json").read_bytes(), b.SUMMARY, "0"*64, "dry")
        with self.assertRaises(ValueError):
            b.project(b.DRY / "summary.json", None, None)

    def test_exact_cutoffs_against_integer_tails(self):
        self.assertEqual(b.CUT, {"02": 11, "03": 19, "04": 28, "05": 37})
        self.assertEqual(b.RISK_CUT, 38)
        for n, c, factor in [(1024, 37, 40), (1000, 38, 20)]:
            for k in (c, c+1):
                left = sum(math.comb(n, j)*19**(n-j) for j in range(k+1))
                self.assertEqual(factor*left <= 20**n, k == c)
                if n == 1000:
                    self.assertAlmostEqual(b.binomial(k, .05), left/20**n, places=12)
        self.assertAlmostEqual(b.t_tail(b.T95), .05, places=10)
        self.assertAlmostEqual(b.t_tail(0), .5, places=12)
        self.assertAlmostEqual(b.t_tail(-b.T95), .95, places=10)

    def test_no_review_of_late_plans(self):
        for mutation in ("skip", "stop", "change", "bound", "worse"):
            rec = deepcopy(self.first)
            trace = rec["calibration"]["05"]["conditional"]
            if mutation == "skip":
                trace["counts"].append(0)
            elif mutation == "stop":
                trace["counts"][0] = 38
            elif mutation == "change":
                trace["selected"] = "saturation"
            elif mutation == "bound":
                rec["plans"][2]["upper_k"] = rec["plans"][2]["plan_value_k"] - .01
                rec["plans_hash"] = b.digest(rec["plans"])
            else:
                rec["selected"]["conditional"] = []
                rec["selected_hash"] = b.digest(rec["selected"])
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                b.path_data(rec)

    def test_region_sum_or_net_reuse_rejected(self):
        for mutation in ("el", "cash", "fee", "flag", "count", "tail", "capital"):
            method = deepcopy(self.first["methods"]["conditional"])
            world = method["worlds"]["shift"]
            if mutation == "el":
                world["score"] -= world["el_k"]
            elif mutation == "cash":
                world["regions_k"][0] += .001
            elif mutation == "fee":
                world["fee_k"] += .01
            elif mutation == "flag":
                method["event"] = False
            elif mutation == "count":
                method["diagnostic"]["union"] = 2049
            elif mutation == "tail":
                method["diagnostic"]["es95_k"] = -1
            else:
                world["plan_capital_k"] += 1000
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                b.reduce_method(method, 0)

    def test_gate_logic_from_arithmetic_examples_only(self):
        # No portfolios, seeds, outcomes or inferred pilot results.
        def upper(k):
            lo, hi = 0., 1.
            for _ in range(56):
                mid = (lo+hi)/2
                if b.binomial(k, mid) > .05:
                    lo = mid
                else:
                    hi = mid
            return (lo+hi)/2

        for k, effect, se, verdict in ((39, 4, 1, "NOT_OPENED"), (38, 4, 1, "PASS"),
                                       (38, 0, 1, "FAIL"), (38, 4, 0, "ZERO_VARIANCE")):
            arm = dict(events=k, p=b.binomial(k, .05), upper95=upper(k), threshold_met=k <= 38)
            economic = dict(status=verdict, p=None, lower95=None)
            if verdict in ("PASS", "FAIL"):
                economic.update(p=b.t_tail(effect/se), lower95=effect-b.T95*se)
            g = dict(risk=dict(status="PASS" if k <= 38 else "FAIL",
                               arms={f: arm for f in b.FAMILIES}), economic=economic, passed=verdict == "PASS")
            value = dict(manifest=dict(mode="trial"), gates=g, primary=dict(mean=effect, se=se),
                         methods={f: dict(event=k/1000) for f in b.FAMILIES})
            self.assertEqual(b.gates(value)["economic"]["status"], verdict)
            g["passed"] = not g["passed"]
            with self.assertRaises(ValueError):
                b.gates(value)


if __name__ == "__main__":
    unittest.main()
