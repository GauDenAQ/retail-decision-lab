"""Read-only cross-check of the public CSV, frozen source map, plan and summary."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

from .reference import paired, holm

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
STUDIES = {
    "capital": (3000, "nghìn đồng / 12 tháng"),
    "portfolio": (800, "triệu đồng quy đổi / năm"),
    "queueing": (750, "hồ sơ đúng hạn/ngày"),
    "retention": (5000, "nghìn đồng/90 ngày"),
    "inventory": (180, "nghìn đồng / 14 ngày"),
    "coordination": (1000, "nghìn đồng / 30 ngày"),
}
SCENARIOS = ("base", "shift")
METHODS = ("baseline", "reference", "candidate")
HASHES = ("input_hash", "record_hash", "file_hash", "code_hash")
TIMING = ("solve_s", "audit_s", "peak_mib")
FIELDS = ("study", "scenario", "seed", "n", *METHODS, "delta", *HASHES, *TIMING)


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def _strict_object(entries):
    out = dict(entries)
    require(len(out) == len(entries), "Duplicate JSON key")
    return out


def _float(value):
    out = float(value)
    require(math.isfinite(out), "Nonfinite value")
    return out


def _parse(data):
    return json.loads(
        data, parse_float=_float, object_pairs_hook=_strict_object, parse_constant=_float
    )


def _hash(blob):
    return sha256(blob.replace(b"\r\n", b"\n")).hexdigest()


def _read_plan(folder, commitment_path):
    data = (folder / "confirmation-plan.json").read_bytes()
    commitment = commitment_path.read_text("utf-8-sig").split()
    require(commitment and commitment[0] == _hash(data), "Plan commitment mismatch")
    plan = _parse(data)
    require(type(plan) is dict and set(plan) == set(STUDIES), "Study roster")
    seen = set()
    for name, seeds in plan.items():
        require(type(seeds) is list and len(seeds) == 100, f"{name}: expected 100 seeds")
        for s in seeds:
            require(
                type(s) is int and 10_000_000 <= s < 2**31 and s not in seen,
                f"{name}: invalid, repeated or overlapping seed",
            )
            seen.add(s)
    return plan


def _plan(folder, root):
    initial = root / "studies/plan.sha256"
    replacement = root / "studies/plan-v2.sha256"
    if not replacement.exists():
        require(
            not (folder / "round1/confirmation-plan.json").exists(),
            "Missing replacement commitment",
        )
        return _read_plan(folder, initial)
    first = _read_plan(folder / "round1", initial)
    final = _read_plan(folder, replacement)
    for name in STUDIES.keys() - {"coordination"}:
        require(first[name] == final[name], f"{name}: changed original seed list or ordering")
    old = {seed for seeds in first.values() for seed in seeds}
    require(old.isdisjoint(final["coordination"]), "Replacement overlaps original plan")
    return final


def _inventory(root, name):
    folder = root / "studies" / name
    paths = {
        root / p
        for p in (
            "lab.py",
            "requirements.lock",
            "studies/__init__.py",
            "studies/CONTRACT.md",
            "studies/plan.sha256",
        )
    }
    paths.update((folder / "PROTOCOL.md", folder / "api.py"))
    paths.update((root / "configs").glob("*.json"))
    paths.update(
        p
        for p in folder.glob("*.json")
        if p.stem in {"policy", "hyperparameters", "parameters", "config"}
    )
    for area in ("projects", "extensions", "src/retail_lab", f"studies/{name}"):
        paths.update(p for p in (root / area).rglob("*.py") if not p.name.startswith("test_"))
    return {p.relative_to(root).as_posix(): _hash(p.read_bytes()) for p in paths}


def _check_freeze(folder, root):
    frozen = _parse((folder / "freeze.json").read_bytes())
    require(set(frozen) == set(STUDIES), "Missing or unexpected study in freeze")
    versions = {}
    for name, locked in frozen.items():
        actual = _inventory(root, name)
        require(locked["sources"] == actual, f"{name}: changed study or shared code")
        expected = _hash(
            json.dumps(actual, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
                "utf-8"
            )
        )
        require(locked["code_hash"] == expected, f"{name}: wrong code hash")
        versions[name] = expected
    return versions


def _rows(folder, expected, versions):
    output = {}
    by_tag = {"file_hash": set(), "record_hash": set()}
    with (folder / "paired.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        require(sorted(reader.fieldnames or []) == sorted(FIELDS), "CSV header")
        for line, row in enumerate(reader, 2):
            label = f"CSV line {line}"
            require(None not in row and all(type(v) is str and v for v in row.values()), label)
            name, case = row["study"], row["scenario"]
            require(name in STUDIES and case in SCENARIOS, f"{label}: unknown study or scenario")
            require(
                re.fullmatch(r"[0-9]+", row["seed"]) and row["n"] == str(STUDIES[name][0]),
                f"{label}: seed or n",
            )
            seed = int(row["seed"])
            key = (name, case, seed)
            require(
                seed in expected[name] and key not in output, f"{label}: unplanned or repeated seed"
            )
            require(all(re.fullmatch("[a-f0-9]{64}", row[h]) for h in HASHES), f"{label}: hash")
            require(row["code_hash"] == versions[name], f"{label}: version")
            for tag, seen in by_tag.items():
                require(row[tag] not in seen, f"{label}: reused {tag}")
                seen.add(row[tag])
            for field in (*METHODS, "delta", *TIMING):
                row[field] = _float(row[field])
            require(all(row[f] >= 0 for f in TIMING), f"{label}: negative timing or memory")
            # The export stores round-trip representations of the original binary scores.
            require(row["delta"] == row["candidate"] - row["reference"], f"{label}: delta")
            output[key] = row
    required = {
        (name, case, seed)
        for name, seeds in expected.items()
        for case in SCENARIOS
        for seed in seeds
    }
    require(set(output) == required, "Missing study, seed or scenario")
    return output


def _number(actual, expected, label, scale=None, *, inference=False):
    if expected is None:
        require(actual is None, f"{label}: inferential statistic must be null")
        return
    require(type(actual) in (int, float) and math.isfinite(actual), f"{label}: finite number")
    reference = abs(expected) if scale is None else abs(scale)
    if expected == 0 and scale is None:
        require(actual == 0, f"{label}: expected zero")
    else:
        # Direct estimates involve only rounding error. Different numerical t implementations
        # require a separate relative allowance, never a blanket absolute p-value tolerance.
        tolerance = 32 * math.ulp(float(reference))
        if inference:
            tolerance = max(tolerance, 5e-10 * reference)
        require(abs(actual - expected) <= tolerance, f"{label}: value mismatch")


def _probability(actual, expected, label):
    _number(actual, expected, label, inference=True)
    if expected is not None:
        require(0 <= actual <= 1, f"{label}: invalid probability")


def _check_paired(values, published, label):
    target = paired(values)
    for key in ("n", "wins", "ties", "losses"):
        require(type(published[key]) is int and published[key] == target[key], f"{label}: {key}")
    for key in ("mean", "median", "sd", "min", "max"):
        _number(published[key], target[key], f"{label}.{key}")
    # Linear interpolation can cancel under opposite-signed adjacent values.
    ordered = sorted(values)
    k = (len(ordered) - 1) // 10
    pscale = max(abs(ordered[k]), abs(ordered[k + 1]))
    _number(published["p10"], target["p10"], f"{label}.p10", pscale)
    _probability(published["p_two_sided"], target["p_two_sided"], f"{label}.p_two_sided")
    interval = published["ci95"]
    if target["ci95"] is None:
        require(interval is None, f"{label}: constant sample cannot have t interval")
    else:
        require(
            type(interval) is list and len(interval) == 2 and interval[0] <= interval[1],
            f"{label}: invalid interval",
        )
        scale = max(map(abs, target["ci95"]))
        for i in (0, 1):
            _number(interval[i], target["ci95"][i], f"{label}.ci95[{i}]", scale, inference=True)
    return target["p_two_sided"]


def _summary(case, rows, published, seeds, name):
    key = f"{name}.{case}"
    sample = published["seeds"]
    require(
        type(sample) is list
        and all(type(v) is int for v in sample)
        and sorted(sample) == sorted(seeds),
        f"{key}: inconsistent seed roster",
    )
    n, unit = STUDIES[name]
    require(
        type(published["n"]) is int and (published["n"], published["unit"]) == (n, unit),
        f"{key}: population or unit",
    )
    require(
        type(published["violations"]) is int and published["violations"] == 0,
        f"{key}: reported constraint violations",
    )
    for method in METHODS:
        mean = math.fsum(row[method] for row in rows) / len(rows)
        _number(published["means"][method]["score"], mean, f"{key}.{method}.mean")
    p_values = {}
    for method in ("baseline", "reference"):
        changes = [r["candidate"] - r[method] for r in rows]
        p_values[method] = _check_paired(changes, published["paired"][method], f"{key}.{method}")
    return p_values["reference"]


def _timings(name, observations, published):
    for field in TIMING:
        sample = sorted(row[field] for row in observations)
        size = len(sample)
        total = math.fsum(sample)
        estimates = {
            "median": (sample[size // 2 - 1] + sample[size // 2]) / 2,
            "mean": total / size,
            "max": sample[-1],
        }
        for key, expected in estimates.items():
            _number(published[field][key], expected, f"{name}.{field}.{key}")
        if field != "peak_mib":
            # Positive floats summed in the writer's order incur O(n) ulps.
            actual = published[field]["sum"]
            require(
                type(actual) in (int, float)
                and math.isfinite(actual)
                and abs(actual - total) <= size * math.ulp(total),
                f"{name}.{field}.sum",
            )


def verify_folder(folder, *, root=None):
    root = ROOT if root is None else root
    directory = Path(folder)
    plan = _plan(directory, Path(root))
    versions = _check_freeze(directory, Path(root))
    rows = _rows(directory, plan, versions)
    document = _parse((directory / "summary.json").read_bytes())
    release = document["studies"]
    require(set(release) == set(STUDIES), "Wrong summary roster")
    packaged = "version" in document
    if packaged:
        require(type(document["version"]) is int and document["version"] == 1, "Summary version")
        require(document["disclaimer"] == NOTICE, "Disclaimer mismatch")
    if packaged or "rows" in document:
        require(type(document["rows"]) is int and document["rows"] == len(rows), "Summary rows")
    if packaged or "paired_sha256" in document:
        require(
            document["paired_sha256"] == _hash((directory / "paired.csv").read_bytes()),
            "CSV digest",
        )
    primary, matching = {}, {}
    for name, seeds in plan.items():
        report = release[name]
        if packaged or "code_hash" in report:
            require(report["code_hash"] == versions[name], f"{name}: summary code hash")
        if packaged or "timing" in report:
            _timings(name, [rows[name, c, s] for s in seeds for c in SCENARIOS], report["timing"])
        require(set(report["summary"]) == set(SCENARIOS), f"{name}: scenario roster")
        for scenario in SCENARIOS:
            observations = [rows[name, scenario, s] for s in seeds]
            p = _summary(scenario, observations, report["summary"][scenario], seeds, name)
            if scenario == "base":
                primary[name] = p
        differences = []
        identical = 0
        for s in seeds:
            start, end = (rows[name, label, s] for label in SCENARIOS)
            differences.append(end["delta"] - start["delta"])
            identical += start["input_hash"] == end["input_hash"]
        matching[name] = identical
        # Only the four precommitted studies have identical information across shifts.
        expected = 0 if name in {"coordination", "queueing"} else len(seeds)
        require(identical == expected, f"{name}: unexpected scenario input relationship")
        _check_paired(differences, report["shift_effect"], f"{name}.shift_effect")
    adjusted = holm(primary)
    for name in STUDIES:
        _probability(release[name]["holm_p"], adjusted[name], f"{name}.holm_p")
    return dict(
        disclaimer=NOTICE,
        verified=True,
        checked_versioned_metadata=packaged,
        checked_replacement=(Path(root) / "studies/plan-v2.sha256").is_file(),
        studies=len(STUDIES),
        rows=len(rows),
        seed_clusters=len(rows) // 2,
        same_inputs=matching,
        base_holm=adjusted,
        constant_primary=[k for k, p in primary.items() if p is None],
        scope="paired.csv + confirmation-plan.json + frozen sources + summary.json",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = verify_folder(args.folder)
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        ArithmeticError,
        IndexError,
        csv.Error,
    ) as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, error=str(exc))))
        return 1
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
