"""Regression and non-anticipation checks for the post-hoc P07 replay."""

import csv
from itertools import product
import unittest

from quality.shift_review.ledger import Shift
from research.shift_assignment.market import golden, prepare
from research.shift_assignment.plan import Board

from . import arrival_grade, arrival_trial, arrivals, causal, causal_grade, trial
from .checks import fixture


class ObservationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = {r["seed"]: r for r in arrival_trial.opened(arrival_trial.PACK)}

    def test_two_indistinguishable_histories_are_identical_until_arrival(self):
        seed = 71844726
        record = self.records[seed]
        p, times = prepare(seed, "absence", "small")
        book, route = Shift(p), record["variants"]["robust"]
        original = next(x for label, x, _ in arrival_grade.scenarios(seed, len(times))
                        if label == "mixed")
        self.assertEqual((book.original[64][1], original[64]), (330, 0))
        traces = []
        old = []
        for lead in (0, 15, 5):
            leads = tuple(lead if i == 64 else x for i, x in enumerate(original))
            result = arrivals.settle(book, route, times, leads)
            old.append(next(x["start"] for x in result["items"] if x["id"] == 81))
            _, log = causal.settle(book, route, times, leads)
            traces.append(log)
        self.assertEqual(old[:2], [305, None])  # Demonstrate the frozen defect.
        self.assertEqual([x for x in traces[0] if x[0] < 315],
                         [x for x in traces[1] if x[0] < 315])
        self.assertEqual([x for x in traces[0] if x[0] < 325],
                         [x for x in traces[2] if x[0] < 325])
        self.assertIn((325, 9, 64, "not_seen"), traces[0])
        self.assertIn((325, 9, 81, "start"), traces[0])
        self.assertIn((315, 9, 64, "start"), traces[1])
        self.assertIn((325, 9, 64, "start"), traces[2])

    def test_last_feasible_minute_does_not_depend_on_future_duration(self):
        p, _ = golden("spill")
        p["prior"] = [[]]
        book = Shift(p)
        traces = {}
        for first, second in product((20, 30), (25, 35)):
            _, trace = causal.settle(book, [[0, 1]], (first, second), (0, 0))
            traces[first, second] = trace
        # At minute 30 a 25-minute realisation would fit, but the 35-minute bound
        # does not. No service may depend on observing which draw was made.
        self.assertEqual(traces[30, 25], traces[30, 35])
        self.assertIn((30, 0, 1, "no_slot"), traces[30, 25])
        self.assertIn((20, 0, 1, "start"), traces[20, 35])
        self.assertEqual([x for x in traces[30, 25] if x[0] < 20],
                         [x for x in traces[20, 25] if x[0] < 20])

    def test_active_service_does_not_announce_finish_at_cut(self):
        p = fixture([20, 15], [130, 140], [0, 1], active=True)
        book = Shift(p)
        a, b = [causal.settle(book, [[1]], (length, 15), (0, 0))[1] for length in (20, 25)]
        self.assertEqual([x for x in a if x[0] < 20], [x for x in b if x[0] < 20])
        self.assertIn((20, 0, 1, "start"), a)
        self.assertIn((25, 0, 1, "start"), b)
        with self.assertRaises(ValueError):
            causal.settle(book, [[1]], (15, 15), (0, 0))

    def test_paired_clock_after_skipping(self):
        p, _ = golden("spill")
        b = Board(p)
        line = causal.Line(b, 0, [(5, 15, 25, 35), (30, 35)], {})
        self.assertEqual(line.end(0, 0, 5, 35), 25)
        self.assertEqual(line.end(27, 0, 5, 35), 27)
        self.assertEqual(line.end(0, 0, 5, 25), 55)
        self.assertEqual(line.end(0, 1, 0, 30), 0)

    def test_short_queue_exhaustive(self):
        p = fixture([60, 25, 15], [120, 170, 190], [0, 1])
        routes = [[1, 0, 2]]
        new = causal.decide(p, routes)
        self.assertEqual(new, [[2, 1, 0]])
        board, book = Board(p), Shift(p)
        for a, b in product(range(-15, 16, 5), repeat=2):
            for noise in product((-5, 0, 5), repeat=3):
                d = [j["minutes"] + dx for j, dx in zip(p["jobs"], noise, strict=True)]
                old, _ = causal_grade.checked(board, book, routes, d, (a, b, 0), 15)
                after, _ = causal_grade.checked(board, book, new, d, (a, b, 0), 15)
                arrival_grade.outcomes(old, after, "mixed", "robust")

    def test_outside_domain_is_rejected(self):
        p, d = golden("spill")
        for radius, leads in ((0, (5, 0)), (15, (1, 0)), (15, (-20, 0)), (10, (0, 0))):
            with self.assertRaises(ValueError):
                causal.settle(Shift(p), [[0, 1]], d, leads, radius)

    def test_corrected_rows_and_known_limit(self):
        with (causal_grade.PACK/"decisions.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 256*5*5)
        self.assertEqual(len({(r["seed"], r["scenario"], r["method"]) for r in rows}), len(rows))
        self.assertEqual({int(r["seed"]) for r in rows if int(r["revised"])}, {71844951})
        known = trial.read(arrival_trial.PACK/"summary.json")["groups"]["exact"]
        groups = trial.read(causal_grade.PACK/"summary.json")["groups"]
        for method, data in known["methods"].items():
            for k in ("net", "new_bad", "raw_down", "lost", "added", "wait_longer"):
                self.assertEqual(data[k], groups["known"]["methods"][method][k])
        for scene in groups:
            part = groups[scene]
            for m in ("idle", "robust", "aligned", "by_arrival", "causal"):
                group = [r for r in rows if r["scenario"] == scene and r["method"] == m]
                self.assertEqual([int(r["seed"]) for r in group], list(arrival_trial.SEEDS))
                for k in ("new_bad", "raw_down", "wait_longer", "lost", "changed"):
                    self.assertEqual(sum(int(r[k]) for r in group), part["methods"][m][k])
        for seed in (71844726, 71844951):
            self.assertEqual(len(list(causal_grade.case(self.records[seed]))), 25)


if __name__ == "__main__":
    unittest.main()
