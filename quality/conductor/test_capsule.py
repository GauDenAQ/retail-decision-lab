"""Controlled changes to capsules and clusters. No production study is invoked."""

import gzip
import json

import pytest

from workbench import pilots as p


@pytest.mark.parametrize("study", p.ROSTER)
def test_cluster_specific_pairing_rules(lab, study):
    cohort = lab.fake[study]
    records = [cohort.run(4601, case) for case in p.SCENARIOS]
    p.paired_inputs(study, records)
    with pytest.raises(ValueError):
        p.paired_inputs(study, records[::-1])
    with pytest.raises(ValueError):
        p.paired_inputs(study, records[:-1])
    with pytest.raises(ValueError):
        p.paired_inputs(study, [*records[:2], cohort.run(4602, "reversal")])
    if study == "shifts":
        records[1]["world_hash"] = "0" * 64
    elif study == "refill":
        records[1]["methods"]["baseline"]["initial_hash"] = "0" * 64
    else:
        records[1]["decisions"]["reference"] = [2, 3]
    with pytest.raises(ValueError):
        p.paired_inputs(study, records)


def test_equal_but_missing_initial_schedule(lab):
    cases = [lab.fake["refill"].run(4601, s) for s in p.SCENARIOS]
    for case in cases:
        case["methods"]["candidate"]["initial_hash"] = ""
    with pytest.raises(ValueError):
        p.paired_inputs("refill", cases)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("n", 8),
        ("unit", "other"),
        ("input_hash", "0" * 64),
    ],
)
def test_cluster_dimension_alignment(lab, field, bad):
    cases = [lab.fake["pricing"].run(4601, s) for s in p.SCENARIOS]
    cases[1][field] = bad
    with pytest.raises(ValueError):
        p.paired_inputs("pricing", cases)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("violations", False),
        ("violations", 1),
        ("score", True),
        ("score", float("inf")),
        ("score", float("nan")),
        ("status", "TIME_LIMIT_FEASIBLE"),
    ],
)
def test_strict_method_fields(lab, field, bad):
    record = lab.fake["pricing"].run(4601, "base")
    record["methods"]["candidate"][field] = bad
    with pytest.raises(ValueError):
        p.validate("pricing", record, 4601, "base")


def test_auditor_cannot_modify_decision(lab, monkeypatch):
    def bad(record):
        record["decisions"]["reference"] = [3, 4]
        return []

    monkeypatch.setattr(lab.fake["pricing"], "audit", bad)
    with pytest.raises(ValueError):
        p.produce("pricing", 4601, "base")


@pytest.fixture
def capsule(lab):
    lock = lab.frozen["code_hash"]
    name = "pricing"
    folder = lab.loc(name, 4601)
    p.step(lab.source / name, name, 4601, "base", lock)
    blob = (folder / "record.json.gz").read_bytes()
    meta = p.read(folder / "manifest.json")
    return (name, 4601, "base", lock), blob, meta


@pytest.mark.parametrize(
    "field,bad",
    [
        ("seed", 4601.0),
        ("scenario", "reversal"),
        ("study", "reserves"),
        ("status", "INCOMPLETE"),
        ("code_hash", "0" * 64),
        ("extra_field", "unexpected"),
        ("created", "2026-12-27T00:00:00"),
        ("created", "2026-12-27T00:00:00+07:00"),
        ("sha256", "1" * 64),
        ("compressed_sha256", "2" * 64),
        ("disclaimer", ""),
    ],
)
def test_wrong_capsule_metadata(capsule, field, bad):
    keys, blob, meta = capsule
    meta[field] = bad
    with pytest.raises(ValueError):
        p.recall(*keys, blob, p.canonical(meta) + b"\n", resolve=True)


@pytest.mark.parametrize(
    "field,bad", [("extra", 0.0), ("audit_s", -1.0), ("solve_s", False), ("peak_mib", "2.3")]
)
def test_wrong_capsule_timing(capsule, field, bad):
    keys, blob, meta = capsule
    meta["timing"][field] = bad
    with pytest.raises(ValueError):
        p.recall(*keys, blob, p.canonical(meta) + b"\n")


def test_duplicate_key_in_manifest(capsule):
    keys, blob, meta = capsule
    modified = b'{"seed":4602,' + p.canonical(meta)[1:] + b"\n"
    with pytest.raises(ValueError):
        p.recall(*keys, blob, modified)


@pytest.mark.parametrize("variant", ["seed", "wrong-format", "oversize", "duplicate"])
def test_bad_json_with_updated_checksums(capsule, variant):
    keys, blob, meta = capsule
    source = gzip.decompress(blob)
    if variant == "seed":
        source = p.canonical(dict(json.loads(source), seed=4602))
    elif variant == "wrong-format":
        source += b" "
    elif variant == "oversize":
        source += b" " * (8 * 1024**2)
    else:
        source = b'{"seed":4602,' + source[1:]
    data = gzip.compress(source, mtime=0)
    meta.update(compressed_sha256=p.digest(data), sha256=p.digest(source))
    with pytest.raises(ValueError):
        p.recall(*keys, data, p.canonical(meta) + b"\n", resolve=False)
