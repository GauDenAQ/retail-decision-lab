"""Independent read-only review of the stored frontier, not another sweep."""

import csv
import io
import json
from math import isclose

from . import BASE, LIMIT, METHODS, NOTICE, SEEDS, TOL, UNIT
from .artifacts import digest, evidence, lf, sources
from .assess import HERE, ROOT

INITIAL = "361108f247ea35773c1aabc3f8f1fdebd0cff435655de1b377c5cbd9ac094736"
CHECKED = "0565b42f4a2ab06bc1cbe08661d2850dbaac9a97aab598eab43a1c25241dcc04"


def test_notice_change_does_not_alter_a_single_data_cell():
    original = lf(HERE / "first-export.json")
    assert digest(original) == INITIAL
    initial = json.loads(original)
    bundle = evidence(HERE, sources(), False)
    assert digest(bundle["manifest.json"]) == CHECKED
    current = json.loads(bundle["manifest.json"])
    assert initial["inputs"] == current["inputs"]
    assert [
        k
        for k, v in initial["implementation"].items()
        if v != current["implementation"][k]
    ] == ["artifacts.py"]
    assert digest(bundle["report.json"]) == initial["outputs"]["report.json"]
    stripped = []
    for i, line in enumerate(bundle["frontier.csv"].splitlines()):
        numeric, note = line.rsplit(b",", 1)
        assert note == (NOTICE.encode("utf-8") if i else b"notice")
        stripped.append(numeric + b"\n")
    assert digest(b"".join(stripped)) == initial["outputs"]["frontier.csv"]


def test_full_mean_table_consistent_with_protocol():
    rows = list(csv.DictReader(io.StringIO(lf(HERE / "frontier.csv").decode("utf-8"))))
    assert len(rows) == LIMIT + 1
    for b, row in enumerate(rows):
        assert int(row["budget_vnd"]) == b * UNIT
        assert int(row["future_T_among_best"]) <= len(SEEDS)
        for method in METHODS:
            contacts = float(row[method + "_contacts"])
            cheap = float(row[method + "_cheap"])
            cost = float(row[method + "_spent"])
            assert 0 <= cheap <= contacts
            assert cost == UNIT * (cheap + 3 * (contacts - cheap)) <= b * UNIT
            assert (
                float(row[method + "_null"])
                == float(row[method + "_null_draw"])
                == -cost
            )
            assert float(row[method + "_future"]) <= float(row["upper_future"]) + TOL
            for model in ("R", "T"):
                assert float(row[method + "_by_" + model]) <= float(
                    row[model + "_forecast"]
                )
        if b:
            for col in ("upper_future", "upper_shock", "T_forecast", "R_forecast"):
                assert float(row[col]) >= float(rows[b - 1][col])
    assert rows[BASE]["future_T_among_best"] == "24"
    assert rows[BASE]["shock_none_beats_T"] == "32"
    assert rows[BASE]["future_ratio_beats_T"] == "4"
    assert rows[BASE]["future_R_beats_T"] == "7"
    assert rows[BASE]["future_T_beats_ratio"] == "20"
    assert rows[64]["shock_none_beats_T"] == "5"
    assert [
        int(row["budget_vnd"])
        for row in rows[1:]
        if float(row["R_future"]) > float(row["T_future"]) + TOL
    ] == [1128000]
    assert (
        sum(
            float(row["ratio_future"]) > float(row["T_future"]) + TOL
            for row in rows[1:]
        )
        == 33
    )
    assert (
        sum(
            max(float(row[name + "_future"]) for name in METHODS)
            <= float(row["T_future"]) + TOL
            for row in rows[1:]
        )
        == 1502
    )


def test_one_changed_contact_recomputed_from_static_example():
    result = json.loads(lf(HERE / "report.json"))
    row = result["witnesses"]["drop_T_future"]
    assert row["seed"] == 8801 and row["budget"] == BASE * UNIT
    assert row["changed_customers"] == 1 and row["first_changes"] == [[41030, 0, 1]]
    examples = ROOT / "docs/impact/examples"

    def selected(name):
        return next(
            r for r in json.loads(lf(examples / name))["rows"] if r["id"] == 41030
        )

    data, post = selected("8801.json"), selected("8801-outcomes.json")
    before, after = row["before"], row["after"]
    m = data["margin"]
    assert round(m * (data["T"][1] - data["T"][0]) - UNIT) == 1621
    assert after["forecast"] - before["forecast"] == 1621
    assert after["contacts"] == before["contacts"] + 1
    for name in ("future", "shock", "null"):
        p0, p1, _ = post[name]
        value = m * (p1 - p0) - UNIT
        assert isclose(after[name] - before[name], value, rel_tol=0, abs_tol=TOL)
        difference = int(post["u"] < p1) - int(post["u"] < p0)
        key = name + "_draw"
        assert isclose(
            after[key] - before[key], m * difference - UNIT, rel_tol=0, abs_tol=TOL
        )
