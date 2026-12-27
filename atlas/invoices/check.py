"""Executable oracle and regression checks for the invoice pilot."""
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as s


def brute(data, budget):
    """Directly evaluate all choices, including skipping a supplier."""
    opts = [[None] + [x for x in data if x.seller == i and x.units <= 10]
            for i in range(12)]
    best = [None, None]
    for possible in product(*opts):
        plan = [x for x in possible if x]
        total = sum(x.units for x in plan)
        if total > budget:
            continue
        if any(sum(x.units for x in plan if x.buyer == j) > 10 for j in range(4)):
            continue
        raw = sum(x.spread * x.days * x.units - x.fixed for x in plan)
        low = min(sum((x.spread * x.days - (90 if x.buyer == j else 0)) * x.units
                      - x.fixed for x in plan) for j in range(4))
        for k, score in enumerate([raw, low]):
            key = (-score, -raw, total, tuple(x.code for x in plan))
            if best[k] is None or key < best[k]:
                best[k] = key
    return [x[-1] for x in best]


class InvoiceTests(unittest.TestCase):
    def oracle(self, data, limit):
        got = s.optimize(data, limit)
        self.assertEqual([got["nominal"], got["robust"]], brute(data, limit))

    def test_oracle_small(self):
        for seed in range(18):
            data = tuple(replace(x, units=11) if x.seller % 3 == 2 else x
                         for x in s.generate(seed))
            self.oracle(data, (8, 16, 24)[seed % 3])

    def test_oracle_full(self):
        self.oracle(s.generate(74123), 24)

    def test_no_capital(self):
        self.assertEqual(set(s.optimize(s.generate(1), 0).values()), {()})

    def test_loss_and_ties(self):
        data = tuple(replace(x, units=5, spread=2, days=60, fixed=20) for x in s.generate(1))
        self.assertEqual(s.optimize(data, 10)["nominal"], (0, 2))
        self.assertEqual(s.optimize(data, 10)["robust"], (0, 6))
        self.assertEqual(s.greedy(data, 10), (0, 2))
        self.assertEqual(set(s.optimize(tuple(replace(x, fixed=620) for x in data),
                                        32).values()), {()})

    def test_duplicate_seller(self):
        with self.assertRaises(ValueError):
            s.ledger(s.generate(74152), (0, 1), 32)

    def test_invalid_invoice_id(self):
        data = s.generate(74123)
        for i in (-1, -24, 24, True, False, 1.0, "1", None):
            with self.subTest(code=i), self.assertRaisesRegex(ValueError, "Invalid invoice ID"):
                s.ledger(data, (i,), 24)
        self.assertEqual(s.ledger(data, (0, 23), 24)[0], data[0].value + data[23].value)

    def test_excess(self):
        with self.assertRaises(ValueError):
            s.ledger(s.generate(74152), (0,), 1)
        with self.assertRaises(ValueError):
            s.ledger(tuple(replace(x, units=6) for x in s.generate(1)), (0, 2), 32)

    def test_entire_log(self):
        csv = Path(__file__).with_name("outputs.csv")
        records = list(s.rows())
        self.assertEqual(s.table(records), csv.read_bytes().replace(b"\r\n", b"\n"))
        self.assertEqual(len(records), 64 * 3 * 3)
        for row in records:
            data = s.generate(row["seed"])
            plan = [data[int(i)] for i in row["ids"].split()]
            self.assertEqual(row["sellers"], len({i.seller for i in plan}))
            for n, days, col in ((1, 10, "late10"), (1, 30, "late30"),
                                 (2, 30, "two30"), (1, 60, "late60")):
                val = min(sum(x.units * (x.spread * x.days - 3 * days * int(x.buyer in bad))
                              - x.fixed for x in plan) for bad in combinations(range(4), n))
                self.assertEqual(val, row[col])
        for g, n, r in zip(records[::3], records[1::3], records[2::3]):
            self.assertGreaterEqual(r["late30"], max(n["late30"], g["late30"]))
            self.assertGreaterEqual(n["nominal"], max(r["nominal"], g["nominal"]))


if __name__ == "__main__":
    unittest.main()
