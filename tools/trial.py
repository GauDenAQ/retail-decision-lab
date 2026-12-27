"""Run the stock P12 command, verify its method labels and save a separate receipt."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from research.trial_revision import NOTICE
from research.trial_revision.records import load, parse, require, run_folder
from retail_lab.engine import ROOT


def locate(stdout: str) -> Path:
    lines = stdout.splitlines()
    require(len(lines) == 3 and lines[0] == NOTICE and lines[2].startswith("P12 "), "P12 output")
    path = Path(lines[1])
    require(
        len(path.parts) == 2
        and path.parts[0] == "runs"
        and re.fullmatch(r"\d{8}T\d{6}Z_run_[0-9a-f]{8}", path.parts[1]),
        "P12 run path",
    )
    parent = ROOT / path
    target = parent / "P12"
    require(target.resolve() == target and target.is_dir(), "Unexpected run directory")
    return target


def check(folder: Path, profile: str, seed: int):
    result = run_folder(folder)
    require(result["verified"] is True and result["seed"] == seed, "Incorrect run or seed")
    meta = parse(load(folder / "run_manifest.json"))
    require(meta["profile"] == profile and meta["run_id"] == folder.parent.name, "Run identity")
    require(
        meta["command"]
        == ["python", "lab.py", "run", "P12", "--profile", profile, "--seed", str(seed)],
        "Unexpected parameters",
    )
    receipt = folder.parent / "audit-P12.json"
    data = dict(profile=profile, run=folder.parent.name, **result)
    with receipt.open("x", encoding="utf8", newline="\n") as f:
        json.dump(data, f, allow_nan=False, ensure_ascii=False, indent=2)
        f.write("\n")
    require(parse(load(receipt)) == data, "Receipt round trip")
    return receipt


def run(profile, seed):
    require(type(seed) is int and 0 <= seed < 2**31, "Seed outside range")
    require(profile in ("smoke", "small", "standard"), "Unsupported profile")
    process = subprocess.run(
        [sys.executable, "-B", "lab.py", "run", "P12", "--profile", profile, "--seed", str(seed)],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        timeout=120,
        check=True,
    )
    folder = locate(process.stdout)
    receipt = check(folder, profile, seed)
    return dict(disclaimer=NOTICE, verified=True, receipt=receipt.relative_to(ROOT).as_posix())


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--profile", choices=("smoke", "small", "standard"), default="small")
    p.add_argument("--seed", required=True, type=int)
    args = p.parse_args()
    try:
        response = run(args.profile, args.seed)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        ArithmeticError,
        subprocess.SubprocessError,
    ) as exc:
        response = dict(disclaimer=NOTICE, verified=False, error=str(exc)[:200])
    print(json.dumps(response, ensure_ascii=False))
    return 0 if response["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
