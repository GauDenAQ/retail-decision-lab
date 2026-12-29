"""Tests for the predeclared decision and the sealed paired evidence."""

from copy import deepcopy
import csv
from math import sqrt
from random import Random
from statistics import fmean, stdev
import unittest

from scipy.stats import t

from . import __main__ as study


class Check(unittest.TestCase):
    def test_rule_can_reject_even_with_positive_mean(self):
        perfect = {key: 0 for key in study.FIELDS}
        perfect["net_delta"] = 1
        rows = [dict(perfect) for _ in study.SEEDS]
        self.assertTrue(study.summarize(rows)["accepted"])
        for violation in ("wait_longer", "new_bad", "lost"):
            rows[0][violation] = 1
            self.assertFalse(study.summarize(rows)["accepted"])
            rows[0][violation] = 0
        rows[0]["net_delta"] = -200
        result = study.summarize(rows)
        self.assertGreater(result["net"]["mean"], 0)
        self.assertFalse(result["accepted"])
        with self.assertRaises(ValueError):
            study.summarize(rows[:-1])

    def test_arrival_domains_and_assignment(self):
        for seed in (study.SEEDS[0], study.SEEDS[-1]):
            vectors = {name: leads for name, leads, _ in study.arrival_grade.scenarios(seed, 144)}
            self.assertEqual(vectors["late15"], (-15,) * 144)
            r = Random(seed + 285)
            expected = tuple(r.choice((-15, -10, -5, 0, 5, 10, 15)) for _ in range(144))
            self.assertEqual(vectors["mixed"], expected)

    def test_seal_and_replay(self):
        records = study.opened(study.PACK)
        self.assertEqual([r["seed"] for r in records], list(range(28709001, 28709257)))
        for index in (0, 128, 255):
            self.assertEqual({scene for scene, _, _ in study.case(records[index])}, set(study.SCENES))
        bad = deepcopy(records[0])
        bad["variants"]["causal"] = []
        with self.assertRaisesRegex(ValueError, "Changed causal"):
            list(study.case(bad))

    def test_rebuild_summary_from_csv(self):
        path = study.PACK / "shifts.csv"
        report = study.trial.read(study.PACK/"summary.json")
        self.assertEqual(study.sha(path.read_bytes().replace(b"\r\n", b"\n")), report["csv_sha256"])
        self.assertEqual(study.digest(study.trial.read(study.PACK/"seal.json")), report["seal_sha256"])
        with path.open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 512)
        for scene in study.SCENES:
            sample = [r for r in rows if r["scene"] == scene]
            self.assertEqual([int(r["seed"]) for r in sample], list(study.SEEDS))
            for r in sample:
                self.assertEqual(int(r["bad_delta"]), int(r["new_bad"]) - int(r["rescued"]))
                self.assertEqual(int(r["net_delta"]),
                                 int(r["score_delta"]) - 14000 * int(r["bad_delta"]))
            tar = report["results"][scene]
            effects = [int(r["net_delta"]) for r in sample]
            low, high = t.interval(.95, 255, loc=fmean(effects), scale=stdev(effects)/sqrt(256))
            self.assertEqual([round(low, 6), round(high, 6)], tar["net"]["t95"])
            totals = {k: sum(int(r[k]) for r in sample) for k in study.FIELDS}
            self.assertEqual(totals, tar["totals"])
            self.assertEqual(tar["accepted"],
                             low > 0 and not (totals["new_bad"] + totals["lost"] + totals["wait_longer"]))
        self.assertEqual(report["accepted"], all(g["accepted"] for g in report["results"].values()))


if __name__ == "__main__":
    unittest.main()
