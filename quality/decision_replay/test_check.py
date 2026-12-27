"""Small direct counterexamples and in-memory mutations, without additional seeds."""
from __future__ import annotations

from io import BytesIO
import json
from zipfile import ZipFile
import math
import unittest
from unittest.mock import patch

from . import archive, mix
from .__main__ import PINS, mismatch, validate
from .check import assert_metrics, paired, t95, encode
from .economics import (p01_plan, p01_score, certify_offers, p07_plan, p07_score, region_bound,
                       calendar, inventory, upward, require_periodic)
from .evidence import HERE, Invalid, decode, same, load_case, sha, PROJECTS


def feasible(rows, objective, **fields):
    return dict(rows=rows, objective=objective, status="FEASIBLE", gap=None, bound=None, **fields)


def outreach():
    return dict(n=2, capacities=[1], budget=8, fees=[0.5], gift=[3.5],
                id=[0, 1], channel=[0, 0], eligible=[True, True], product=[0, 0], cost=[4.0, 4.0],
                consent=[True, True], recent=[1, 0], contact_limit=2, days=[2, 29], day=[2, 29],
                base=[0.25, 0.25], response=[0.5, 0.125], margin=[100.0], shift_share=0.12,
                value=[17.25, -13.4375], risk=[0.10, 0.10])


def shift():
    def item(i, prev):
        return dict(id=i, region=0, skill=0, minutes=10, due=10, value=40.0, switch=18.0, previous=prev)
    jobs = [item(0, None), item(1, 1), item(2, None)]
    data = dict(staff=[dict(minutes=20, skills=[0], region=0)], jobs=jobs)
    plan = feasible([dict(id=1, staff=0), dict(id=0, staff=0)], 62.0, queue=[2])
    return data, plan


def atm():
    return dict(ids=[2], capacities=[5], initial=[4], terminal=[2], forecast=[[3, 3]],
                visits=2, trip_cost=25, holding=1, penalty=12)


class Arithmetic(unittest.TestCase):
    def test_student_closed_forms(self):
        self.assertAlmostEqual(t95(2), math.tan(math.pi * 0.475), 12)
        self.assertAlmostEqual(t95(3), math.sqrt(2) * 0.95 / math.sqrt(1 - 0.95**2), 12)
        self.assertAlmostEqual(t95(5), 2.7764451051978, 12)
        self.assertAlmostEqual(t95(10), 2.2621571627982, 12)
        s = paired([1e-8, 0.0, -1e-8, 1.0, -1.0])
        self.assertEqual((s["wins"], s["ties"], s["losses"]), (1, 3, 1))
        with self.assertRaises(Invalid):
            paired([1.0, float("nan")])

    def test_numbers_and_duplicate_keys(self):
        for bad in (b'{"a":0,"a":1}', b'{"a":NaN}', b'[1e400]'):
            with self.assertRaises(Invalid):
                decode(bad)
        for x, y in [(True, 1), (1, 1.0), (0.0, -0.0)]:
            with self.assertRaises(Invalid):
                same(x, y, "type")

    def test_rounding_outward(self):
        self.assertEqual(upward(1, 2), 0.5)
        self.assertEqual(upward(1, 3), math.nextafter(1 / 3, math.inf))
        self.assertEqual(upward(1, 10), 0.1)

    def test_commitment_versus_outlay_and_harm(self):
        d = outreach()
        for i, want, harm in [(0, 17.25, 0), (1, -13.4375, 1)]:
            plan = feasible([dict(offer=i, id=i, channel=0)], want)
            ledger = p01_plan(d, plan)
            scored, extra = p01_score(d, plan, [[1.0, 1.0]] * 3, ledger)
            self.assertEqual(scored["kpi"], want)
            self.assertEqual(scored["committed_k"], 4.0)
            self.assertEqual(scored["expected_cost_k"], 0.5 + d["response"][i] * 3.5)
            self.assertEqual(scored["harmful"], harm)
            self.assertEqual(extra["negative_net_contacts"], harm)

    def test_bad_contact(self):
        d = outreach()
        r = dict(offer=0, id=0, channel=0)
        for key, bad, reason in [
            ("consent", [False, True], "contact rules"), ("recent", [2, 0], "contact rules"),
            ("budget", 3.999, "budget"), ("capacities", [0], "capacity"),
            ("eligible", [False, True], "identity"), ("cost", [0.5, 4.0], "commitment")
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(Invalid, reason):
                p01_plan(dict(d, **{key: bad}), feasible([r], 17.25))
        with self.assertRaisesRegex(Invalid, "duplicate"):
            p01_plan(d, feasible([r, r], 34.5))

    def test_price_bound(self):
        d = outreach()
        winner = dict(rows=[dict(offer=0)], prices=[1.25, 0.25], bound=18.25,
                    variables=1, eligible_positive=1)
        cert = certify_offers(d, winner)
        for key in ("binary", "exact_vnd"):
            self.assertEqual(cert[key]["upper_outward_k"], 18.25)
            self.assertEqual(cert[key]["optimality_gap_at_most_k"], 1.0)
        for edited in [dict(prices=[-0.1, 0.25]), dict(prices=[1.25]), dict(bound=17.25)]:
            with self.assertRaises(Invalid):
                certify_offers(d, dict(winner, **edited))

    def test_exact_due_and_pending_job(self):
        d, plan = shift()
        account = p07_plan(d, plan)
        result, extra = p07_score(d, plan, [1.0, 2.0, 10.0], account)
        self.assertEqual((result["switches"], result["switch_cost_k"], result["kpi"]), (1, 18.0, 102.0))
        self.assertEqual((result["late_count"], extra["served_after_due"], extra["lateness_minutes"]), (2, 1, 10))
        self.assertEqual(region_bound(d), (80.0, 3))

    def test_capacity_skill_queue(self):
        d, plan = shift()
        for which, bad in [("minutes", 19), ("region", 1), ("skills", [1])]:
            with self.assertRaises(Invalid):
                p07_plan(dict(d, staff=[dict(d["staff"][0], **{which: bad})]), plan)
        for q in ([], [0], [2, 2], [2, 0], [True]):
            with self.assertRaises(Invalid):
                p07_plan(d, dict(plan, queue=q))


    def test_empty_visit_cost_and_shortage(self):
        d = atm()
        ledger, _ = inventory(d, {(2, 0): 3}, [[3, 3]])
        self.assertEqual((ledger["trips"], ledger["empty_trips"], ledger["delivered_bundles"]), (1, 1, 0))
        self.assertEqual((ledger["holding_k"], ledger["terminal_cost_k"], ledger["shortage_cost_k"]), (1, 24, 24))
        self.assertEqual(ledger["shortage_k"], 10000)
        self.assertEqual(ledger["kpi"], -74)
        self.assertEqual(ledger["fill_rate"], 4 / 6)
        self.assertEqual(inventory(d, {}, [[0, 0]])[0]["fill_rate"], None)

    def test_calendar_limits(self):
        d = atm()
        stop = dict(id=2, day=1, target=5)
        for rows in [[stop, stop], [dict(stop, target=6)], [dict(stop, day=2)], [dict(stop, id=0)],
                     [dict(stop, day=False)], [stop] * 3]:
            with self.assertRaises(Invalid):
                calendar(d, dict(rows=rows))

    def test_native_score_and_metric_tampering(self):
        basic = dict(kpi=10.0, served=10)
        saved = dict(**basic, status="FEASIBLE", bound=15.0, gap=0.5, runtime_s=0.01)
        for altered, stored in [(dict(served=9, kpi=10.0), 10.0), (dict(kpi=10.0), 10.0),
                               (dict(basic, kpi=10.01), 10.0), (basic, math.nextafter(10.0, 11.0))]:
            with self.assertRaises(Invalid):
                assert_metrics(altered, {"native_order_k": stored}, saved)


    def test_periodic_rotation(self):
        require_periodic({(3, 1): 10, (3, 6): 10, (3, 11): 10}, 14)
        require_periodic({(3, 13): 10, (3, 3): 10, (3, 8): 10}, 14)
        with self.assertRaisesRegex(Invalid, "periodic"):
            require_periodic({(3, 1): 10, (3, 7): 10, (3, 11): 10}, 14)

    def test_only_binary_over_budget(self):
        d = outreach()
        d.update(budget=0.3, fees=[0.1], gift=[0.0, 0.1], product=[0, 1], cost=[0.1, 0.2],
                 capacities=[2])
        # The integer-VND comparison is exact at 300, but binary 0.1 + 0.2 exceeds binary 0.3.
        plan = feasible([dict(id=i, offer=i, channel=0) for i in (0, 1)], sum(d["value"]))
        with self.assertRaisesRegex(Invalid, "binary budget"):
            p01_plan(d, plan)

    def test_partition_exclusive(self):
        def rows(values):
            return {"rows": [dict(id=i, offer=o) for i, o in values]}
        actions = dict(solve=rows([(1, 2), (2, 4), (3, 5)]), greedy=rows([(1, 2), (2, 7), (4, 6)]))
        _, result = mix.partition(actions)
        self.assertEqual(result, dict(unchanged={1}, changed={2}, solve_only={3}, greedy_only={4}))
        actions["solve"]["rows"].append(dict(id=3, offer=9))
        with self.assertRaisesRegex(Invalid, "repeated"):
            mix.partition(actions)


class ScopeAndIntegrity(unittest.TestCase):
    def test_read_scope(self):
        names = list(archive.names())
        self.assertEqual(len(set(names)), 223)
        self.assertEqual(len(names), 223)
        run = PROJECTS["P01"][0]
        valid = (run, "3127", "P01", "metrics.json")
        data = BytesIO()
        with ZipFile(data, "w") as z:
            z.writestr("runs/" + "/".join(valid), b"{}")
        with ZipFile(data) as z:
            src = archive.Cases(z)
            for invalid in ((run, "..", "P01", "metrics.json"), (run, "3127", "P03", "metrics.json"),
                            ("other", "series.json"), (run, "3127", "P01", "test.exe")):
                with self.assertRaisesRegex(Invalid, "scope"):
                    src.read(invalid)
            self.assertEqual(src.read(valid), b"{}")
            with self.assertRaisesRegex(Invalid, "twice"):
                src.read(valid)
            with self.assertRaisesRegex(Invalid, "incomplete"):
                src.done()

    def test_new_seed_refused_before_read(self):
        with self.assertRaisesRegex(Invalid, "scope"):
            load_case(None, "P13", {}, 5)

    def test_archive_length_and_digest(self):
        payload = b"abc"
        with patch.dict(archive.ARCHIVE, {"bytes": len(payload), "sha256": sha(payload)}):
            stream = BytesIO(payload)
            archive.check_file(stream)
            self.assertEqual(stream.tell(), 0)
            with self.assertRaisesRegex(Invalid, "length"):
                archive.check_file(BytesIO(payload + b" "))
            with self.assertRaisesRegex(Invalid, "SHA"):
                archive.check_file(BytesIO(b"abd"))

    def test_original_references_required(self):
        with self.assertRaisesRegex(Invalid, "document pins"):
            archive.references(lambda key: b"{}")

    def test_corrupt_results_not_accepted(self):
        for name in PINS:
            raw = (HERE / name).read_bytes()
            validate(name, raw, encode(decode(raw)))
            with self.assertRaisesRegex(Invalid, "SHA-256"):
                validate(name, raw + b" ", raw + b" ")
            counterfeit = json.loads(raw)
            counterfeit["source_commit"] = "changed"
            with self.assertRaisesRegex(Invalid, "differs"):
                validate(name, raw, encode(counterfeit))

    def test_diagnostic_location_only(self):
        self.assertEqual(mismatch({"a": [0.0]}, {"a": [-0.0]}), "$.a[0] expected=0.0 observed=-0.0")
        self.assertEqual(mismatch({"x": "stored"}, {"x": "changed"}), "$.x")
        self.assertEqual(mismatch({"x": 1}, {"x": True}), "$.x type")
        self.assertIsNone(mismatch({"x": 1}, {"x": 1}))

    def test_p13_terminal_contribution(self):
        case = decode((HERE / "results.json").read_bytes())["projects"]["P13"]["cases"][1]
        self.assertEqual(case["seed"], 9001)
        a, b = case["methods"]["solve"], case["methods"]["buffered"]
        self.assertEqual(a["operating_cost_k"] - b["operating_cost_k"], 1)
        self.assertEqual(a["terminal_cost_k"] - b["terminal_cost_k"], 888)
        self.assertEqual(case["paired_delta_k"]["buffered"], -889)

    def test_p01_partition_reconciles_each_seed(self):
        cases = decode((HERE / "results.json").read_bytes())["projects"]["P01"]["cases"]
        saved = decode((HERE / "composition.json").read_bytes())
        same(mix.report(saved["cases"]), saved, "P01 group totals")
        for case, part in zip(cases, saved["cases"], strict=True):
            self.assertEqual(case["seed"], part["seed"])
            self.assertAlmostEqual(case["paired_delta_k"]["greedy"], part["all_delta_k"], places=8)
            self.assertEqual(part["groups"]["unchanged"]["delta_k"], 0)
            for method in ("greedy", "solve"):
                values = case["methods"][method]
                for key in ("contacts", "harmful"):
                    self.assertEqual(sum(g[method][key] for g in part["groups"].values()), values[key])
                self.assertAlmostEqual(math.fsum(g[method]["kpi_k"] for g in part["groups"].values()),
                                       values["kpi"], places=8)


if __name__ == "__main__":
    unittest.main()
