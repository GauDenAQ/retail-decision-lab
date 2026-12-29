"""Kiểm tra độc lập bằng duyệt mọi thứ tự và nhiễu trên các bài nhỏ."""

from copy import deepcopy
import csv
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path
import shutil
import tempfile
import unittest

from quality.appointment_cost import ORDER
from research.shift_assignment.market import golden
from research.shift_assignment.plan import Board

from . import arrival_grade, arrival_trial, arrivals, grade, idle, latency, policy, trial
from quality.shift_review.ledger import Shift


def fixture(minutes, due, prior, active=False):
    jobs = [dict(id=i, minutes=m, due=d, value=1000 + i * 70, skill=0, region=0,
                 switch=0, previous=None)
            for i, (m, d) in enumerate(zip(minutes, due, strict=True))]
    return dict(cut=15 if active else 0, horizon=200, extra=0, absent=[], jobs=jobs,
                prior=[prior], locked=[[0, 0, 0, None]] if active else [], change_fee=0,
                queue_fee=0, late_pct=40, staff=[dict(region=0, skills=[0])])


def observed(p, row, opening, start, noise):
    """Sổ nhỏ không dùng Board, hàm dự báo hoặc quy hoạch động."""
    times = {}
    total = 0
    for i in row:
        end = start + p["jobs"][i]["minutes"] + noise[i]
        if end > p["horizon"]:
            raise AssertionError("Bài duyệt phải đủ chỗ cho mọi đường thời lượng")
        due = p["jobs"][i]["due"]
        on_time = end <= due
        late = i in opening and start > opening[i] + 30
        early = i in opening and start < opening[i] - 30
        total -= (not on_time) * (p["jobs"][i]["value"] * 40 // 100) + 14_000 * late
        times[i] = (start, on_time, late, early)
        start = end
    return times, total


def valid_modes(old, new, opening):
    modes = set(policy.VARIANTS)
    for i, (s, ontime, late, early) in old.items():
        t, good, after, before = new[i]
        if ontime and not good or after and not late:
            return {"free"}
        if abs(t - s) > 60:
            modes.discard("bounded")
        if i not in opening:
            if t > s:
                modes -= {"window", "aligned", "bounded"}
            continue
        a = opening[i]
        if t > max(a + 30, s) or t < min(a - 30, s):
            modes.discard("window")
        if abs(t - a) > abs(s - a) or before and not early:
            modes -= {"aligned", "bounded"}
    return modes


def paths(p, row):
    starts = [(0, 1)]
    if p["locked"]:
        m = p["jobs"][0]["minutes"]
        starts = [(m + x, w) for x, w in ((-5, 1), (0, 3), (5, 1)) if m + x > 15]
    denom = sum(w for _, w in starts)
    for start, w in starts:
        for offsets in product((-5, 0, 5), repeat=len(row)):
            # Trộn I và C theo tỷ lệ 1:1. C chỉ có xác suất ở các đường cùng nhiễu.
            mass = Fraction(3 ** offsets.count(0), 5 ** len(row))
            if len(set(offsets)) == 1:
                mass += Fraction(3 if offsets[0] == 0 else 1, 5)
            yield start, dict(zip(row, offsets)), mass * Fraction(w, 2 * denom)


def exhaustive(p, row):
    opening, time = {}, 0
    for i in p["prior"][0]:
        opening[i] = time
        time += p["jobs"][i]["minutes"]
    best = {}
    scenarios = list(paths(p, row))
    for alt in permutations(row):
        total = Fraction()
        allowed = set(policy.VARIANTS)
        for start, noise, weight in scenarios:
            base, _ = observed(p, row, opening, start, noise)
            new, value = observed(p, alt, opening, start, noise)
            total += weight * value
            allowed &= valid_modes(base, new, opening)
        key = (total, -sum(abs(row.index(i) - j) for j, i in enumerate(alt)), alt)
        for mode in allowed:
            if mode not in best or key > best[mode]:
                best[mode] = key
    return {key: [list(v[2])] for key, v in best.items()}


class ServiceTests(unittest.TestCase):
    def test_every_order_and_duration(self):
        for p, row in (
            (fixture([20, 30, 15, 20], [45, 95, 90, 85], [0, 1, 2]), [3, 2, 1, 0]),
            (fixture([20, 15, 30, 25], [50, 70, 75, 95], [0, 1, 2, 3], True), [3, 2, 1]),
            (fixture([15, 20, 25, 20], [90, 90, 90, 90], [0, 1, 2, 3]), [3, 1, 2, 0]),
            (fixture([40, 20, 25, 30], [200] * 4, [0, 1, 2, 3]), [2, 3, 1, 0]),
        ):
            with self.subTest(row=row):
                options = {k: [row] for k in ORDER}
                self.assertEqual(policy.comparison(p, options)[1], exhaustive(p, row))

    def test_strict_deadline_and_delay(self):
        p = fixture([30, 15], [30, 45], [0, 1])
        ledger, _ = observed(p, [0, 1], {0: 0, 1: 0}, 0, {0: 0, 1: 0})
        self.assertEqual(ledger[1], (30, True, False, False))
        ledger, _ = observed(p, [0, 1], {0: 0, 1: 0}, 0, {0: 5, 1: 0})
        self.assertEqual(ledger[1], (35, False, True, False))

    def test_prefix_spill_and_frozen(self):
        p, _ = golden("spill")
        b = Board(p)
        self.assertEqual(policy._prefix_size(b, 0, [0, 1]), 1)
        self.assertEqual(policy.decide(p, {k: [[0, 1]] for k in ORDER}), [[0, 1]])
        p, _ = golden("locked")
        opts = {k: [[], [1]] for k in ORDER}
        self.assertEqual(policy.decide(p, opts), [[], [1]])

    def test_only_observed_and_feasible(self):
        p, _ = golden("deadline")
        opts = {k: [[0, 1]] for k in ORDER}
        snapshot = deepcopy([p, opts])
        policy.decide(p, opts)
        self.assertEqual([p, opts], snapshot)
        for field in ("seed", "durations", "scene", "score"):
            with self.assertRaises(ValueError):
                policy.decide({**p, field: 1}, opts)
        with self.assertRaises(ValueError):
            policy.decide(p, dict(opts, candidate=[[1, 1]]))

    def test_seal_and_tamper(self):
        records = trial.opened(trial.PACK)
        self.assertEqual(len(records), 704)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            for name in ("seal.json", "registration.json"):
                shutil.copy(trial.PACK / name, out)
            (out / trial.ARCHIVE).write_bytes(trial.gzip.compress(b"{}\n"))
            with self.assertRaisesRegex(ValueError, "Lịch khác dấu chốt"):
                trial.opened(out)

    def test_protect_suffix_if_an_earlier_clock_can_make_things_worse(self):
        p = fixture([50, 25], [200, 200], [])
        engine = idle.Line(Board(p), 0, [(0,), (0,)], {})
        # Ở phút 160 bỏ việc 50 phút nên kịp việc 25 phút. Ở 140 thì ngược lại.
        self.assertFalse(engine.preserves({(160, 140)}, [0, 1]))
        self.assertTrue(engine.preserves({(160, 140)}, [1]))

    def test_every_arrival_and_duration_on_short_queue(self):
        p = fixture([60, 25, 15], [120, 170, 190], [0, 1])
        anchor = [[1, 0, 2]]
        revised = idle.decide(p, anchor, radius=15)
        self.assertEqual(revised, [[2, 1, 0]])
        book = Shift(p)
        for a, b in product(range(-15, 16, 5), repeat=2):
            for noise in product((-5, 0, 5), repeat=3):
                times = [q["minutes"] + x for q, x in zip(p["jobs"], noise)]
                old = arrivals.settle(book, anchor, times, (a, b, 0))
                new = arrivals.settle(book, revised, times, (a, b, 0))
                arrival_grade.outcomes(old, new, "mixed", "robust")

    def test_published_rows_and_representative_replay(self):
        summary = trial.read(trial.PACK / "summary.json")
        with (trial.PACK / "aligned.csv").open(encoding="utf8", newline="") as stream:
            records = list(csv.DictReader(stream))
        self.assertEqual([int(r["seed"]) for r in records], [s for _, _, s in trial.cases()])
        for group, _, _, n in trial.GROUPS:
            selected = [r for r in records if r["group"] == group]
            self.assertEqual(len(selected), n)
            rows = [{k: int(v) for k, v in r.items() if k not in ("group", "R30_source")}
                    for r in selected]
            target = summary["groups"][group]
            self.assertEqual(grade._summarize(rows), target["methods"]["aligned"])
            self.assertEqual(sum(r["bad_R30"] for r in rows), target["bad_R30"])
            self.assertEqual(sum(r["booked"] for r in rows), target["booked"])
        gain = summary["groups"]["main"]["methods"]["aligned"]["net"]["mean"]
        self.assertEqual(latency.analyze((trial.PACK / "latency.csv").read_text(), gain),
                         trial.read(trial.PACK / "latency.json"))
        frozen = trial.opened(trial.PACK)
        for index in (0, 64, 576):
            live = list(grade.case(frozen[index], replay=True))
            row = next(values for scene, name, values, _ in live
                       if name == "aligned" and scene == frozen[index]["group"])
            self.assertEqual(row["net_delta"], int(records[index]["net_delta"]))

    def test_arrival_holdout_rows_and_replay(self):
        frozen = arrival_trial.opened(arrival_trial.PACK)
        with (arrival_trial.PACK / "idle.csv").open(encoding="utf8", newline="") as stream:
            rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(stream)]
        self.assertEqual([v["seed"] for v in rows], list(arrival_trial.SEEDS))
        doc = trial.read(arrival_trial.PACK / "summary.json")
        exact = doc["groups"]["exact"]
        primary = exact["methods"]["idle"]
        self.assertEqual(sum(r["booked"] for r in rows), exact["booked"])
        for field in ("wait_longer", "wait_shorter", "lost", "added", "new_bad", "rescued",
                      "cancel_delta"):
            self.assertEqual(sum(r[field] for r in rows), primary[field])
        for field in ("net", "score", "bad"):
            self.assertEqual(grade.distribution([r[field + "_delta"] for r in rows]), primary[field])
        for index in (0, len(rows) - 1):
            examples = list(arrival_grade.case(frozen[index], replay=True))
            live = next(values for scene, name, values, _ in examples
                        if name == "idle" and scene == "exact")
            for field, value in rows[index].items():
                if field != "seed":
                    self.assertEqual(live[field], value)


if __name__ == "__main__":
    unittest.main()
