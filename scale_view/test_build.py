"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""
from copy import deepcopy
from fractions import Fraction
import json
from math import comb
import unittest
from unittest.mock import patch

from . import build as b


def mock_ledger(stages=1):
    """In-memory plumbing fixture only. No seed, proposal or actual outcome."""
    pin = b.digest(b"mock-registration")
    history = []
    prev = b.ZERO
    completed = dict.fromkeys(b.SLOTS, 0)
    no_hits = dict(hits=0, zero=30, numerator=str(comb(2**62, 30)),
                   denominator=str(comb(2**62, 30)), confirmed=False, p_value=1.)
    digest = lambda tag: b.digest(tag.encode("ascii"))

    def add(kind, k, payload):
        nonlocal prev
        event = dict(seq=len(history), prev=prev, stage=slot, index=k, registration=pin,
                     kind=kind, data=payload, time_ns=10**18+len(history), disclaimer=b.NOTICE)
        history.append(event)
        prev = b.digest(b.canonical(event))

    for slot in b.SLOTS[:stages]:
        cfg = b.layout(False)[slot]
        n, count = cfg["n"], cfg["count"]
        blocks = n//cfg["block"]
        add("GATE", 0, dict(commit=digest("mock")[:40], review=digest("approval")))
        for i in range(count):
            add("OPEN", i, dict(attempt=1, checkpoint=b.ZERO))
            blank = dict(lower_vnd=0, upper_vnd=0, gap_vnd=0, winner="v0")
            metrics = dict(lower=dict.fromkeys(b.SCHEDULES, 0), upper=dict.fromkeys(b.PRICE, 0),
                           g0=0, g1=0, hit=False, gain=[0, 0], tighten=[0, 0],
                           prefix=blank, final=blank, relative=dict(prefix=None, final=None),
                           loss=[0, 0], edges=0, free_max=[0]*4, free_blocks=0, stopped=[],
                           slack={k:b.capacity(n) for k in b.SCHEDULES},
                           search_codes={k:[0, 0, 0, blocks] for k in b.SCHEDULES})
            tag = slot+"-"+str(i)
            add("DONE", i, dict(head=digest("mock-head"+tag), plan=digest("mock-plan"+tag),
                                metrics=metrics, steps=2*blocks+3, attempts=1, bytes=1000,
                                v0_temp_bytes=250, elapsed_s=4., last_build_s=1., check_s=1.,
                                v0_s=1., v0_build_s=.6, v0_check_s=.4, peak_mib=100., cpu_s=3.))
        add("VERIFY_OPEN", count, {})
        add("CHECKED", count, dict(primary=no_hits, timing=[
            dict(elapsed_s=5., recheck_s=1., replay_s=.5, peak_mib=101., cpu_s=.9)
            for _ in range(count)]))
        completed[slot] = count
    return dict(disclaimer=b.NOTICE, dry=False, ok=True, mode="CHECKED", failure=None, registration=pin,
                head=prev, events=len(history), history=history, stage=slot, completed=completed,
                primary=no_hits)


class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.read_pinned(b.DRY, b.DRY_SHA)
        cls.payload = json.loads(b.render().decode().split("const SCALE_DATA = ")[1].strip()[:-1])

    def test_rebuild_and_isolation(self):
        on_disk = b.OUTPUT.read_bytes().replace(b"\r\n", b"\n")
        actual = json.loads(on_disk.decode().split("const SCALE_DATA = ")[1].strip()[:-1])
        if actual["reviewed"] is None:
            self.assertEqual(b.render(), on_disk)
        else:
            # Full reviewed-source equality additionally requires --check --reviewed ... --digest ...
            self.assertEqual(dict(actual, reviewed=None), self.payload)
            self.assertIn(len(actual["reviewed"]["groups"]), (1, 2, 3))
        self.assertIsNone(self.payload["reviewed"])
        self.assertEqual(self.payload["notice"], b.NOTICE)
        self.assertEqual(self.payload["development"]["digest"], b.DRY_SHA)
        self.assertEqual(self.payload["units"]["bounds"], "VND")
        self.assertEqual(self.payload["units"]["disk"], "bytes")
        self.assertNotIn("machine", self.payload["development"])
        self.assertNotIn("registration", self.payload["development"])
        self.assertNotIn("time_ns", b.render().decode())
        self.assertNotIn("100k", b.render().decode())
        self.assertNotIn("10m", b.render().decode())
        with self.assertRaises(ValueError):
            b.read_pinned(b.DRY, "ab"*32)
        with self.assertRaises(ValueError):
            b.unique([("a", 1), ("a", 2)])

    def test_every_record(self):
        dev = self.payload["development"]
        self.assertEqual([(g["n"],g["block"]) for g in dev["groups"]],
                         [(1000,250), (20000,10000), (50000,10000)])
        known = [(4050,346), (12634,374), (2534,497), (5507,263), (980,280),
                 (8997,193), (29482,651), (2296,680), (30425,400)]
        pairs, violations, stops = [], [], []
        for i, group in enumerate(dev["groups"]):
            key = b.SLOTS[i]
            self.assertEqual([r["seed"] for r in group["rows"]], [17,42,59])
            for j, r in enumerate(group["rows"]):
                original = self.data["cases"][key][j]
                replay = self.data["rechecks"][key][j]
                m = original["metrics"]
                u, l = m["upper"], m["lower"]
                self.assertEqual(r["g0"], u["v0"]-l["v0"])
                self.assertEqual(r["g1"], u["nested"]-l["pooled"])
                self.assertTrue(r["hit"] and r["g0"] > 0 and l["pooled"] >= l["v0"])
                self.assertLessEqual(Fraction(r["g1"],r["g0"]), Fraction(4,5))
                self.assertAlmostEqual(sum(r["parts"]), original["elapsed_s"]+replay["recheck_s"])
                self.assertEqual(r["elapsed"], replay["elapsed_s"])
                self.assertEqual(r["peak"], max(original["peak_mib"],replay["peak_mib"]))
                self.assertEqual(r["bytes"]+r["temp"], original["bytes"]+original["v0_temp_bytes"])
                self.assertEqual(r["final"]["upper_vnd"], min(u["v0"],u["shared"]))
                self.assertEqual(r["prefix"]["upper_vnd"], min(u.values()))
                self.assertEqual(r["prefix"]["lower_vnd"], l["pooled"])
                self.assertEqual(r["loss"], [max(0,max(l.values())-min(u.values())),
                                              min(u["v0"],u["shared"])-l["pooled"]])
                pairs.append((r["g0"],r["g1"]))
                violations.append(r["free_blocks"])
                stops.extend(r["stopped"])
        self.assertEqual(pairs, known)
        self.assertEqual(violations, [2,0,1,1,0,0,4,1,1])
        self.assertEqual([s[2] for s in stops],[2]*7)

    def test_bad_units_labels_and_metrics(self):
        for path, value in (
            ("layout.100k.n",100000), ("layout.10m.n",10000000), ("layout.1m.block",1000),
            ("layout.1m.count",30), ("layout.1m.seconds",600000), ("primary.confirmed",True),
            ("cases.100k.0.metrics.g0",4.05), ("cases.1m.0.metrics.g1",263000),
            ("cases.10m.0.metrics.upper.nested",85523207000), ("cases.100k.0.metrics.hit",1),
            ("cases.100k.0.metrics.prefix.winner","free"), ("cases.100k.0.metrics.loss.0",0),
            ("cases.100k.0.metrics.final.upper_vnd",1697484), ("cases.100k.0.metrics.free_blocks",4),
            ("cases.1m.0.metrics.free_max.3",429.05), ("cases.100k.1.metrics.stopped.0.0",5),
            ("cases.100k.1.metrics.search_codes.v0.2",0), ("cases.100k.0.metrics.slack.v0.3",251),
            ("cases.100k.0.metrics.free_max.3",0), ("cases.100k.0.metrics.gain.1",0),
            ("cases.100k.0.metrics.tighten.0",0), ("cases.100k.0.metrics.edges",1),
            ("cases.1m.0.metrics.lower.free",True), ("cases.100k.0.bytes",2**24),
            ("cases.10m.0.peak_mib",1025), ("cases.100k.0.check_s",100),
            ("rechecks.1m.1.elapsed_s",9250), ("cases.100k.0.attempts",1),
            ("rechecks.1m.1.recheck_s",-1), ("dry",False), ("failure","interrupted")):
            with self.subTest(path=path):
                data = deepcopy(self.data)
                target = data
                keys = [int(s) if s.isdigit() else s for s in path.split(".")]
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                with self.assertRaises(ValueError):
                    b.development(data)

    def test_exact_tail(self):
        # Independent recurrence from P(X=0), without factorials beyond the first term.
        half = 1 << 61
        term = Fraction(comb(half,30), comb(2*half,30))
        tail = Fraction(1)
        for h in range(31):
            result = b.primary([dict(g0=100, hit=i<h) for i in range(30)], False)
            self.assertEqual(Fraction(int(result["numerator"]),int(result["denominator"])), tail)
            self.assertEqual(result["confirmed"], h >= 20)
            tail -= term
            term *= Fraction((half-h)*(30-h), (h+1)*(half-30+h+1))
        self.assertEqual(tail,0)
        with self.assertRaises(ValueError):
            b.primary([dict(g0=1,hit=True)]*29, False)

    def test_public_adapter_checked_only(self):
        for stages in [1,2,3]:
            source = mock_ledger(stages)
            projected = b.reviewed(source, b.digest(b.canonical(source)))
            self.assertEqual([len(g["rows"]) for g in projected["groups"]], [30,3,1][:stages])
            self.assertEqual(projected["primary"], dict(zero=30,hits=0,p_value=1.,confirmed=False))
            for k in ["seed", "time_ns", "history", "review", "commit"]:
                self.assertNotIn('"'+k+'":', b.canonical(projected).decode())
        for field,bad in [("dry",True),("mode","PAUSED"),("failure","over budget"),("stage","1m"),
                          ("events",0),("head","cd"*32),("history",[]),("completed",{})]:
            source = mock_ledger()
            source[field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                b.reviewed(source,"ab"*32)
        source = mock_ledger()
        source["history"][0]["time_ns"] += 1
        with self.assertRaisesRegex(ValueError, "event links"):
            b.reviewed(source,"ab"*32)
        source = mock_ledger()
        source["history"][2]["data"]["metrics"]["g0"] += 1
        with self.assertRaisesRegex(ValueError,"event links"):
            b.reviewed(source,"ab"*32)
        with self.assertRaises(ValueError):
            b.reviewed(self.data,b.DRY_SHA)
        with patch.object(b,"read_pinned",side_effect=[self.data, mock_ledger()]):
            bundle = b.render("in-memory fixture","ab"*32)
        self.assertIn(b'"zero":30', bundle)
        self.assertNotIn(b'"time_ns"', bundle)


if __name__ == "__main__":
    unittest.main()
