"""Fast checks, no additional optimization runs."""
from copy import deepcopy
import math
import unittest

from quality.stream_scale_review import records
from . import DEV, KEYS, allowed
from .check import locked
from .compare import diff, journals
from .observe import compare, local


class Equivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins, cls.lines = locked()

    def test_only_public_cases(self):
        self.assertEqual((len(KEYS), len(self.lines)), (15, 9))
        self.assertEqual(sum(len(blocks) for blocks, _, _ in self.pins.values()), 78)
        for key in [(17., 20000, 10000), (17, 20000, 1000), (17, 100001, 10000)]:
            with self.assertRaises(ValueError):
                allowed(key)

    def test_two_local_rebuilds(self):
        key = KEYS[-1]
        compare(self.pins[key][0][0], local(key, 0))

    def test_fingerprint_alone_not_explained(self):
        pin = self.pins[DEV[0]][0][0]
        for k in ("metadata", "cash", "low", "high", "fingerprint"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                compare(pin, dict(pin, **{k: "0"*64}))
        for k in ("id", "day", "product", "channel", "eligible", "consent", "spend", "cost"):
            bad = deepcopy(pin)
            bad["fingerprint"] = "0"*64
            bad["arrays"][k] = "1"*64
            with self.subTest(k=k), self.assertRaises(ValueError):
                compare(pin, bad)

    def test_probability_grid(self):
        pin = self.pins[DEV[0]][0][0]
        other = deepcopy(pin)
        other["fingerprint"] = "0"*64
        other["arrays"]["risk"] = "1"*64
        other["grids"]["risk"][1] = "0"*64
        self.assertEqual(compare(pin, other), ["risk"])
        other["grids"]["risk"] = ["0"*64]*4
        with self.assertRaises(ValueError):
            compare(pin, other)

    def test_explicit_float_leaves_only(self):
        u = math.nextafter(1., 2.)
        for name, a, b, error in [
                ("first[1].columns[4][1]", 1., u, False),
                ("second[0].old_terms_k", 1., u, False),
                ("final.v0_float_k.objective", 1., 1. + 9*math.ulp(1.), True),
                ("final.v0_float_k.bound", 1., u, False),
                ("first[2].raw[3]", 1., u, True),  # changes outward integer price
                ("first[2].raw[4]", 1., u, True),
                ("other", 1., u, True),
                ("x", 1, True, True), ("x", 1., 1, True), ("x", 1, 2, True),
                ("x", [], [0], True), ("x", {}, {"k": 1}, True)]:
            with self.subTest(name=name):
                changes, errors = [], []
                diff(a, b, name, changes, errors)
                self.assertEqual(bool(errors), error)
                if not error:
                    self.assertEqual(changes[0]["ulp"], 1)
        with self.assertRaises(ValueError):
            diff(1., math.inf, "final.v0_float_k.bound", [], [])

    def test_each_changed_consequence_rejected(self):
        key = DEV[0]
        original, _ = records.archived(key)
        fingerprints = [dict(saved=b["fingerprint"], live=b["fingerprint"]) for b in self.pins[key][0]]
        for path in [(0, "threads"), (1, "picks", 0), (1, "columns", 0, 0, 0),
                     (3, 0, "prices", "shared", 0), (3, 1, "targets", "free", 3),
                     (4, "picks", "pooled", 0), (4, "picks", "free", 0),
                     (4, "terms", "nested"), (4, "total_ticks", "v0"),
                     (4, "schedules", "free", "ticks"), (-1, "bounds", "v0"),
                     (-1, "prefix", "upper_vnd"), (-1, "final", "gap_vnd")]:
            with self.subTest(path=path):
                updated = deepcopy(original)
                cell = updated
                for k in path[:-1]:
                    cell = cell[k]
                cell[path[-1]] += 1
                errors = []
                journals(original, updated, fingerprints, [], errors)
                self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
