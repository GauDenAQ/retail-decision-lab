"""Synthetic fixtures only. No private or observed evaluation plan is read."""

from __future__ import annotations

import csv
from hashlib import sha256
from math import fsum
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pytest
from scipy.stats import ttest_1samp

from quality.paired import verify
from quality.paired.reference import holm, paired


def synthetic_pair(values):
    # Use a different algorithm for the independent test fixture.
    a = np.asarray(values, dtype=float)
    t = None if np.ptp(a) == 0 else ttest_1samp(a, 0)
    return dict(
        n=len(a),
        mean=fsum(a) / len(a),
        sd=float(a.std(ddof=1)),
        min=float(a.min()),
        max=float(a.max()),
        p10=float(np.percentile(a, 10)),
        median=float(np.median(a)),
        wins=int((a > 1e-8).sum()),
        losses=int((a < -1e-8).sum()),
        ties=int((np.abs(a) <= 1e-8).sum()),
        p_two_sided=float(t.pvalue) if t else None,
        ci95=[float(x) for x in t.confidence_interval()] if t else None,
    )


@pytest.mark.parametrize(
    "values",
    [
        [0.0, 0.0],
        [5.0, 5.0, 5.0],
        [1.0, -1.0],
        [1.0, 2.0],
        [-3.0, 8.0, 7.0, 2.0, 1.0],
        [-1e-8, 0.0, 1e-8, -2e-8, 2e-8],
        [1e8 + i / 16 for i in range(10)],
        [0.000000001, -1.0, 1.0],
        [0.2 + (i % 4) * 0.1 for i in range(100)],
    ],
)
def test_hand_and_reference_samples(values):
    expected = synthetic_pair(values)
    actual = paired(reversed(values))
    for key, v in expected.items():
        if v is None:
            assert actual[key] is None
        else:
            assert actual[key] == pytest.approx(v, rel=2e-9, abs=1e-15)
    verify._check_paired(values, expected, "fixture")


def test_degenerate_and_tied_family():
    assert holm(dict(a=0.03, b=0.001, c=0.01, d=0.01, e=None, f=0.92)) == {
        "b": 0.006,
        "a": 0.09,
        "c": 0.05,
        "d": 0.05,
        "e": None,
        "f": 1.0,
    }
    assert holm({"a": None}) == {"a": None}
    for values in ([1.0], [1.0, float("nan")], [True, 2]):
        with pytest.raises(ValueError):
            paired(values)


def write_json(path, value):
    path.write_text(json.dumps(value, allow_nan=False, sort_keys=True), encoding="utf8")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _mock(root):
    folder = root / "evidence"
    folder.mkdir()
    fake = {
        k: list(range(100_000_000 + 100 * i, 100_000_100 + 100 * i))
        for i, k in enumerate(verify.STUDIES)
    }
    write_json(folder / "confirmation-plan.json", fake)
    source = {}
    shared = [
        "lab.py",
        "requirements.lock",
        "studies/__init__.py",
        "studies/CONTRACT.md",
        "projects/demo.py",
        "src/retail_lab/demo.py",
        "configs/mock.json",
        "extensions/mock.py",
    ]
    for name in shared:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"demo\r\n")
        source[name] = sha256(b"demo\n").hexdigest()
    plan = sha256((folder / "confirmation-plan.json").read_bytes()).hexdigest().encode()
    (root / "studies/plan.sha256").write_bytes(plan)
    source["studies/plan.sha256"] = sha256(plan).hexdigest()
    frozen, exported, records = {}, {}, []
    for index, (study, (n, unit)) in enumerate(verify.STUDIES.items()):
        paths = source.copy()
        area = root / "studies" / study
        area.mkdir()
        for filename in ("PROTOCOL.md", "api.py"):
            (area / filename).write_bytes(study.encode())
            paths[f"studies/{study}/{filename}"] = sha256(study.encode()).hexdigest()
        version = sha256(
            json.dumps(paths, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()
        frozen[study] = dict(code_hash=version, sources=paths)
        summary, changes = {}, {}
        for scenario in ("base", "shift"):
            scores = {tag: [] for tag in verify.METHODS}
            for j, seed in enumerate(fake[study]):
                # Discrete scores keep direction and pairing sensitive to a single changed seed.
                primary = 2.0 if index == 0 else float((j * 3) % 13 - 6) + (index - 3) / 4
                shift = (j % 5) - 2 if scenario == "shift" else 0
                ref = j % 17 + 5
                candidate = ref + primary + shift
                baseline = (j * 7) % 21
                marker = scenario if study in {"queueing", "coordination"} else "same"

                def digest(payload):
                    return sha256(f"{seed}-{payload}".encode()).hexdigest()

                record = dict(
                    study=study,
                    scenario=scenario,
                    seed=seed,
                    n=n,
                    baseline=baseline,
                    reference=ref,
                    candidate=candidate,
                    delta=candidate - ref,
                    input_hash=digest(marker + "input"),
                    record_hash=digest(scenario + "record"),
                    file_hash=digest(scenario + "file"),
                    code_hash=version,
                    solve_s=0.01,
                    audit_s=0.005,
                    peak_mib=25.0,
                )
                for key in scores:
                    scores[key].append(record[key])
                records.append(record)
            paired_results = {}
            for k in ("baseline", "reference"):
                delta = np.subtract(scores["candidate"], scores[k])
                paired_results[k] = synthetic_pair(delta)
                if k == "reference":
                    changes[scenario] = delta
            summary[scenario] = dict(
                n=n,
                unit=unit,
                seeds=fake[study],
                violations=0,
                paired=paired_results,
                means={k: {"score": float(np.mean(v))} for k, v in scores.items()},
            )
        exported[study] = dict(
            summary=summary, shift_effect=synthetic_pair(changes["shift"] - changes["base"])
        )

    pvals = [
        (v["summary"]["base"]["paired"]["reference"]["p_two_sided"], k) for k, v in exported.items()
    ]
    largest = 0.0
    for i, (p, key) in enumerate(
        sorted(pvals, key=lambda pair: pair[0] if pair[0] is not None else 1.0)
    ):
        if p is not None:
            largest = max(largest, p * (len(pvals) - i))
        exported[key]["holm_p"] = min(1.0, largest) if p is not None else None
    write_json(folder / "summary.json", {"studies": exported})
    write_json(folder / "freeze.json", frozen)
    write_csv(folder / "paired.csv", records[::-1])
    return folder, records


@pytest.fixture
def example(monkeypatch):
    storage = Path(__file__).resolve().parents[1] / "quality/paired"
    with TemporaryDirectory(dir=storage) as tmp:
        monkeypatch.setattr(verify, "ROOT", Path(tmp))
        yield _mock(Path(tmp))


def test_roundtrip_permuted_and_cli(example, capsys):
    folder, records = example
    assert verify.main(["--folder", str(folder)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["verified"] and report["rows"] == 1200 and report["seed_clusters"] == 600
    assert report["constant_primary"] == ["capital"]
    assert report["same_inputs"]["coordination"] == 0
    assert report["same_inputs"]["capital"] == 100
    write_csv(folder / "paired.csv", records[1:])
    assert verify.main(["--folder", str(folder)]) == 1
    assert not json.loads(capsys.readouterr().out)["verified"]


@pytest.mark.parametrize(
    "field,new",
    [
        ("delta", 0.4),
        ("candidate", "inf"),
        ("input_hash", "0" * 64),
        ("code_hash", "1" * 64),
        ("n", 0),
        ("solve_s", -0.1),
        ("study", "wrong"),
        ("seed", 100_000_001),
        ("scenario", "shift"),
    ],
)
def test_reject_malformed_row(example, field, new):
    folder, records = example
    records[0][field] = new
    write_csv(folder / "paired.csv", records)
    with pytest.raises(ValueError):
        verify.verify_folder(folder)


def test_wrong_seed_pair_with_unchanged_marginals(example):
    folder, records = example
    left, right = records[300], records[301]
    for field in ("baseline", "reference", "candidate", "delta"):
        left[field], right[field] = right[field], left[field]
    write_csv(folder / "paired.csv", records)
    with pytest.raises(ValueError, match="shift_effect"):
        verify.verify_folder(folder)


@pytest.mark.parametrize(
    "key,value",
    [
        ("mean", 10),
        ("sd", -1),
        ("ci95", [1, 2]),
        ("median", 8),
        ("p10", -4),
        ("p_two_sided", 0.0),
        ("wins", True),
        ("losses", -5),
        ("n", 200),
        ("ties", 25),
    ],
)
def test_reject_changed_statistics(example, key, value):
    folder, _ = example
    path = folder / "summary.json"
    content = json.loads(path.read_bytes())
    content["studies"]["portfolio"]["summary"]["base"]["paired"]["reference"][key] = value
    write_json(path, content)
    with pytest.raises(ValueError, match=key):
        verify.verify_folder(folder)


def test_reject_changed_holm(example):
    folder, _ = example
    path = folder / "summary.json"
    content = json.loads(path.read_bytes())
    content["studies"]["portfolio"]["holm_p"] = 0.015
    write_json(path, content)
    with pytest.raises(ValueError, match="holm_p"):
        verify.verify_folder(folder)


def test_detect_cross_study_seed_reuse_even_with_altered_commitment(example):
    folder, _ = example
    path = folder / "confirmation-plan.json"
    plan = json.loads(path.read_bytes())
    plan["retention"][0] = plan["capital"][10]
    write_json(path, plan)
    with pytest.raises(ValueError, match="commitment"):
        verify.verify_folder(folder)
    (verify.ROOT / "studies/plan.sha256").write_text(sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="overlapping"):
        verify.verify_folder(folder)


def test_changed_source_and_repeated_record(example):
    folder, records = example
    records[1]["record_hash"] = records[0]["record_hash"]
    write_csv(folder / "paired.csv", records)
    with pytest.raises(ValueError, match="reused record"):
        verify.verify_folder(folder)
    (verify.ROOT / "studies/capital/api.py").write_text("changed")
    with pytest.raises(ValueError, match="shared code"):
        verify.verify_folder(folder)


def test_command_on_isolated_synthetic_repository(example):
    folder, records = example
    target = verify.ROOT / "quality/paired"
    target.mkdir(parents=True)
    for path in Path(verify.__file__).parent.glob("*.py"):
        (target / path.name).write_bytes(path.read_bytes())
    command = [sys.executable, "-B", "-m", "quality.paired.verify", "--folder", "evidence"]
    if sys.flags.isolated:
        # The embedded runtime intentionally ignores the subprocess working directory.
        # Pin module resolution to the temporary copy and assert its provenance.
        command = [sys.executable, "-B", "-c", (
            "import runpy, sys, pathlib, importlib.util; "
            "root=pathlib.Path.cwd(); sys.path.insert(0,str(root)); "
            "spec=importlib.util.find_spec('quality.paired.verify'); "
            "assert pathlib.Path(spec.origin).resolve()==root/'quality/paired/verify.py'; "
            "runpy.run_module('quality.paired.verify',run_name='__main__')"
        ), "--folder", "evidence"]

    def invoke():
        result = subprocess.run(command, cwd=folder.parent, capture_output=True, timeout=30)
        return result.returncode, json.loads(result.stdout)["verified"]

    assert invoke() == (0, True)
    write_csv(folder / "paired.csv", records[:-1])
    assert invoke() == (1, False)


def test_very_small_probability_cannot_be_rounded_to_zero():
    changes = [1.0 + (j % 3) / 10 for j in range(100)]
    stats = synthetic_pair(changes)
    assert 0 < stats["p_two_sided"] < 1e-80
    verify._check_paired(changes, stats, "tail")
    with pytest.raises(ValueError, match="p_two_sided"):
        verify._check_paired(changes, {**stats, "p_two_sided": 0}, "tail")


@pytest.mark.parametrize("bad", ["digest", "code hash", "median", "sum", "rows"])
def test_versioned_publication_metadata(example, bad):
    folder, records = example
    path = folder / "summary.json"
    doc = json.loads(path.read_bytes())
    table = (folder / "paired.csv").read_bytes().replace(b"\r\n", b"\n")
    doc.update(
        version=1,
        disclaimer=verify.NOTICE,
        rows=len(records),
        paired_sha256=sha256(table).hexdigest(),
    )
    versions = json.loads((folder / "freeze.json").read_bytes())
    for name, report in doc["studies"].items():
        report["code_hash"] = versions[name]["code_hash"]
        report["timing"] = {
            "solve_s": dict(mean=0.01, median=0.01, max=0.01, sum=sum([0.01] * 200)),
            "audit_s": dict(mean=0.005, median=0.005, max=0.005, sum=1),
            "peak_mib": dict(mean=25, median=25, max=25),
        }
    write_json(path, doc)
    assert verify.verify_folder(folder)["checked_versioned_metadata"]
    if bad == "digest":
        doc["paired_sha256"] = "9" * 64
    elif bad == "code hash":
        doc["studies"]["portfolio"]["code_hash"] = "9" * 64
    elif bad == "rows":
        doc["rows"] -= 1
    else:
        doc["studies"]["inventory"]["timing"]["solve_s"][bad] += 0.3
    write_json(path, doc)
    with pytest.raises(ValueError, match=bad):
        verify.verify_folder(folder)


def _replacement(folder):
    path = folder / "confirmation-plan.json"
    previous = folder / "round1"
    previous.mkdir()
    (previous / path.name).write_bytes(path.read_bytes())
    plan = json.loads(path.read_bytes())
    before = plan["coordination"]
    after = list(range(200_000_000, 200_000_100))
    plan["coordination"] = after
    write_json(path, plan)
    second = verify.ROOT / "studies/plan-v2.sha256"
    second.write_text(sha256(path.read_bytes()).hexdigest())
    return dict(zip(before, after)), second


def test_replacement_keeps_first_commitment_in_frozen_sources(example):
    folder, records = example
    changes, _ = _replacement(folder)
    for record in records:
        if record["study"] == "coordination":
            record["seed"] = changes[record["seed"]]
    write_csv(folder / "paired.csv", records)
    summary = folder / "summary.json"
    doc = json.loads(summary.read_bytes())
    for r in doc["studies"]["coordination"]["summary"].values():
        r["seeds"] = [changes[s] for s in r["seeds"]]
    write_json(summary, doc)
    result = verify.verify_folder(folder)
    assert result["verified"] and result["checked_replacement"]


@pytest.mark.parametrize(
    "case",
    ["capital", "portfolio", "queueing", "retention", "inventory", "reuse", "v1", "v2", "absent"],
)
def test_reject_changed_replacement_plan(example, case):
    folder, _ = example
    changes, second = _replacement(folder)
    path = folder / "confirmation-plan.json"
    plan = json.loads(path.read_bytes())
    match = "commitment"
    if case == "absent":
        second.unlink()
    elif case == "v1":
        (folder / "round1" / path.name).write_bytes(path.read_bytes())
    elif case == "v2":
        second.write_text("0" * 64)
    else:
        if case == "reuse":
            plan["coordination"][3] = next(iter(changes))
            match = "overlaps original"
        else:
            plan[case].reverse()
            match = "ordering"
        write_json(path, plan)
        second.write_text(sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match=match):
        verify.verify_folder(folder)
