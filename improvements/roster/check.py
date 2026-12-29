"""Run via python -m unittest improvements.roster.check from the repository root."""

import csv
import json
import unittest
from copy import deepcopy
from random import Random

from pilots.shifts.events import simulate
from studies.queueing.policy import Task

from improvements.roster import policy
from improvements.roster import repair
from improvements.roster.__main__ import HERE, digest, lock
from improvements.roster.audit import check, replay
from improvements.roster.day import inspect
from improvements.roster.engine import run
from improvements.roster.experiment import (
    CONTROLS, DEVELOP, HOLDOUT, SCENES, delayed, evaluate, stream,
)
from improvements.roster.summary import summarize
from improvements.roster.sensitivity import analyze


def case_rows(data, hidden):
    return [(j["release"], j["due"], j["skill"], j["minutes"], hidden[j["id"]])
            for j in data["jobs"]]


class TestPolicy(unittest.TestCase):
    def test_review_uses_strictly_closed_bins(self):
        self.assertEqual(policy.transfer((23,), None), 0)
        self.assertEqual(policy.transfer((23, 0, 20), 0), 24)
        self.assertEqual(policy.transfer((23, 100, 19), 0), 0)
        self.assertEqual(policy.transfer((22, 100, 20), 0), 0)
        for bad in ((23, 100), (-1,), (800,), (True,), (12.1,)):
            with self.assertRaises(ValueError):
                policy.transfer(bad, None)
        with self.assertRaises(ValueError):
            policy.transfer((23, 0, 20), 4)

    def test_rank_at_deadline_and_expiry(self):
        q = Task(0, 10, 0, 30, 110, 0, 0)
        self.assertEqual(policy.proposed(q, 80), (90, 0))
        self.assertEqual(policy.proposed(q, 81), (588, 0))
        callback = q._replace(attempt=1, waited=55)
        self.assertEqual(policy.proposed(callback, 80), (-60, 0))
        close = q._replace(due=600, ready=500)
        self.assertEqual(policy.proposed(close, 550), (200, 100))
        self.assertLess(policy.proposed(close._replace(minutes=20), 550),
                        policy.proposed(close, 550))

    def test_invisible_future_and_hidden_returns(self):
        seed = 4301
        a, flags, _ = stream(seed, "shift", False)
        b, flags2, _ = stream(seed, "reversal", False)
        self.assertEqual(flags, flags2)
        cut = Random(f"RDL40-{seed}").choice((30, 60, 90, 120))
        logs = [evaluate("proposed", x, flags)[0] for x in (a, b)]
        for k, keep in (("actions", lambda x: x[0] < cut),
                        ("reviews", lambda x: x["at"] <= cut)):
            left, right = [[row for row in d[k] if keep(row)] for d in logs]
            self.assertEqual(left, right)
        zero, full = ([bit] * 750 for bit in (False, True))
        no, yes = (evaluate("proposed", a, f)[0] for f in (zero, full))
        first_reveal = min(t + a["jobs"][i]["minutes"] for t, _, i in no["actions"])
        self.assertEqual([r for r in no["actions"] if r[0] < first_reveal+12],
                         [r for r in yes["actions"] if r[0] < first_reveal+12])
        self.assertEqual(no["reviews"], yes["reviews"])

    def test_synthetic_stress_is_paired(self):
        for scenario in SCENES:
            a, flags, u = stream(4302, scenario, False)
            b, more, v = stream(4302, scenario, True)
            self.assertEqual(a, b)
            self.assertTrue(all(not x or y for x, y in zip(flags, more, strict=True)))
            self.assertGreater(sum(more), sum(flags))
            self.assertNotEqual(u, v)


class TestReplay(unittest.TestCase):
    def test_day_discloses_both_directions_of_service_loss(self):
        record = inspect(4302, "reversal")
        by_id = {row["job"]["id"]: row for row in record["changed_sla"]}
        self.assertEqual(sum(r["change"] == "gain" for r in by_id.values()), 13)
        self.assertEqual(sum(r["change"] == "loss" for r in by_id.values()), 11)
        self.assertEqual(by_id[23]["visits"]["proposed"][0]["end"], 600)
        self.assertEqual(by_id[23]["visits"]["guard110"], [])
        self.assertEqual(by_id[196]["visits"]["guard110"][0]["end"], 591)
        self.assertEqual(by_id[196]["visits"]["proposed"], [])

    def test_match_pilot_for_same_edf_policy(self):
        for scene in SCENES:
            for seed in (4301, 4302):
                data, flags, _ = stream(seed, scene, False)
                old = simulate(data, flags.__getitem__, "delayed")
                own = run(data, flags.__getitem__, delayed, policy.edf)
                self.assertEqual(old, own)
                check(data, flags, "delayed", *own)

    def test_independent_replay_and_perturbations(self):
        data, flags, _ = stream(4302, "reversal", False)
        log, metrics = evaluate("proposed", data, flags)
        check(data, flags, "proposed", log, metrics)
        rows = case_rows(data, flags)
        bad = deepcopy(log)
        bad["actions"].pop(0)
        with self.assertRaisesRegex(ValueError, "Dispatch"):
            replay(rows, bad)
        bad = deepcopy(log)
        bad["reviews"][1]["moved"] = 0
        with self.assertRaisesRegex(ValueError, "review"):
            replay(rows, bad)
        with self.assertRaises(AssertionError):
            check(data, flags, "proposed", log, {**metrics, "score": metrics["score"] + .01})
        with self.assertRaisesRegex(ValueError, "transfer"):
            run(data, flags.__getitem__, lambda counts, first: 16, policy.edf)
        data["jobs"][0]["minutes"] = 0
        with self.assertRaisesRegex(ValueError, "canonical"):
            evaluate("proposed", data, flags)


class TestEvidence(unittest.TestCase):
    def test_frozen_sources_and_disjoint_seeds(self):
        self.assertEqual(lock(), json.loads((HERE / "lock.json").read_text(encoding="utf8")))
        self.assertTrue(set(HOLDOUT).isdisjoint(DEVELOP))

    def test_recompute_every_paired_summary(self):
        for phase, seeds in (("development", DEVELOP), ("confirmation", HOLDOUT),
                             ("stress", HOLDOUT[:20])):
            path = HERE / (phase + ".csv")
            with path.open(encoding="utf8", newline="") as f:
                rows = [{k: (v if k in ("method", "scenario", "input_hash", "log_hash", "notice")
                             else json.loads(v)) for k, v in row.items()} for row in csv.DictReader(f)]
            for row in rows:
                self.assertEqual(row["on_time"] + row["late"] + row["backlog"], 750)
                fees = 240 * (row["method"] != "baseline")
                expenses = fees + 50 * row["moved_60"] + 30 * row["moved_120"]
                expenses += 25 * row["backlog"] + 50 * row["tail"]
                expenses += row["repeat_min"] + 50 * row["repeat_pending"]
                self.assertEqual(row["score"], (100 * row["on_time"] - expenses)/100)
                self.assertTrue(0 <= row["long_ok"] <= row["long"] <= 750)
            report = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
            self.assertEqual(report.pop("csv_sha256_lf"), digest(path.read_bytes()))
            self.assertEqual(report.pop("lock_sha256_lf"), digest((HERE/"lock.json").read_bytes()))
            self.assertEqual(report, summarize(rows, phase, seeds))
            if phase == "confirmation":
                self.assertEqual({r["method"] for r in rows}, {*CONTROLS, "proposed"})
            with self.assertRaises(ValueError):
                summarize(rows[:-1], phase, seeds)

    def test_followup_sources_and_recomputed_effects(self):
        self.assertEqual(repair.manifest(), json.loads((HERE/"repair_lock.json").read_text(
            encoding="utf8")))
        self.assertTrue(set(repair.FRESH).isdisjoint(set(DEVELOP) | set(HOLDOUT)))
        for phase, seeds in (("development", DEVELOP), ("confirmation", repair.FRESH)):
            path = HERE / ("repair_" + phase + ".csv")
            with path.open(encoding="utf8", newline="") as f:
                rows = [{k: (v if k in ("method", "scenario", "input_hash", "log_hash", "notice")
                             else json.loads(v)) for k, v in row.items()} for row in csv.DictReader(f)]
            for r in rows:
                self.assertEqual(r["unreleased"] + r["too_long"] + r["room"], r["repeat_pending"])
            report = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
            self.assertEqual(report.pop("csv_sha256_lf"), digest(path.read_bytes()))
            self.assertEqual(report.pop("lock_sha256_lf"), digest((HERE/"repair_lock.json").read_bytes()))
            self.assertEqual(report, repair.summarize(rows, seeds))
            if phase == "development":
                with (HERE/"development.csv").open(encoding="utf8", newline="") as f:
                    logs = {(int(r["seed"]), r["scenario"], r["method"]): r["log_hash"]
                            for r in csv.DictReader(f)}
                for r in rows:
                    if r["method"] not in repair.TRIAL:
                        self.assertEqual(logs[r["seed"], r["scenario"], r["method"]], r["log_hash"])

    def test_repair_must_be_real_and_expiring(self):
        task = Task(12, 500, 1, 15, 522, 1, 1)
        for t in (582, 583, 584, 585):
            actual = repair.revised(task, t, 120)
            score, tie = policy.proposed(task, t)
            self.assertEqual(actual, (score - 480 * (t >= 583), tie))
            new = task._replace(attempt=0)
            self.assertEqual(repair.revised(new, t, 120), policy.proposed(new, t))
        data, flags, _ = stream(4302, "reversal", False)
        ref, _ = evaluate("proposed", data, flags)
        bad = deepcopy(ref)
        bad["actions"][0][2] += 1
        with self.assertRaisesRegex(ValueError, "divergence"):
            repair.inspect_change(data["jobs"], ref, bad)
        self.assertEqual(len(list(repair.trial_day(4302, "reversal"))), 6)

    def test_repeat_price_frontiers_are_separate(self):
        result = analyze()
        x, y = result["original"], result["follow_up"]
        self.assertEqual([r["method"] for r in x], ["proposed", "guard110", "guard115", "reference"])
        self.assertEqual([r["method"] for r in y], ["proposed", "repair120", "repair240"])
        self.assertAlmostEqual(x[0]["end"], 5.95547008547)
        self.assertAlmostEqual(y[0]["end"], .7040860215)
        self.assertAlmostEqual(y[1]["end"], .7836)


if __name__ == "__main__":
    unittest.main()
