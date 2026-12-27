"""Independent fixtures generated in memory. No project data or plans are read."""

from copy import deepcopy
import csv
from hashlib import sha256
from io import StringIO
import json
from math import fsum, tan, pi
from pathlib import Path
from statistics import fmean, median, stdev
from tempfile import TemporaryDirectory
import subprocess
import sys

import numpy as np
import pytest
from scipy.stats import t

from . import verify
from .reference import paired, holm, contrasts, tail, critical


def oracle(values):
    x = list(values)
    n = len(x)
    sd = stdev(x)
    center = fmean(x)
    width = float(t.ppf(0.975, n - 1) * sd / n**0.5)
    return dict(
        n=n,
        mean=center,
        sd=sd,
        median=median(x),
        p10=float(np.quantile(x, 0.1)),
        min=min(x),
        max=max(x),
        wins=sum(v > 1e-8 for v in x),
        ties=sum(abs(v) <= 1e-8 for v in x),
        losses=sum(v < -1e-8 for v in x),
        ci95=None if sd == 0 else [center - width, center + width],
        p_two_sided=None if sd == 0 else float(2 * t.sf(abs(center * n**0.5 / sd), n - 1)),
    )


def encode(rows):
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        ("study", "seed", "scenario", "method", "role", "score", "violations", "sha256")
    )
    writer.writerows(rows)
    return buf.getvalue().encode()


def document(item):
    return json.dumps(item, ensure_ascii=False, allow_nan=False).encode()


@pytest.fixture(scope="module")
def synth():
    rows = []
    groups = {}
    for i, (study, methods) in enumerate(verify.METHODS.items()):
        sample = []
        for j in range(100):
            seed = 600_000_000 + 100 * i + j
            group = {}
            for k, case in enumerate(("base", "shift", "reversal")):
                ref = (j * 13 + k * 31) % 59 - 24
                gain = (2, -2, 0)[k] if i == 0 else ((j * (3 + k) + 5 * k) % 19 - 9) / 4.0 + i / 8.0
                values = {m: float(ref + mi / 8.0 - k / 2.0) for mi, m in enumerate(methods)}
                values.update(reference=float(ref), candidate=ref + gain)
                if study == "deposits":
                    values["baseline"] = 0.0
                if study == "refill":
                    values = {m: v - 100 for m, v in values.items()}
                digest = sha256(f"synthetic-{study}-{j}-{k}".encode()).hexdigest()
                for method, score in values.items():
                    role = method if method in ("candidate", "reference") else "alternative"
                    rows.append([study, seed, case, method, role, score, 0, digest])
                group[case] = values
            sample.append(group)
        a = np.array([[r["candidate"] for r in group.values()] for group in sample])
        b = np.array([[r["reference"] for r in group.values()] for group in sample])
        scenarios = {}
        for k, case in enumerate(("base", "shift", "reversal")):
            values = [group[case] for group in sample]
            scenarios[case] = dict(
                means={m: fmean(v[m] for v in values) for m in methods},
                paired={
                    m: oracle([v["candidate"] - v[m] for v in values])
                    for m in methods
                    if m != "candidate"
                },
            )
        groups[study] = dict(
            scenarios=scenarios,
            primary=oracle((a - b).mean(axis=1).tolist()),
            worst=oracle((a.min(axis=1) - b.min(axis=1)).tolist()),
        )
    order = sorted(
        groups,
        key=lambda k: groups[k]["primary"]["p_two_sided"]
        if groups[k]["primary"]["p_two_sided"] is not None
        else 1,
    )
    largest = 0
    for j, name in enumerate(order):
        p = groups[name]["primary"]["p_two_sided"]
        if p is not None:
            largest = max(largest, min(1.0, (len(order) - j) * p))
        groups[name]["holm_p"] = largest if p is not None else None
    return rows, dict(disclaimer=verify.NOTICE, studies=groups, rows=len(rows))


@pytest.mark.parametrize("df", [1, 2, 9, 29, 99])
def test_reference_distribution(df):
    assert critical(df) == pytest.approx(t.ppf(0.975, df), rel=1e-10)
    for value in [0, 1e-10, 0.5, 1.55, 2.0, 3.0, 7.0, 20.0, 100.0, 1e3, 1e4]:
        p = tail(value, df)
        assert 0 <= p <= 1
        assert p == pytest.approx(2 * t.sf(value, df), rel=2e-10, abs=0)
        assert tail(-value, df) == p
    if df == 1:
        assert critical(1) == pytest.approx(tan(pi * 0.475), abs=1e-12)


def test_independent_closed_example():
    result = paired([5, -5, 2, -2])
    assert result["wins"] == result["losses"] == 2
    assert result["median"] == result["mean"] == 0.0
    assert result["p_two_sided"] == 1.0
    assert result["p10"] == -4.1
    assert result["sd"] == pytest.approx((58 / 3) ** 0.5)
    assert result["ci95"][0] == -result["ci95"][1]
    tied = paired([-1e-8, 1e-8, 0, -1.01e-8, 1.01e-8])
    assert (tied["wins"], tied["ties"], tied["losses"]) == (1, 3, 1)
    const = paired([0.1] * 100)
    assert const["ci95"] is None and const["p_two_sided"] is None


def test_worst_is_not_the_smallest_difference_or_a_grand_minimum():
    raw = {1: [(-10, 20), (50, -40), (0, 0)], 2: [(2, 1), (2, -3), (-8, 5)]}
    group = {
        i: {s: dict(candidate=x, reference=y) for s, (x, y) in zip(verify.CASES, v)}
        for i, v in raw.items()
    }
    average, worst = contrasts(group)
    assert average == [20, -7 / 3]
    assert worst == [30, -5]
    assert worst[0] != min(x - y for x, y in raw[1])


def test_holm_handles_ties_and_degenerate_study():
    assert holm(dict(a=None, b=0.01, c=0.01, d=0.015, e=0.8)) == dict(
        a=None, b=0.05, c=0.05, d=0.05, e=1.0
    )
    assert holm({"a": None, "b": None}) == {"a": None, "b": None}


@pytest.mark.parametrize("data", [[1], [1, float("nan")], [True, 1], [float("inf"), 3]])
def test_non_finite_and_insufficient_samples(data):
    with pytest.raises(ValueError):
        paired(data)


def test_nested_clusters_and_shuffled_csv(synth):
    rows, expected = synth
    table = encode(rows[::-1])
    doc = {**expected, "observations_sha256": sha256(table).hexdigest()}
    result = verify.verify_bytes(table, document(doc))
    assert result["verified"]
    assert result["seed_clusters"] == 500 and result["scenarios"] == 1500
    assert result["rows"] == 8700 and result["comparisons"] == 82
    assert result["studies"]["pricing"]["holm_p"] is None
    assert result == verify.verify_bytes(b"\r\n".join(table.split(b"\n")), document(doc))
    with pytest.raises(ValueError, match="checksum"):
        verify.verify_bytes(encode(rows), document(doc))


@pytest.mark.parametrize(
    "field,value",
    [
        (0, "retention"),
        (1, "-4"),
        (1, 4401),
        (1, "01"),
        (1, 600_000_100),
        (2, "unknown"),
        (3, "unlisted"),
        (4, "reference"),
        (5, "nan"),
        (5, "1e309"),
        (5, "1_000"),
        (6, "0.0"),
        (6, 1),
        (7, "broken"),
        (7, "0" * 64),
    ],
)
def test_invalid_row(synth, field, value):
    rows = synth[0].copy()
    rows[0] = rows[0].copy()
    rows[0][field] = value
    with pytest.raises(ValueError):
        verify.read_table(encode(rows))


@pytest.mark.parametrize(
    "what", ["lost_cluster", "lost_scenario", "lost_method", "reused_hash", "duplicate", "header"]
)
def test_wrong_composition(synth, what):
    rows = synth[0].copy()
    if what == "lost_cluster":
        rows = rows[15:]
    if what == "lost_scenario":
        rows = rows[5:]
    if what == "lost_method":
        rows = rows[1:]
    if what == "reused_hash":
        for j in range(5):
            rows[j] = [*rows[j][:-1], rows[5][-1]]
    if what == "duplicate":
        rows.append(rows[0])
    table = encode(rows)
    if what == "header":
        table = table.replace(b"violations", b"role", 1)
    with pytest.raises(ValueError):
        verify.read_table(table)


def test_wrong_assignment_preserves_per_scenario_means(synth):
    rows, doc = synth
    changed = deepcopy(rows)
    # Exchange one pair of candidate scores within a scenario. Marginal means are unchanged.
    changed[1506][5], changed[1524][5] = changed[1524][5], changed[1506][5]
    assert fsum(r[5] for r in changed) == fsum(r[5] for r in rows)
    with pytest.raises(ValueError, match="deposits.primary"):
        verify.verify_bytes(encode(changed), document(doc))


def test_wrong_matching_detected_only_by_worst(synth):
    rows, doc = synth
    changed = deepcopy(rows)
    # Every pricing shift has the same gain. Only the within-seed minima change.
    for j in range(5, 10):
        k = j + 16 * 15
        changed[j][5], changed[k][5] = changed[k][5], changed[j][5]
    with pytest.raises(ValueError, match="pricing.worst"):
        verify.verify_bytes(encode(changed), document(doc))


@pytest.mark.parametrize("extra", [b'"z":1,"z":2', b'"x":1e500', b'"x":NaN'])
def test_reject_malformed_summary(synth, extra):
    rows, doc = synth
    with pytest.raises(ValueError):
        verify.verify_bytes(encode(rows), b"{" + extra + b"," + document(doc)[1:])


def test_preserve_residual_in_contrasts():
    data = {
        1: {s: dict(candidate=x, reference=0.0) for s, x in zip(verify.CASES, [1e16, 1.0, -1e16])}
    }
    assert contrasts(data) == ([1 / 3], [-1e16])


@pytest.mark.parametrize(
    "field,value",
    [
        ("mean", 1.0),
        ("sd", 7),
        ("min", 3),
        ("max", 11),
        ("median", 1),
        ("p10", 9),
        ("wins", True),
        ("ties", 80),
        ("losses", 4.5),
        ("n", 300),
        ("ci95", [0, 1]),
        ("p_two_sided", 0.45),
    ],
)
def test_changed_primary(synth, field, value):
    rows, item = synth
    altered = deepcopy(item)
    altered["studies"]["pricing"]["primary"][field] = value
    with pytest.raises(ValueError, match="primary"):
        verify.verify_bytes(encode(rows), document(altered))


@pytest.mark.parametrize(
    "flaw",
    ["roster", "role", "alternative", "missing", "worst", "holm", "wrong_goal", "mean", "notice"],
)
def test_hidden_secondary_or_false_claim(synth, flaw):
    rows, item = synth
    bad = deepcopy(item)
    study = bad["studies"]["pricing"]
    if flaw == "roster":
        bad["studies"].pop("refill")
    if flaw == "role":
        study["scenarios"]["shift"]["paired"]["candidate"] = {}
    if flaw == "alternative":
        study["scenarios"]["base"]["paired"]["guard"]["p_two_sided"] = 1
    if flaw == "missing":
        study["scenarios"].pop("reversal")
    if flaw == "worst":
        study["worst"]["mean"] = -2
    if flaw == "holm":
        study["holm_p"] = 1
    if flaw == "wrong_goal":
        study["primary"] = study["scenarios"]["base"]["paired"]["reference"]
    if flaw == "mean":
        study["scenarios"]["base"]["means"]["worst"] = 25
    if flaw == "notice":
        bad["disclaimer"] = "missing"
    with pytest.raises(ValueError):
        verify.verify_bytes(encode(rows), document(bad))


def test_tiny_probability_stays_nonzero():
    values = [5.0 + i % 3 for i in range(100)]
    target = oracle(values)
    verify.check_stats(values, target, "small")
    assert 0 < target["p_two_sided"] < 1e-80
    with pytest.raises(ValueError, match="p_two_sided"):
        verify.check_stats(values, {**target, "p_two_sided": 0}, "small")


def test_cli_positive_and_negative(synth):
    with TemporaryDirectory(dir=Path(__file__).parent) as work:
        folder = Path(work)
        rows, doc = synth
        (folder / "observations.csv").write_bytes(encode(rows))
        (folder / "summary.json").write_bytes(document(doc))
        cmd = [sys.executable, "-B", "-m", "quality.adaptive.verify", "--folder", work]
        result = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        assert result.returncode == 0 and json.loads(result.stdout)["verified"]
        (folder / "observations.csv").write_bytes(encode(rows[1:]))
        result = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        assert result.returncode == 1 and not json.loads(result.stdout)["verified"]
