"""Adversarial checks for the published CSV and the two decision rules. No solver calls."""

import csv
from io import StringIO
import json
import unittest

from . import evidence as e


class Checks(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(e.read("plan"))

    def edits(self, index, policy, **changes):
        data = list(csv.DictReader(StringIO(e.read("rows").decode("utf-8"))))
        row = data[index * 4 + tuple(e.POLICIES).index(policy)]
        self.assertEqual((row["index"], row["policy"]), (str(index), policy))
        row.update(changes)
        stream = StringIO(newline="")
        out = csv.DictWriter(stream, fieldnames=e.FIELDS, lineterminator="\n")
        out.writeheader()
        out.writerows(data)
        return stream.getvalue().encode("utf-8")

    def test_sample(self):
        n = len(e.parse_rows(e.read("rows"), self.plan)["R30"])
        self.assertEqual(n, 1024)
        lines = e.read("rows").splitlines(keepends=True)
        for bad in (lines[:-1], lines+lines[-4:], [lines[0],lines[2],lines[1],*lines[3:]]):
            with self.assertRaises(ValueError):
                e.parse_rows(b"".join(bad), self.plan)

    def test_signed_effect_and_threshold(self):
        bad = self.edits(824, "R30", d_bad=-4)
        with self.assertRaisesRegex(ValueError, "hiệu bad"):
            e.parse_rows(bad, self.plan)
        bad = self.edits(21, "R30", delay=60)
        with self.assertRaisesRegex(ValueError, "nhận diện"):
            e.parse_rows(bad, self.plan)

    def test_fake_selection(self):
        # Alter only the label. Row totals still add up, but the same schedule
        # would now have two scores in the same shift.
        bad = self.edits(824, "R30", selected="reference")
        with self.assertRaisesRegex(ValueError, "lịch chốt"):
            e.parse_rows(bad, self.plan)

    def test_consistent_within_row_only(self):
        x = e.A[824]
        fields = {key:x[key]+1 for key in ("score", "d_score", "utility", "d_utility")}
        bad = self.edits(824, "R30", **fields)
        with self.assertRaisesRegex(ValueError, "lịch chốt"):
            e.parse_rows(bad, self.plan)

    def test_cohort(self):
        bad = self.edits(528, "R60", cohort=72)
        with self.assertRaisesRegex(ValueError, "cohort"):
            e.parse_rows(bad, self.plan)

    def test_harm_counterexample(self):
        a, b = e.A[824], e.A[21]
        self.assertEqual((a["d_bad"], b["d_bad"]), (4, 4))
        self.assertEqual((a["d_utility"],b["d_utility"]), (46153, -14377))
        self.assertEqual((e.MATRIX[1,1],e.MATRIX[-1,1]), (54,101))
        self.assertEqual(e.EXAMPLE[0][-2], 0)
        self.assertEqual(e.EXAMPLE[1][-2], 1)

    def test_gate_boundaries(self):
        # Constant artificial differences exercise the signed boundary only.
        # No seeds or selections are used for this arithmetic test.
        for x,y,yes in ((1,0,True),(0,0,False),(1,1,False),(-1,0,False)):
            sample = {"R30":[dict(d_utility=x,d_bad=y)] * e.N}
            s = dict(e.GATE, lower_utility=float(x), upper_bad=float(y),
                     utility_ok=x>0, bad_ok=y<=0, promising=yes,
                     degenerate_utility=True, degenerate_bad=True)
            e.gate(sample,s)
            with self.assertRaisesRegex(ValueError, "đồng thời"):
                e.gate(sample,dict(s,promising=not yes))


if __name__ == "__main__":
    print(e.NOTICE)
    unittest.main()
