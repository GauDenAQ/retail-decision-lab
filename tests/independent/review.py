"""Execute reviewer-owned tests from a fresh evidence folder, with source checksums."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
from importlib.metadata import version

ROOT = Path(__file__).resolve().parents[2]
TESTS = Path("tests/independent")
DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def signatures(project: str) -> dict[str, dict[str, str]]:
    def digest(paths):
        return {p.as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                for p in sorted(paths) if p.is_file()}

    members = ("P01", "P02", "P03", "P04", "P07") if project == "integrated" else (project,)
    focused = TESTS / f"test_{project.lower()}.py"
    core = [Path("src/retail_lab/world.py")]
    if project == "integrated":
        core.extend(Path("src/retail_lab").rglob("*.py"))
    solver = [p for member in members for p in (Path("projects") / member).rglob("*.py")
              if not p.name.startswith("test_")]
    reviewer = [p for p in TESTS.rglob("*.py") if not p.name.startswith("test_")]
    return {"solver": digest(solver), "core": digest(core),
            "reviewer": digest([*reviewer, TESTS / "test_contract.py", focused, Path("pytest.ini")])}


def code_hash(project: str) -> str | dict | None:
    """Independently reproduce the application fingerprint, including its CLI and configs."""
    if project == "integrated":
        return {p: code_hash(p) for p in ("P01", "P02", "P03", "P04", "P07")}
    inputs = [Path("lab.py"), Path("requirements.lock"), *sorted(Path("configs").glob("*.json")),
              *sorted(Path("src/retail_lab").glob("*.py")),
              *sorted((Path("projects") / project).glob("*.py"))]
    if not all(path.exists() for path in inputs):
        return None
    fingerprint = sha256()
    for path in inputs:
        fingerprint.update(path.as_posix().encode("utf-8"))
        fingerprint.update(b"\0")
        fingerprint.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return fingerprint.hexdigest()


def artifacts(directory: Path) -> dict[str, str]:
    paths = [p for p in directory.iterdir() if p.is_file() and p.name != "review.json"]
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def check_latest(project: str) -> int:
    """Do not silently reuse an older favorable result if a later attempt failed."""
    matches = sorted(Path("runs").glob(f"reviewer_{project}_????????T????????????Z"))
    if not matches:
        print(f"{project} | MISSING")
        return 2
    folder = matches[-1]
    try:
        manifest = json.loads((folder / "review.json").read_text(encoding="utf-8"))
        current = (
            manifest["project"] == project
            and manifest["review_exit"] == manifest["pytest_exit"] == 0
            and manifest["stable_sources"] and not manifest["skipped_or_xfail"]
            and manifest["passed"] >= 2
            and manifest["sources_sha256_lf"] == signatures(project)
            and manifest["code_hash"] == code_hash(project)
            and manifest["artifacts_sha256"] == artifacts(folder)
        )
    except (OSError, KeyError, ValueError, TypeError):
        current = False
    print(f"{project} | {'MATCH' if current else 'RECHECK'} | {folder.as_posix()}")
    return 0 if current else 3


def run_project(project: str) -> int:
    now = datetime.now(timezone.utc)
    directory = Path("runs") / f"reviewer_{project}_{now:%Y%m%dT%H%M%S%fZ}"
    directory.mkdir(parents=True, exist_ok=False)
    before = signatures(project)
    application = code_hash(project)
    command = ["-m", "pytest", "-p", "no:cacheprovider", "-vv", "--tb=short",
               f"--basetemp={directory.as_posix()}/pytest",
               f"{TESTS}/test_{project.lower()}.py"]
    if project != "integrated":
        command.append(f"{TESTS}/test_contract.py")
    environment = dict(os.environ, RDL_REVIEW_PROJECT=project, RDL_REVIEW_OUT=str(directory),
                       OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
                       PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    start = time.monotonic()
    result = subprocess.run([sys.executable, *command], env=environment,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.monotonic() - start
    log = result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    log = log.replace(str(ROOT), ".").replace(ROOT.as_posix(), ".")
    log = log.replace(str(Path.home()), "<home>").replace(Path.home().as_posix(), "<home>")
    (directory / "pytest.txt").write_text(log, encoding="utf-8")
    after = signatures(project)
    stable = before == after and application == code_hash(project)
    skip = " skipped" in log or " xfailed" in log or " xpassed" in log
    counts = re.findall(r"(\d+) passed\b", log)
    passed = int(counts[-1]) if counts else 0
    verdict = result.returncode or (0 if stable and not skip and passed >= 2 else 3)
    manifest = {
        "notice": DISCLAIMER, "project": project, "started_utc": now.isoformat(),
        "command": f"python tests/independent/review.py {project}", "pytest_args": command,
        "python": platform.python_version(),
        "versions": {name: version(name) for name in ("pytest", "numpy", "scipy")},
        "sources_sha256_lf": before, "code_hash": application,
        "stable_sources": stable, "elapsed_s": elapsed,
        "pytest_exit": result.returncode, "review_exit": verdict, "skipped_or_xfail": skip,
        "passed": passed, "artifacts_sha256": artifacts(directory),
        "log_sha256": sha256((directory / "pytest.txt").read_bytes()).hexdigest(),
    }
    (directory / "review.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{directory.as_posix()} | exit={verdict} | stable={stable} | {elapsed:.2f}s")
    if verdict:
        print(log[-3500:])
    return verdict


def main() -> int:
    os.chdir(ROOT)
    items = [f"P{i:02d}" for i in range(1, 13)] + ["integrated"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-latest", action="store_true",
                        help="Only compare current application and review fingerprints with the latest evidence.")
    parser.add_argument("projects", nargs="+", choices=[*items, "all"])
    args = parser.parse_args()
    queue = items if "all" in args.projects else args.projects
    action = check_latest if args.check_latest else run_project
    return max(action(p) for p in queue)


if __name__ == "__main__":
    raise SystemExit(main())
