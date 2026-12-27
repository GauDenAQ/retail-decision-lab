"""Small hand examples, an independent all-splits oracle and read-only fault injection."""
from collections import Counter
from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import product
import json
from statistics import fmean
from unittest import TestCase
from unittest.mock import patch

from quality.acceptance import records
from quality.comparator_selection import report
from quality.comparator_selection.__main__ import main
from quality.comparator_selection.selection import choose, project, side


def example(score=5):
    return [dict(seed=i, scores={"baseline": a, "other": b, "solve": score})
            for i, (a, b) in enumerate([(10, 0)] + [(1, 3)] * 4)]


class Golden(TestCase):
    def test_reselect_then_evaluate(self):
        data, folds = project(example())
        self.assertEqual(data["fixed"], "baseline")
        self.assertEqual(data["fixed_delta"], 2.2)
        self.assertEqual(data["loo"]["delta"], 4.2)
        self.assertEqual(data["loo"]["selected"], {"baseline": 4, "other": 1})
        self.assertEqual(data["half"]["delta"], 3.4)
        self.assertEqual(data["half_plus"]["delta"], 3.8)
        self.assertEqual(folds["loo"][0]["test"], [0])
        self.assertEqual(folds["loo"][0]["delta"], 5)
        self.assertEqual(folds["loo"][0]["fixed_delta"], -5)
        self.assertEqual(data["loo"]["split_counts"], dict(higher=5, tied=0, lower=0))

        # The real sample retaining its signs must not be baked into the program.
        x, _ = project(example(score=2))
        self.assertEqual(x["fixed_side"], "lower")
        self.assertEqual(x["loo"]["side"], "higher")

    def test_held_scores_and_solve_cannot_influence_choice(self):
        orig, before = project(example())
        edited = example(score=-1000)
        edited[0]["scores"].update(baseline=-90, other=99)
        after, folds = project(edited)
        self.assertNotEqual(after["fixed"], orig["fixed"])
        for name, splits in before.items():
            for x, y in zip(splits, folds[name]):
                if 0 in x["test"]:
                    self.assertEqual((x["selected"], x["tied"]), (y["selected"], y["tied"]))
                    self.assertNotEqual(x["delta"], y["delta"])
        with self.assertRaises(ValueError):
            choose([s["scores"] for s in edited])

    def test_priority_and_classification_are_different(self):
        rows = [dict(seed=i, scores={"other": 0, "baseline": 0, "solve": 0}) for i in range(5)]
        self.assertEqual(project(rows)[0]["fixed"], "baseline")
        self.assertEqual(project(rows, extended=True)[0]["fixed"], "other")
        for r in rows:
            r["scores"]["other"] = 1e-9
        d, _ = project(rows)
        self.assertEqual((d["fixed"], d["fixed_side"]), ("other", "tied"))
        self.assertEqual(side(1e-8), "tied")
        self.assertEqual(side(-1e-8), "tied")
        self.assertEqual(side(-1.00001e-8), "lower")

    def test_reject_bad_matrix(self):
        for mutation in (lambda r: r.pop(),
                         lambda r: r[1].update(seed=0),
                         lambda r: r[1]["scores"].pop("other"),
                         lambda r: r[1]["scores"].update(solve=True),
                         lambda r: r[1]["scores"].update(baseline=float("nan"))):
            rows = example()
            mutation(rows)
            with self.assertRaises(ValueError):
                project(rows)


class Public(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.details = report.build()

    def test_selection_and_table_match_archive(self):
        report.check(self.result)
        for signs in self.result["by_rule"].values():
            self.assertEqual(signs, dict(higher=11, tied=2, lower=3))
        p = self.result["projects"]
        self.assertEqual({pid for pid, q in p.items() if q["loo"]["switches"]}, {"P16"})
        self.assertEqual(p["P12"]["half"]["selected"], dict(baseline=4, interim=0, neyman=6))
        self.assertEqual(p["P16"]["loo"]["selected"], dict(baseline=2, value_first=3))
        self.assertEqual(p["P14"]["loo"]["training_ties"], 1)
        self.assertEqual(p["P14"]["loo"]["min_mean_over_ties"], 0.8)
        self.assertEqual(p["P14"]["loo"]["max_mean_over_ties"], 1.4)
        seed62 = next(f for f in self.details["P14"]["splits"]["loo"] if f["test"] == [62])
        self.assertEqual(seed62["tied"], ["baseline", "unique"])
        self.assertEqual(seed62["selected_train"], 93.5)

    def test_all_masks_from_original_kpis(self):
        # Independent path. Use Boolean masks (not combinations), Python floats
        # and raw detail records. Never consume the prepared scores in verify().
        root = records.ROOT / "reports"
        base = json.loads((root / "evaluation.json").read_bytes())["projects"]
        comparisons = 0
        for pid, data in self.details.items():
            src = base[pid] if pid in base else json.loads((root / f"extended/{pid}.json").read_bytes())
            seeds = src["seeds"]
            raw = [{k: v["kpi"] for k, v in r["details" if pid in base else "methods"].items()}
                   for r in src["runs"]]
            controls = [k for k in src["paired"] if k != "solve"]
            if pid in base:
                controls.sort()
            self.assertEqual(max(controls, key=lambda c: fmean(r[c] for r in raw)), data["fixed"])
            for name, folds in data["splits"].items():
                size = {"loo": len(seeds)-1, "half": len(seeds)//2, "half_plus": 3}[name]
                by_train = {tuple(f["train"]): f for f in folds}
                self.assertEqual(len(by_train), len(folds))
                chosen, deltas = Counter(), []
                for mask in product((False, True), repeat=len(seeds)):
                    if sum(mask) != size:
                        continue
                    train = [i for i, selected in enumerate(mask) if selected]
                    test = [i for i, selected in enumerate(mask) if not selected]
                    fold = by_train.pop(tuple(seeds[i] for i in train))
                    self.assertEqual(fold["test"], [seeds[i] for i in test])
                    pick = max(controls, key=lambda c: fmean(raw[i][c] for i in train))
                    self.assertEqual(fold["selected"], pick)
                    delta = fmean(raw[i]["solve"] - raw[i][pick] for i in test)
                    self.assertAlmostEqual(fold["delta"], delta, places=9)
                    self.assertGreaterEqual(fold["delta"], fold["fixed_delta"])
                    chosen[pick] += 1
                    deltas.append(delta)
                    comparisons += 1
                self.assertFalse(by_train)
                stats = self.result["projects"][pid][name]
                self.assertEqual(Counter(stats["selected"]), chosen)
                self.assertAlmostEqual(stats["delta"], fmean(deltas), places=9)
        self.assertEqual(comparisons, 1348)

    def reject_source(self, name, edit):
        path = records.ROOT / name
        altered = json.loads(path.read_bytes())
        edit(altered)
        original = records.file_bytes

        def read(p):
            return json.dumps(altered).encode() if p == path else original(p)

        err = StringIO()
        with patch.object(records, "file_bytes", read), redirect_stderr(err):
            self.assertEqual(main(["--check"]), 1)
        self.assertIn("Không khớp", err.getvalue())

    def test_corrupted_sources(self):
        self.reject_source("reports/evaluation.json",
                           lambda d: d["projects"]["P03"]["runs"][0]["scores"].update(solve=99))
        self.reject_source("reports/extended/P16.json", lambda d: d["runs"].pop())
        self.reject_source("reports/extended/P14.json",
                           lambda d: d["runs"][0]["methods"]["unique"].update(kpi=93))
        self.reject_source("reports/extended/P13.json",
                           lambda d: d["runs"][0]["meta"]["decisions"].update(buffered="0" * 64))

    def test_corrupted_outputs(self):
        changed = deepcopy(self.result)
        changed["projects"]["P16"]["loo"]["switches"] = 0
        with self.assertRaisesRegex(ValueError, "selection.json"):
            report.check(changed)
        read = report.lf

        def tamper(p):
            b = read(p)
            return b.replace(b"132,0711", b"132,0712") if p.name == "README.md" else b

        with patch.object(report, "lf", tamper), self.assertRaisesRegex(ValueError, "README.md"):
            report.check(self.result)
