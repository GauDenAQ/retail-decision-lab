"""Pure tests, no production archive or solver needed."""
from copy import deepcopy
from fractions import Fraction
from gzip import compress
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from . import METHODS, NOTICE, PRICES, REGISTRATION, SCALE, ZERO
from .audit import advance, certificate, check_picks, first_pass, gaps, primary, tally
from .evidence import Store, compare, timing
from .proof import canonical, cap, digest, quantize, verify_all
from .report import improvement_bounds

HERE = Path(__file__).resolve().parent


def sample():
    use = [1,0,0,50]
    low = 100*SCALE
    prices = [0.]*4
    solver = dict(search_code=0, eligible_positive=1, iterations=1, response_sha256="2"*64,
                  status="FEASIBLE", method="dual_repair", variables=1, raw_prices=prices)
    first = first_pass(dict(start=0, size=10000, edges=1, picks=[0], used=use,
                            fingerprint="3"*64, raw=prices, solver=solver, objective_k=0.1,
                            columns=[[cap(0),0.0],[use,0.1]]), 0)
    proof = dict(mix=[[0.,1.]], prices=[prices], iterations=3, code=0, variables=6,
                 response_sha256="1"*64)
    config = dict(proof=dict(P=proof, F=deepcopy(proof)),
                  settings=[dict(prices={p:cap(0) for p in PRICES},
                                 targets={k:cap(1) for k in METHODS})])
    second = dict(start=0, size=10000, edges=1, picks=dict(free=[0], pooled=[0]),
                  old_terms_k=0.1, solver=dict(free=solver, pooled=solver),
                  schedules={m:dict(used=list(use), contacts=1, ticks=low, lower_vnd=100,
                                    prefix_ok=True) for m in METHODS},
                  terms=dict.fromkeys(PRICES, low), total_ticks=dict.fromkeys(PRICES, low))
    best = dict(winner="v0", lower_vnd=100, upper_vnd=100, gap_vnd=0)
    result = dict(schedules=deepcopy(second["schedules"]), bounds=dict.fromkeys(PRICES,100),
                  status="FEASIBLE", prefix=best, final=best)
    return [first], config, second, result


def tiny(fixture):
    a, p, b, s = fixture
    return tally(a, p, lambda _: b, lambda: s)


class IntegralClaims(unittest.TestCase):
    def test_missing_denominator_ties_do_not_hit(self):
        row, _ = tiny(sample())
        self.assertEqual(row["metrics"]["g0"], 0)
        self.assertFalse(row["metrics"]["hit"])
        self.assertIsNone(row["gap_saved_fraction"])

    def test_inclusive_raw_threshold_separate_lower_rule(self):
        self.assertTrue(gaps(dict(v0=105, nested=104), dict(v0=100, pooled=100))[2])
        self.assertFalse(gaps(dict(v0=105, nested=105), dict(v0=100, pooled=100))[2])
        self.assertFalse(gaps(dict(v0=105, nested=101), dict(v0=100, pooled=99))[2])

    def test_nested_can_raise_upper_while_gap_falls(self):
        old = 171438645
        upper = dict(v0=old, shared=171439074, nested=old+747)
        lo = dict(v0=old-10771, pooled=old-353)
        self.assertEqual(gaps(upper, lo), (10771, 1100, True))
        self.assertEqual(min(upper.values())-lo["pooled"], 353)

    def test_threshold_is_twenty_of_thirty(self):
        for hits in (0,19,20,30):
            t = primary([dict(hit=i<hits, g0=5) for i in range(30)])
            self.assertEqual(t["confirmed"], hits >= 20)
            if not hits:
                self.assertEqual(t["p_value"], 1)
            if hits == 30:
                q = Fraction(1)
                for i in range(30):
                    q *= Fraction(2**61-i, 2**62-i)
                self.assertEqual(Fraction(int(t["numerator"]),int(t["denominator"])), q)
        with self.assertRaises(ValueError):
            primary([dict(hit=True,g0=1)]*33)

    def test_cannot_relabel_final_as_prefix(self):
        rows = dict(v0=dict(ticks=2*SCALE, prefix_ok=True),
                    pooled=dict(ticks=3*SCALE+1, prefix_ok=True),
                    free=dict(ticks=5*SCALE, prefix_ok=False))
        limits = dict(v0=6*SCALE, shared=5*SCALE, nested=3*SCALE+5)
        self.assertEqual(certificate(rows, limits, True),
                         dict(lower_vnd=3,upper_vnd=4,gap_vnd=1,winner="pooled"))
        self.assertEqual(certificate(rows, limits, False)["gap_vnd"], 0)
        limits["nested"] = 3*SCALE
        with self.assertRaisesRegex(ValueError, "tick"):
            certificate(rows, limits, True)

    def test_prefix_does_not_recover(self):
        before = dict(used=[50,0,0,25_000_050], ticks=70, prefix_ok=False)
        current = dict(used=[51,0,0,25_000_100], contacts=51, ticks=90, lower_vnd=0, prefix_ok=True)
        with self.assertRaisesRegex(ValueError, "sticky"):
            advance(before, current, cap(2), 2, 1)
        current.update(prefix_ok=False)
        advance(before, current, cap(2), 2, 1)

    def test_strict_indices(self):
        for picks in ([0,0], [False], [1.0], [3], [-1]):
            with self.assertRaises(ValueError):
                check_picks(picks, 3)

    def test_price_ceil_without_rounded_multiplication(self):
        self.assertEqual(quantize([0.,0.,0.,0.1])[-1], 100001)

    def test_lp_wrong_price_target_weights_and_gain(self):
        for mutate in ("price", "target", "mix", "gap"):
            a, p, _, _ = sample()
            if mutate == "price":
                p["settings"][0]["prices"]["nested"][3] = 1
            elif mutate == "target":
                p["settings"][0]["targets"]["free"][3] -= 50
            elif mutate == "mix":
                p["proof"]["P"]["mix"][0][1] = 0.5
            else:
                p["proof"]["P"]["mix"] = [[1.,0.]]
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                verify_all(a[0]["raw"], [a[0]["columns"]], p)

    def test_ledger_mutations(self):
        for field in ("floor","ticks","sum","lower","duplicate","contacts","final","resource"):
            fixture = sample()
            a, p, b, s = fixture
            if field == "floor":
                b["schedules"]["pooled"]["lower_vnd"] += 1
            if field == "ticks":
                b["schedules"]["v0"]["ticks"] += 300
            if field == "sum":
                b["total_ticks"]["v0"] += 1
            if field == "lower":
                b["terms"]["nested"] -= 1
            if field == "duplicate":
                b["picks"]["free"].append(0)
            if field == "contacts":
                b["schedules"]["free"]["contacts"] = True
            if field == "final":
                s["final"]["winner"] = "pooled"
            if field == "resource":
                b["schedules"]["pooled"]["used"][3] = 25_000_050
            with self.subTest(field=field), self.assertRaises(ValueError):
                tiny(fixture)

    def test_true_gain_is_bracketed_even_when_negative(self):
        for base, target in ((100, 103), (100,99), (100,100)):
            bounds = improvement_bounds(base, target, 3, 2)
            for actual0 in (base,base+2.99):
                for actual1 in (target,target+1.99):
                    pct = 100*(actual1-actual0)/actual0
                    self.assertLessEqual(bounds["model_delta_low_pct"], pct)
                    self.assertGreaterEqual(bounds["model_delta_high_pct"], pct)


class ArchiveClaims(unittest.TestCase):
    def test_charge_once_peak_not_sum(self):
        done = dict(attempts=1, bytes=150000, check_s=1., cpu_s=3., elapsed_s=4.,
                    head=ZERO, last_build_s=1., lp_s=0.1, metrics={}, peak_mib=66.,
                    plan=ZERO, steps=5, v0_build_s=1., v0_check_s=1., v0_s=2., v0_temp_bytes=501)
        checked = dict(peak_mib=68., elapsed_s=7., cpu_s=2., lp_s=0.2, recheck_s=3., replay_s=1.)
        cfg = dict(memory_mib=68, seconds=7, n=10000, disk_mib=1)
        result = timing(done, checked, [], cfg)
        self.assertEqual(result["charged_s"], 7.)
        self.assertEqual(result["recorded_peak_mib"], 68.)
        self.assertEqual(result["disk_bytes"], 150501)
        for state, change in [(checked,dict(recheck_s=7.)), (cfg,dict(memory_mib=67)),
                              (done,dict(v0_temp_bytes=1<<20)), (done,dict(attempts=2)),
                              (checked,dict(peak_mib=float("nan"))), (done,dict(check_s=-1.)),
                              (cfg,dict(seconds=6))]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                timing(done|change if state is done else done, checked|change if state is checked else checked,
                       [], cfg|change if state is cfg else cfg)

    def test_bad_event_even_after_rehash(self):
        row = dict(seq=0, index=0, kind="GATE", stage="100k", registration=REGISTRATION,
                   data={}, time_ns=100, prev="1"*64, disclaimer=NOTICE)
        raw = canonical(dict(**row, sha256=digest(row)))
        with ZipFile(BytesIO(), "w") as z:
            z.writestr("00000.event", raw)
            with self.assertRaisesRegex(ValueError, "event identity"):
                Store(z).event("100k", 0, ["GATE"])

    def test_bad_archive_shape(self):
        with ZipFile(BytesIO(), "w") as z:
            z.writestr("case.json.gz",compress(b'{"a":0,"a":0}\n'))
            z.writestr("../outside.txt",b"extra")
            a = Store(z)
            with self.assertRaisesRegex(ValueError, "duplicate key"):
                a.read("case.json.gz","first")
            with self.assertRaisesRegex(ValueError, "unknown"):
                a.inventory()

    def test_comparison_no_tolerance_for_money_type_or_time(self):
        a = dict(resources=dict(seconds=2.0),metrics=dict(hit=True,lower_vnd=3))
        for k, v in [("seconds", 2.000000001), ("hit",1), ("lower_vnd",4), ("lower_vnd",3.)]:
            b = deepcopy(a)
            b["resources" if k=="seconds" else "metrics"][k] = v
            with self.assertRaises(ValueError):
                compare(a,b)

    def test_saved_campaign_tables(self):
        data = json.loads((HERE/"claims.json").read_text(encoding="utf8"))
        self.assertEqual(data["disclaimer"],NOTICE)
        self.assertEqual(data["primary"]["hits"], 30)
        self.assertEqual(data["campaign"]["blocks"]-data["campaign"]["distinct_blocks"],30)
        self.assertEqual(data["campaign"]["edges"]-data["campaign"]["distinct_edges"],5367168)
        self.assertEqual(data["stages"]["100k"]["distribution"]["upper_drop_vnd"]["low"],-747)
        for stage in data["stages"].values():
            t = stage["total"]
            self.assertEqual(t["gap_reduction_vnd"],t["upper_drop_vnd"]+t["lower_gain_vnd"])
            self.assertEqual(t["required_violations"],0)


if __name__ == "__main__":
    unittest.main()
