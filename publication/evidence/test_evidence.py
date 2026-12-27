"""Negative controls use in-memory copies. No release ZIP or solver invocation required."""

import io
import json
from pathlib import Path
import re
from types import SimpleNamespace

import pytest

from . import __main__ as cli
from . import archive, checks, ledger


@pytest.fixture(scope="module")
def index():
    return ledger.build()


def test_counts_and_checked_derivatives(index):
    for name, expected in cli.documents(index).items():
        assert (checks.HERE / name).read_text(encoding="utf-8") == expected
    assert [p["project"] for p in index["projects"]] == list(checks.IDS)
    assert index["summary"] == {
        "projects": 16, "pairs": 100, "decisions": 335, "violations": 0,
        "positive": 11, "zero": 2, "negative": 3, "scalar_checks": 85,
        "sample_decisions": 53, "sample_tests": 144,
        "outcomes": {"BETTER": 6, "MIXED": 6, "WORSE": 2, "NO_GAIN": 2},
    }
    assert index["notice"] == checks.NOTICE
    assert sum(p["level"] == "S+R" for p in index["projects"]) == 3
    for p in index["projects"]:
        assert p["sample"]["seed"] not in p["seeds"]
        assert p["sample"]["n"] < p["n"]
        assert p["wins"] + p["ties"] + p["losses"] == p["pairs"]
        for r in p["runs"]:
            assert r["delta"] == r["scores"]["solve"] - r["scores"][p["comparator"]]
            assert r["delta_baseline"] == r["scores"]["solve"] - r["scores"]["baseline"]


def test_all_relative_links_resolve(index):
    markdown = cli.documents(index)["README.md"]
    links = re.findall(r"\]\(([^)]+)\)", markdown)
    assert len(links) > 80
    for link in links:
        path = (checks.HERE / link).resolve()
        assert path.is_relative_to(checks.ROOT) and path.is_file()


def test_counterexamples(index):
    projects = {p["project"]: p for p in index["projects"]}
    assert sum(r["excess_capital"] > 0 for r in projects["P04"]["runs"]) == 6
    assert projects["P04"]["violations"] == 0
    assert projects["P13"]["delta_pct"] is None
    assert projects["P13"]["baseline"] < projects["P13"]["solve"] < projects["P13"]["comparator_mean"] < 0
    assert projects["P16"]["wins"] == 5 and projects["P16"]["ci95"][0] < 0
    assert projects["P09"]["delta"] < 0 < projects["P09"]["delta_baseline"]
    assert projects["P11"]["n"] == 10000 and "5.000" in projects["P11"]["warning"]


def test_fixed_comparator_not_best_in_each_trial():
    runs = [dict(scores=dict(solve=2, baseline=0, second=6)),
            dict(scores=dict(solve=3, baseline=5, second=0))]
    _, stats, best, outcome = ledger.comparison(runs)
    assert best == "second" and stats[best]["mean"] == -.5
    assert outcome == "MIXED"


def test_wins_against_top_only_do_not_prove_better():
    # The second comparator loses in mean but wins one individual scenario.
    runs = [dict(scores=dict(solve=2, baseline=1, other=3)),
            dict(scores=dict(solve=3, baseline=2, other=-1))]
    _, stats, best, outcome = ledger.comparison(runs)
    assert best == "baseline" and stats[best]["wins"] == 2
    assert outcome == "MIXED"


def test_student_interval_and_small_ties():
    result = ledger.paired([1, 2, 3, 4, 5])
    assert result["mean"] == 3 and result["sd"] == pytest.approx(2.5 ** .5)
    assert result["ci95"] == pytest.approx([1.0367568385, 4.9632431615])
    assert ledger.paired([1e-8, -1e-8, 0])["ties"] == 3
    assert ledger.paired([0, 0])["ci95"] == [0, 0]


@pytest.mark.parametrize("field,bad", [
    ("comparator", "baseline"), ("n", "1000"), ("seeds", "3127 3127"),
    ("delta", "0"), ("delta_pct", "2"), ("lower", "-99"), ("upper", "99"),
    ("outcome", "WORSE"), ("losses", "1"), ("validation", "PENDING"),
    ("solver", "OPTIMAL"), ("violations", "1"), ("review", "reports/reviews/P02/review.json"),
])
def test_forged_summary(field, bad):
    row = checks.reports()["P01"]
    row[field] = bad
    group = checks.read(checks.CORE)["projects"]["P01"]
    with pytest.raises(ValueError, match="P01"):
        ledger.project("P01", row, group)


@pytest.mark.parametrize("kind", ["missing", "duplicate", "reorder", "altered_score",
                                  "missing_plan", "pending", "bool_violations", "altered_aux_ci"])
def test_corrupt_run(kind):
    row = checks.reports()["P02"]
    group = checks.read(checks.CORE)["projects"]["P02"]
    rows = group["runs"]
    if kind == "missing":
        rows.pop()
    elif kind == "duplicate":
        rows[1] = rows[0]
    elif kind == "reorder":
        rows.reverse()
    elif kind == "altered_score":
        rows[0]["scores"]["solve"] = 0
    elif kind == "missing_plan":
        rows[0]["decision_hashes"].pop("solve")
    elif kind == "pending":
        group["state"] = "PENDING"
    elif kind == "bool_violations":
        rows[0]["violations"] = False
    else:
        group["paired"]["separate"]["ci95"][1] += 2
    with pytest.raises(ValueError, match="P02"):
        ledger.project("P02", row, group)


@pytest.mark.parametrize("field", ["config_hash", "metrics_hash", "validator_hash", "test_report_hash"])
def test_extended_fingerprint(field):
    group = checks.read("reports/extended/P13.json")
    group["runs"][0]["meta"][field] = "0" * 64
    with pytest.raises(ValueError, match=field):
        ledger.project("P13", checks.reports()["P13"], group)


def test_extended_appendix_cannot_disagree(monkeypatch):
    original = Path.read_text

    def bad(self, *a, **kw):
        value = original(self, *a, **kw)
        if self == checks.ROOT / checks.EXTENDED:
            return value.replace("buffered", "baseline")
        return value

    monkeypatch.setattr(Path, "read_text", bad)
    with pytest.raises(ValueError, match="P13"):
        checks.reports()


def test_smoke_uses_decision_not_just_stored_status(monkeypatch):
    original = checks.read

    def bad(path):
        result = original(path)
        if Path(path).name == "solve.json":
            result["objective"] += 10000
        return result

    monkeypatch.setattr(checks, "read", bad)
    pid = "P01"
    with pytest.raises(ValueError, match="P01.smoke.solve"):
        checks.smoke(pid, "reports/reviews/P01/review.json", ["baseline", "greedy", "solve"],
                     checks.source_hashes(pid))


def test_repeated_runs_must_be_distinct(index):
    document = checks.read(checks.REPEAT)
    first = document["projects"][0]
    first["repeated"] = first["original"]
    with pytest.raises(ValueError, match="repeated"):
        ledger.repeats(index["projects"], document)


@pytest.mark.parametrize("kind", ["duplicate", "missing", "relabel", "altered"])
def test_cashbook_joins_all_85_keys(index, kind):
    doc = checks.read(checks.SCORES)
    entries = doc["checks"]
    if kind == "duplicate":
        entries[-1] = entries[0]
    elif kind == "missing":
        entries.pop(0)
    elif kind == "relabel":
        entries[-1]["policy"] = "not_a_policy"
    else:
        entries[0]["recomputed"] += 1
    with pytest.raises(ValueError):
        ledger.reconcile(index["projects"], doc)


@pytest.mark.parametrize("value", ['{"x":1,"x":2}', 'NaN', '-Infinity'])
def test_invalid_source(value):
    with pytest.raises(ValueError):
        checks.parse(value)


def test_missing_zip_does_not_claim_rescoring(index, monkeypatch, capsys):
    monkeypatch.setattr(cli, "build", lambda: index)
    assert cli.main(["--check"]) == 0
    assert json.loads(capsys.readouterr().out)["archive"] == "SKIPPED"
    assert cli.main(["--check", "--archive", str(checks.HERE / "README.md")]) == 1
    with pytest.raises(SystemExit):
        cli.main(["--check", "--regenerate"])


def test_digest_precedes_zip_parser(monkeypatch, index):
    payload = b"x" * 20
    fake = SimpleNamespace(is_file=lambda: True, stat=lambda: SimpleNamespace(st_size=20),
                           open=lambda mode: io.BytesIO(payload))
    monkeypatch.setitem(archive.ARCHIVE, "bytes", len(payload))
    monkeypatch.setattr(archive, "ZipFile", lambda *a: pytest.fail("untrusted archive opened"))
    with pytest.raises(ValueError, match="sha256"):
        archive.verify(fake, index)


@pytest.mark.parametrize("kind", ["duplicate", "outside", "symlink", "oversize", "missing"])
def test_inventory_rejects_wrong_members(index, kind):
    records = []
    for p in index["projects"]:
        prefix = f"runs/{p['run']}/"
        files = [prefix + "series.json"]
        for r in p["runs"]:
            base = f"{prefix}{r['seed']}/{p['project']}/"
            files.extend(base + k for k in archive.FIXED)
            files.extend(f"{base}{k}.json" for k in r["scores"])
        records.extend(SimpleNamespace(filename=path, external_attr=0o100644 << 16, file_size=195000,
                                       compress_type=8, flag_bits=0) for path in files)
    records[0].file_size += archive.ARCHIVE["unpacked_bytes"] - sum(a.file_size for a in records)
    stub = SimpleNamespace(comment=b"", infolist=lambda: records)
    archive.inventory(stub, index["projects"])
    if kind == "duplicate":
        records[-1] = records[0]
    elif kind == "outside":
        records[-1].filename = "../foreign.json"
    elif kind == "symlink":
        records[-1].external_attr = 0o120644 << 16
    elif kind == "oversize":
        records[-1].file_size += 17 * 2**20
    else:
        records.pop()
    with pytest.raises(ValueError, match="ZIP"):
        archive.inventory(stub, index["projects"])
