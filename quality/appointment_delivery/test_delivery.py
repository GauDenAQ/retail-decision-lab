"""Standard-library tests. Only the six text files are copied into fresh temporary folders."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .check import REPORT, check, lf, sha
from .paired import FIELDS, T, limit, read_rows, student_cdf


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.trial = self.root / "trial"
        self.trial.mkdir()
        (self.root / "incident").mkdir()
        for relative in ("trial/plan.json", "trial/manifest.json", "trial/independent.json",
                         "trial/observations.csv", "trial/summary.json", "incident/PLAN.json"):
            (self.root / relative).write_bytes(lf(REPORT / relative))
        self.rows = self.trial / "observations.csv"
        self.archive = self.trial / "manifest.json"
        self.summary = self.trial / "summary.json"
        self.report = self.trial / "independent.json"

    @staticmethod
    def read(path):
        return json.loads(path.read_bytes())

    @staticmethod
    def save(path, data):
        path.write_bytes((json.dumps(data, ensure_ascii=False) + "\n").encode())

    def alter_row(self, line, **changes):
        rows = self.rows.read_bytes().decode().splitlines()
        cells = rows[line].split(",")
        for key, value in changes.items():
            cells[FIELDS.index(key)] = str(value)
        rows[line] = ",".join(cells)
        self.rows.write_bytes(("\n".join(rows) + "\n").encode())

    def reject(self, why, *, rehash=False):
        if rehash:
            m = self.read(self.archive)
            for p in (self.rows, self.summary):
                m["files"][p.name] = sha(p.read_bytes())
            self.save(self.archive, m)
        with self.assertRaisesRegex(ValueError, why):
            check(self.root)

    def test_roundtrip(self):
        out = check(self.root)
        self.assertEqual((out["overlap"], out["csv_rows"], out["limited_indices"]), (0, 4096, [528]))
        self.assertTrue(out["primary"]["promising"])
        self.assertAlmostEqual(student_cdf(float(T), 1023), .95, places=12)
        self.assertAlmostEqual(student_cdf(1, 1), .75, places=14)
        self.assertEqual(limit([0, 0], True), (0.0, True, False))
        self.assertEqual(limit([0, 0], False), (0.0, True, True))
        r = out["policies"]["R30"]
        self.assertEqual([r[k]["sum"] for k in ("d_score", "d_bad", "d_utility")],
                         [9921458, -221, 13015458])
        self.assertEqual(r["chosen"]["cohort"], 66070)
        self.assertEqual((r["d_bad"]["losses"], r["gain_but_more_bad"]), (155, 54))

    def test_nonconstant_gate_equality(self):
        # For two values a-b and a+b the standard error is exactly b.
        a, b = T.numerator, T.denominator
        self.assertEqual(limit([a-b, a+b], True)[1:], (False, False))
        self.assertEqual(limit([-a-b, -a+b], False)[1:], (False, True))
        self.assertTrue(limit([a+1-b, a+1+b], True)[2])
        self.assertFalse(limit([-a+1-b, -a+1+b], False)[2])

    def test_documented_examples(self):
        seeds = self.read(self.trial / "plan.json")
        groups, _ = read_rows(self.rows.read_bytes(), seeds)
        r = groups["R30"]
        self.assertEqual([r[47][k] for k in ("seed", "cohort", "ref_bad", "bad", "d_score",
                                             "d_bad", "d_utility")],
                         [1115395148, 70, 25, 28, 50607, 3, 8607])
        self.assertEqual((r[600]["d_utility"], r[600]["d_bad"]), (-177870, 3))
        self.assertEqual(sum(x["d_utility"] < 0 and x["d_bad"] > 0 for x in r), 101)
        self.assertEqual(sum(x["selected"] != "reference" and not x["d_utility"] for x in r), 25)
        self.assertEqual(sum(x["cancelled"] - x["ref_cancelled"] for x in r), -68)
        self.assertEqual(sum(x["delayed"] - x["ref_delayed"] for x in r), -153)

    def test_windows_checkout(self):
        for p in self.root.glob("*/*"):
            p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.assertTrue(check(self.root)["verified"])

    def test_overlap_with_excluded(self):
        plan = self.trial / "plan.json"
        data = self.read(plan)
        data[0] = self.read(self.root / "incident/PLAN.json")[0]
        self.save(plan, data)
        self.reject("overlap")

    def test_exclusion_order(self):
        plan = self.root / "incident/PLAN.json"
        self.save(plan, self.read(plan)[::-1])
        self.reject("fingerprint H")

    def test_seed_duplicate(self):
        plan = self.trial / "plan.json"
        values = self.read(plan)
        values[0] = values[-1]
        self.save(plan, values)
        self.reject("seed list")

    def test_sources(self):
        data = self.read(self.archive)
        data["sources"]["lab.py"] = "1" * 64
        self.save(self.archive, data)
        self.reject("registry C")

    def test_shared_seal_tampering(self):
        for path in (self.archive, self.report, self.summary):
            data = self.read(path)
            data["seal"] = "9" * 64
            self.save(path, data)
        self.reject("H/C/B", rehash=True)

    def test_raw_member_hash(self):
        data = self.read(self.archive)
        data["files"]["observations.csv"] = "0" * 64
        self.save(self.archive, data)
        self.reject("member digest")

    def test_reference_changed(self):
        self.alter_row(2, ref_score=5872593, ref_utility=5466593, d_score=173126, d_utility=201126)
        self.reject("different ledger", rehash=True)

    def test_threshold_monotonicity(self):
        self.alter_row(4, delayed=11, bad=28, utility=5653719, d_bad=2, d_utility=145127)
        self.reject("non-monotone", rehash=True)

    def test_cohort(self):
        self.alter_row(1, cohort=64)
        self.reject("inconsistent cohort", rehash=True)

    def test_zero_fee(self):
        self.alter_row(3, fee=14000)
        self.reject("terms", rehash=True)

    def test_missing_shift(self):
        self.rows.write_bytes(b"\n".join(self.rows.read_bytes().split(b"\n")[:-5]) + b"\n")
        self.reject("row count", rehash=True)

    def test_crossed_members(self):
        self.alter_row(2, policy="R30")
        self.reject("order", rehash=True)

    def test_both_reports_wrong(self):
        for path in (self.summary, self.report):
            data = self.read(path)
            data["policies"]["R60"]["d_bad"]["wins"] += 1
            self.save(path, data)
        self.reject("paired statistics R60", rehash=True)

    def test_independent_only(self):
        data = self.read(self.report)
        data["policies"]["R0"]["d_score"]["sd"] += .001
        self.save(self.report, data)
        self.reject("independent paired statistics R0")

    def test_wrong_sign(self):
        self.alter_row(1, d_bad=2)
        self.reject("delta bad", rehash=True)

    def test_csv_arithmetic(self):
        self.alter_row(1, utility=5667718)
        self.reject("utility", rehash=True)

    def test_bad_label(self):
        data = self.read(self.report)
        data["primary"]["promising"] = 1
        self.save(self.report, data)
        self.reject("primary decision")

    def test_status_four(self):
        data = self.read(self.report)
        data["status4"][0]["nodes"] -= 1
        self.save(self.report, data)
        self.reject("status 4 receipt")

    def test_duplicate_json_key(self):
        self.summary.write_bytes(b'{"count":1024,' + self.summary.read_bytes()[1:])
        self.reject("duplicate JSON", rehash=True)

    def test_unobservable_ties(self):
        for path in (self.summary, self.report):
            data = self.read(path)
            data["policies"]["R30"]["multiple_best"] -= 1
            self.save(path, data)
        # No joint solution sets in CSV. Only the external snapshot can detect this.
        self.reject("manifest snapshot", rehash=True)

    def test_independent_fingerprint(self):
        data = self.read(self.report)
        data["review"]["elapsed_s"] += 1
        self.save(self.report, data)
        self.reject("independent snapshot")


if __name__ == "__main__":
    unittest.main()
