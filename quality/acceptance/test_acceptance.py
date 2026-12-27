"""Small isolated copies only. No need for Git, a Python package, solver or hidden input."""

from contextlib import contextmanager, redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from . import raw_runs, records, scores
from .__main__ import main
from .records import Mismatch, ROOT, digest, parse, read
from .verify import verify


def minimal_copy(dst):
    # Copy only the public evidence, proof files and sources, never enumerate the runs folder.
    paths = set(read(Path(__file__).with_name("snapshot.json"))["sha256_lf"])
    paths.update(["lab.py", "extended.py", "requirements.lock", "pytest.ini",
                  "tools/release.py", "tools/extended_release.py", "quality/__init__.py",
                  "quality/acceptance/snapshot.json", "reports/loads.json", "reports/time_limit.json"])
    for pattern in ("configs/*.json", "src/retail_lab/*.py", "extensions/*.py",
                    "tests/independent/**/*.py", "tests/extended/*.py",
                    "projects/P*/**/*.py", "quality/acceptance/*.py"):
        paths.update(f.relative_to(ROOT).as_posix() for f in ROOT.glob(pattern))
    for item in tuple(paths):
        if item.endswith("/review.json"):
            paths.update(f.relative_to(ROOT).as_posix() for f in (ROOT / item).parent.iterdir() if f.is_file())
    for name in sorted(paths):
        target = dst / name
        target.parent.mkdir(exist_ok=True, parents=True)
        copyfile(ROOT / name, target)


@contextmanager
def changed(path, mutation=None):
    saved = path.read_bytes()
    try:
        if mutation is None:
            path.unlink()
        else:
            result = mutation(saved)
            assert saved != result
            path.write_bytes(result)
        yield
    finally:
        path.write_bytes(saved)


def edit(keys, value):
    def update(raw):
        data = cursor = parse(raw)
        for key in keys[:-1]:
            cursor = cursor[key]
        cursor[keys[-1]] = value
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return update


def call(root, *argv):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        code = main(["--root", str(root), "--json", *map(str, argv)])
    return code, json.loads(out.getvalue())


class TestPublic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="acceptance copy ")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "public copy"
        minimal_copy(cls.root)

    def reject(self, name, mutator=None, reason=""):
        with changed(self.root / name, mutator):
            code, out = call(self.root)
        self.assertEqual((code, out["state"]), (1, "REJECTED"))
        self.assertIn(reason, out["error"])

    def test_archived_standard_python_read_only(self):
        def tree():
            return {p.relative_to(self.root): (p.stat().st_mtime_ns, digest(p.read_bytes()))
                    for p in self.root.rglob("*") if p.is_file()}

        original = tree()
        self.assertFalse((self.root / ".git").exists())
        self.assertEqual([f.name for f in (self.root / "runs").iterdir()], ["summary.csv"])
        cmd = [sys.executable, "-B", "-S", "-X", "utf8", "-m", "quality.acceptance"]
        trial = subprocess.run([*cmd, "--json"], cwd=self.root, capture_output=True, check=False)
        self.assertEqual(trial.returncode, 0, trial.stdout[:300])
        self.assertEqual(json.loads(trial.stdout)["decision_files_checked"], 0)
        wrong = subprocess.run([*cmd, "--bad-arg"], cwd=self.root, capture_output=True, check=False)
        self.assertEqual(wrong.returncode, 2)
        self.assertEqual(tree(), original)

    def test_supporting_experiments(self):
        self.assertEqual(verify(self.root)["supporting"],
                         {"files_checked": 2, "loads": 12, "time_limits": 2})
        key = ["runs", 0]
        self.reject("reports/loads.json", edit(key+["methods", "solve", "status"], "FAILED"), "status")
        self.reject("reports/loads.json", edit(key+["wall_s"], 3), "khác bản lưu")
        for field, value in (("state", "FAILED"), ("exit_code", 1), ("exit_code", False),
                             ("data_hash", "0"*64), ("seed", 0)):
            with self.subTest(field=field):
                self.reject("reports/time_limit.json", edit(key+["manifest", field], value), field)
        self.reject("reports/time_limit.json", edit(["delta_k"], 0), "delta_k")

    def test_totals_and_three_controls(self):
        q = verify(self.root)
        self.assertEqual((q["paired_runs"], q["decisions_hashed_in_reports"], q["reviews"],
                          q["reviewer_checks"], q["attachments"]), (100, 335, 16, 144, 225))
        self.assertEqual(q["counts"]["delta_vs_fixed"], dict(higher=11, tied=2, lower=3))
        self.assertEqual(q["counts"]["delta_vs_baseline"], dict(higher=15, tied=0, lower=1))
        self.assertEqual(q["counts"]["delta_vs_best_each"], dict(higher=10, tied=3, lower=3))
        p = q["projects"]["P09"]
        self.assertEqual((p["delta_vs_baseline"]["mean"], p["delta_vs_fixed"]["mean"],
                          p["comparator_fixed"]), (164.2, -15.4, "roster_edf"))
        self.assertEqual((p["demo"]["delta_vs_baseline"], p["demo"]["delta_vs_best_each"]), (33, -2))
        p = q["projects"]["P14"]
        self.assertEqual((p["delta_vs_fixed"]["mean"], p["delta_vs_best_each"]["mean"]), (0.8, 0.0))
        self.assertEqual([r["comparator"] for r in p["runs"]],
                         ["baseline", "unique", "baseline", "unique", "baseline"])

    def test_missing_local_series_is_an_error_only_when_requested(self):
        result, doc = call(self.root, "--runs", self.root / "runs")
        self.assertEqual((result, doc["state"]), (1, "REJECTED"))

    def test_missing_reports_and_clipped_or_swapped_rows(self):
        self.reject("reports/extended/P16.json")
        self.reject("reports/reviews/P01/pytest.txt")
        self.reject("reports/extended/reviews/P13/review.json")
        self.reject("runs/summary.csv", lambda raw: b"\n".join(raw.splitlines()[:-1]), "số dòng")

        def duplicate(raw):
            rows = raw.splitlines(keepends=True)
            rows[-1] = rows[-2]
            return b"".join(rows)
        self.reject("runs/summary.csv", duplicate, "thứ tự bài")

    def test_stale_sources_and_review_evidence(self):
        self.reject("projects/P01/model.py", lambda b: b + b"\n# altered\n", "phiên bản")
        self.reject("tests/extended/test_p14.py", lambda b: b + b"\n# changed\n", "review_hash")
        self.reject("tests/independent/test_p01.py", lambda b: b + b"\n# changed\n", "dấu nguồn")
        self.reject("reports/extended/reviews/P13/pytest.txt", lambda b: b + b"5 passed\n", "đính kèm")
        self.reject("reports/reviews/P01/review.json", edit(["pytest_exit"], False), "pytest_exit")

    def test_numbers_status_and_links(self):
        self.reject("reports/evaluation.json",
                    edit(["projects", "P01", "runs", 0, "scores", "solve"], 1.0), "scores")
        self.reject("reports/extended/P14.json", edit(["runs", 0, "meta", "seed"], 1), "seed")
        self.reject("reports/extended/P13.json", edit(["runs", 0, "delta"], 0), "delta")
        self.reject("reports/extended/P13.json", edit(["runs", 0, "violations"], False), "violations")
        self.reject("reports/extended/P13.json", edit(["runs", 0, "methods", "solve", "status"], "FAILED"),
                    "trạng thái")
        self.reject("reports/reproduction.json", edit(["projects", 0, "decisions"], 0), "decisions")
        self.reject("reports/reconciliation.json", edit(["checks", 0, "reported"], 0), "reported")

    def test_paired_aggregation_and_site(self):
        self.reject("runs/summary.csv", lambda b: b.replace(b",roster_edf,", b",baseline,", 1), "comparator")
        self.reject("reports/extended/summary.csv",
                    lambda b: b.replace(b",-1822.8,", b",4383.4,", 1), "delta")
        self.reject("reports/extended/P13.json", edit(["paired", "baseline", "ci95", 0], 0.0), "ci95")
        self.reject("docs/catalog.json", edit(["comparison", "P01", "scores", 0, "solve"], -1), "scores")
        self.reject("docs/catalog.json", edit(["projects", 0, "snapshots", 0, "result", "delta"], -1), "delta")
        self.reject("FINAL.md", lambda b: b.replace(b"-15,40", b"164,20", 1), "Bảng báo cáo")

    def test_plausible_metadata_tamper_even_if_arithmetic_matches(self):
        # This only changes a valid-looking digest, leaving all monetary totals untouched.
        self.reject("reports/evaluation.json",
                    edit(["projects", "P12", "runs", 0, "decision_hashes", "solve"], "0" * 64),
                    "khác bản lưu")

    def test_crlf_source_normalization(self):
        path = self.root / "projects/P01/model.py"
        with changed(path, lambda b: b.replace(b"\r\n", b"\n") if b"\r\n" in b else b.replace(b"\n", b"\r\n")):
            self.assertEqual(verify(self.root)["paired_runs"], 100)


class TestLocalLedger(unittest.TestCase):
    def test_raw_evidence_is_tied_to_the_public_record(self):
        # Build a tiny structural fixture. The optional reader checks links, not feasibility.
        p = "P14"
        model = records.fields_model(ROOT, p)
        plan = read(ROOT / "configs/evaluation.json")
        record = read(ROOT / "reports/extended/P14.json")["runs"][0]
        meta = record["meta"]
        metrics = {k: v for k, v in record.items() if k != "meta"}
        with TemporaryDirectory(prefix="acceptance ledger ") as tmp:
            folder = Path(tmp)

            def put(name, value):
                raw = json.dumps(value, ensure_ascii=False).encode()
                (folder / (name + ".json")).write_bytes(raw)
                return digest(raw)

            def seal():
                # Recompute the mutable local checksum to make sure the public anchor matters.
                put("run_manifest", meta)
                content = (folder / "run_manifest.json").read_bytes() + b"\n" + (folder / "command.log").read_bytes()
                (folder / "integrity.sha256").write_text(digest(content), encoding="ascii")

            meta["data_hash"] = put("input", {})
            meta["config_hash"] = put("config", dict(n=model["n"], profile="standard"))
            meta["test_report_hash"] = put("test_report", dict(passed=True))
            meta["validator_hash"] = put("validator", dict(violations=0, issues={k: [] for k in model["methods"]}))
            meta["metrics_hash"] = put("metrics", metrics)
            for k, d in metrics["methods"].items():
                meta["decisions"][k] = put(k, {t: d[t] for t in ("status", "objective", "gap", "bound")})
            (folder / "command.log").write_bytes((" ".join(meta["command"]) + "\nexit=0").encode())
            seal()
            frozen = json.loads(json.dumps(record))

            def check():
                raw_runs._one(folder, meta["seed"], model, meta["code_hash"], plan, frozen)

            check()
            for name in ("command.log", "input.json", "solve.json", "metrics.json", "test_report.json"):
                with self.subTest(name=name), changed(folder / name, lambda b: b + b" "):
                    with self.assertRaises(Mismatch):
                        check()
            meta["decisions"]["solve"] = put("solve", {})
            seal()
            with self.assertRaisesRegex(Mismatch, "sổ mở rộng"):
                check()


class TestMath(unittest.TestCase):
    def test_equality_threshold_and_old_double_rounding(self):
        q = scores.stats([-1e-8, 1e-8, 0, 1.0000001e-8, -1.0000001e-8])
        self.assertEqual((q["wins"], q["ties"], q["losses"]), (1, 3, 1))
        self.assertEqual(scores.stats([149, 158, 156, 171, 187])["sd"], 15.023315213360863)

    def test_comparator_ties_and_no_per_seed_lookahead_in_fixed_column(self):
        rows = [dict(baseline=0, zebra=10, alpha=10, solve=9) for _ in range(5)]
        self.assertEqual(scores.contrasts(rows)[2], "alpha")
        self.assertEqual(scores.contrasts(rows, extended=True)[2], "zebra")
        self.assertEqual(scores.contrasts(rows)[3], ["zebra"] * 5)

    def test_duplicate_nan_inf_and_path_escape(self):
        for raw in (b'{"x":0,"x":1}', b'{"k":NaN}', b'{"k":-Infinity}', b'{"n":1e999}'):
            with self.assertRaises(Mismatch):
                parse(raw)
        for run in ("../20261226T190136Z_holdout_P01_79c1bdaf", "20261226T190136Z_holdout_P02_79c1bdaf"):
            with self.assertRaises(Mismatch):
                scores.run_id(run, "P01")


if __name__ == "__main__":
    unittest.main()
