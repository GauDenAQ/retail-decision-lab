"""Retest published entry points. Run from a checkout with the locked packages installed."""

from pathlib import Path
import os, sys, subprocess, time, csv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, RUNS, IDS, code_hash, read, write, new_run, DISCLAIMER

COMMANDS = [
    "doctor",
    "list",
    "run P01 --profile small --seed 42",
    "verify P01 --profile small",
    "verify all --profile smoke",
    "benchmark P01 --profile standard --seed 42",
    "data --profile small --seed 42",
    "learn --profile standard --seed 42",
    "integrated --profile small --seed 42",
    "integrated --profile small --seed 43",
    "integrated --profile small --seed 43 --set budget_each=0.95",
    "integrated --profile small --seed 42 --set staff_pct=0",
    "integrated --profile smoke --seed 42 --set staff_pct=40 --set budget_each=100 --set call_pct=100 --set sms_pct=100 --set app_pct=100",
    "report",
    "exercise P01 --new",
]


def main():
    folder = new_run("acceptance")
    freeze = {k: code_hash(k) for k in IDS}
    doc = dict(notice=DISCLAIMER, freeze=freeze, commands=[], integration=[], state="RUNNING")
    for pos, cmd in enumerate(COMMANDS):
        before = set(RUNS.iterdir())
        start = time.perf_counter()
        result = subprocess.run(
            [sys.executable, "lab.py", *cmd.split()],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=dict(os.environ, PYTHONUTF8="1"),
            timeout=300,
        )
        name = "python lab.py " + cmd
        (folder / f"{pos:02}.log").write_bytes(result.stdout)
        record = dict(command=name, exit=result.returncode, wall_s=time.perf_counter() - start)
        doc["commands"].append(record)
        print(name, result.returncode, flush=True)
        write(folder / "acceptance.json", doc)
        if result.returncode:
            raise ValueError((name, folder, result.stdout[-500:]))
        new = [
            p
            for p in set(RUNS.iterdir()) - before
            if p.is_dir() and p.name.encode() in result.stdout
        ]
        if cmd.startswith("integrated "):
            (root,) = new
            d = root / "integrated"
            manifest = read(d / "run_manifest.json")
            if manifest["state"] != "VERIFIED" or any(read(d / "validator.json").values()):
                raise ValueError(root)
            doc["integration"].append(dict(manifest=manifest, metrics=read(d / "metrics.json")))
        if cmd.startswith("learn"):
            (root,) = new
            doc["learning"] = read(root / "P10/calibration.json")
        if cmd.startswith("data"):
            (root,) = new
            tables = list(root.rglob("*.csv"))
            if len(tables) != 14:
                raise ValueError(tables)
            doc["tables"] = {f.name: len(f.read_bytes().splitlines()) - 1 for f in sorted(tables)}
        if cmd == "report":
            with (RUNS / "latest.csv").open(encoding="utf-8-sig") as f:
                report = list(csv.DictReader(f))
            if tuple(r["project"] for r in report) != IDS or any(
                r["status"] != "VALIDATED_RUN" for r in report
            ):
                raise ValueError("Missing or invalid fresh runs")
    if freeze != {p: code_hash(p) for p in IDS}:
        raise ValueError("Code changed")
    doc["state"] = "VERIFIED"
    write(folder / "acceptance.json", doc)
    (ROOT / "reports").mkdir(exist_ok=True)
    write(ROOT / "reports/acceptance.json", doc)
    print(folder.name)


if __name__ == "__main__":
    main()
