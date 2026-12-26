"""Collect and verify signed-off reviewer runs. Local integrity, no external attestation."""

from pathlib import Path
import sys, subprocess, shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, RUNS, IDS, read, digest, code_hash
import importlib.util


def reviewer():
    spec = importlib.util.spec_from_file_location(
        "independent", ROOT / "tests/independent/review.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(export=False):
    impl = reviewer()
    if export:
        subprocess.run(
            [sys.executable, "tests/independent/review.py", "--check-latest", "all"],
            cwd=ROOT,
            check=True,
        )
    results = {}
    for p in (*IDS, "integrated"):
        dest = ROOT / "reports/reviews" / p
        if export:
            latest = sorted(RUNS.glob(f"reviewer_{p}_????????T????????????Z"))[-1]
            dest.mkdir(parents=True, exist_ok=True)
            for file in latest.iterdir():
                if file.is_file():
                    shutil.copyfile(file, dest / file.name)
        doc = read(dest / "review.json")
        if (
            doc["project"] != p
            or doc["code_hash"] != impl.code_hash(p)
            or doc["sources_sha256_lf"] != impl.signatures(p)
            or doc["skipped_or_xfail"]
            or doc["review_exit"]
            or doc["pytest_exit"]
            or not doc["stable_sources"]
            or doc["passed"] < 2
            or doc["artifacts_sha256"] != impl.artifacts(dest)
        ):
            raise ValueError(f"Evidence mismatch: {p}")
        results[p] = doc
    return results


if __name__ == "__main__":
    import os

    os.chdir(ROOT)
    results = verify("--export" in sys.argv)
    print(f"Matched {len(results)} reviews")
