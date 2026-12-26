"""Checks on disk, including join cardinality, consent and labels that arrive late."""
from collections import Counter
import csv
from datetime import datetime, timedelta
from itertools import product
import json
import sys

import pytest

CUTOFF = datetime.fromisoformat("2026-09-30T23:59:00+07:00")
SCHEMA = {
    "generation": "as_of n seed version",
    "customers": "id household region segment income activity digital consent recent as_of",
    "households": "household members",
    "accounts": "id balance spend",
    "deposits": "id amount due",
    "credit": "id limit risk",
    "history": "id event_at observed_at spend arm response",
    "future": "id event_at observed_at spend arm response",
    "transactions": "id event_at observed_at monthly_spend",
    "interactions": "id event_at assigned",
    "campaigns": "event_at propensity horizon_days",
    "staff": "staff_id region skills minutes",
    "channels": "channel capacity unit_cost",
    "products": "product condition margin gift",
}


def read_exports(folder):
    tables = {}
    assert {p.stem for p in folder.glob("*.csv")} == set(SCHEMA)
    for name, fields in SCHEMA.items():
        with (folder / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            assert reader.fieldnames == fields.split()
            rows = list(reader)
        assert all(None not in r and None not in r.values() for r in rows)
        tables[name] = rows
    return tables


def keyed(rows, *fields):
    result = {tuple(r[k] for k in fields): r for r in rows}
    assert len(result) == len(rows), f"Duplicate key {fields}"
    return result


def check_exports(tables, n, seed):
    assert tables["generation"] == [
        dict(as_of=CUTOFF.isoformat(), n=str(n), seed=str(seed), version="1")
    ]
    people = tables["customers"]
    universe = {(str(i),) for i in range(n)}
    assert keyed(people, "id").keys() == universe
    accounts = keyed(tables["accounts"], "id")
    assert accounts.keys() == universe
    homes = keyed(tables["households"], "household")
    assert Counter(r["household"] for r in people) == {
        h: int(row["members"]) for (h,), row in homes.items()
    }
    for r in people:
        assert int(r["household"]) == int(r["id"]) // 2
        assert r["consent"] in ("True", "False") and r["as_of"] == CUTOFF.isoformat()
        assert 0 <= int(r["region"]) <= 3 and 0 <= int(r["recent"]) <= 3
        amount = float(r["income"]) + float(accounts[(r["id"],)]["balance"])
        assert int(r["segment"]) == sum(amount >= t for t in (25000, 65000))
    for name in ("credit", "deposits"):
        assert keyed(tables[name], "id").keys() <= universe
    for r in tables["deposits"]:
        assert float(r["amount"]) > 0.
        due = CUTOFF + timedelta(days=1 + int(r["id"]) % 30)
        assert r["due"] == due.date().isoformat()
    for r in tables["credit"]:
        assert float(r["limit"]) > 0. and 0. <= float(r["risk"]) <= 1.

    consent = {r["id"] for r in people if r["consent"] == "True"}
    campaign = keyed(tables["campaigns"], "event_at")
    dates = {(CUTOFF - timedelta(days=2 + j * 30)).isoformat() for j in range(12)} if consent else set()
    assert {event for (event,) in campaign} == dates
    assert all(int(r["horizon_days"]) == 30 and float(r["propensity"]) == .5 for r in campaign.values())
    expected = set(product(consent, dates))
    interactions = keyed(tables["interactions"], "id", "event_at")
    transactions = keyed(tables["transactions"], "id", "event_at")
    labels = keyed(tables["history"] + tables["future"], "id", "event_at")
    assert expected == labels.keys() == interactions.keys() == transactions.keys()
    for label in ("history", "future"):
        for r in tables[label]:
            key = r["id"], r["event_at"]
            event = datetime.fromisoformat(r["event_at"])
            available = datetime.fromisoformat(r["observed_at"])
            assert timedelta(days=30) <= available - event <= timedelta(days=36)
            assert (available <= CUTOFF) == (label == "history")
            assert r["response"] in ("0", "1")
            assert r["arm"] == interactions[key]["assigned"] and r["arm"] in ("0", "1")
            assert transactions[key]["observed_at"] == r["event_at"]
            assert transactions[key]["monthly_spend"] == r["spend"]
            assert not r["spend"] or float(r["spend"]) >= 0.
    roster = keyed(tables["staff"], "staff_id")
    assert roster.keys() == {(str(j),) for j in range(len(roster))}
    for row in roster.values():
        skills = row["skills"].split("|")
        assert set(skills) <= {"0", "1", "2"} and len(skills) == len(set(skills))
        assert 0 <= int(row["region"]) <= 3 and int(row["minutes"]) >= 0
    channels = keyed(tables["channels"], "channel")
    assert channels.keys() == {("0",), ("1",), ("2",)}
    for j, pct in enumerate((6, 15, 22)):
        assert int(channels[(str(j),)]["capacity"]) == n * pct // 100
        assert float(channels[(str(j),)]["unit_cost"]) == (5., .9, .15)[j]
    products = keyed(tables["products"], "product")
    assert products.keys() == {(str(j),) for j in range(6)}
    assert all(float(r["margin"]) > 0 and float(r["gift"]) >= 0 and r["condition"]
               for r in products.values())


@pytest.mark.parametrize("n", [0, 3, 81, 1000])
def test_relational_snapshot_and_mixed_maturity(tmp_path, n):
    from retail_lab.world import export_tables
    dest = tmp_path / "Dân số mô phỏng"
    export_tables(dest, n, 42)
    tables = read_exports(dest)
    check_exports(tables, n, 42)
    if n == 1000:
        # The penultimate cohort is 32 days old. Delay splits its labels across files.
        mixed = (CUTOFF - timedelta(days=32)).isoformat()
        latest = (CUTOFF - timedelta(days=2)).isoformat()
        assert all(any(r["event_at"] == mixed for r in tables[t]) for t in ("history", "future"))
        assert not any(r["event_at"] == latest for r in tables["history"])
        assert any(not r["spend"] for r in tables["history"])
        assert any(r["observed_at"] == CUTOFF.isoformat() for r in tables["history"])


@pytest.mark.parametrize("fault", ["duplicate", "withdrawn", "late", "orphan", "wrong_arm"])
def test_detect_invalid_export(tmp_path, fault):
    from retail_lab.world import export_tables
    dest = tmp_path / "snapshot"
    export_tables(dest, 81, 81)
    t = read_exports(dest)
    check_exports(t, 81, 81)
    if fault == "duplicate":
        t["transactions"].append(t["transactions"][0])
    elif fault == "withdrawn":
        next(r for r in t["customers"] if r["consent"] == "True")["consent"] = "False"
    elif fault == "late":
        t["history"].append(t["future"].pop())
    elif fault == "orphan":
        t["deposits"][0]["id"] = "10000"
    else:
        t["interactions"][0]["assigned"] = str(1 - int(t["interactions"][0]["assigned"]))
    with pytest.raises(AssertionError):
        check_exports(t, 81, 81)


def test_cli_export_and_learning_are_separate(tmp_path, monkeypatch):
    from retail_lab import cli, engine, learn
    monkeypatch.setattr(engine, "RUNS", tmp_path)
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    for action in ("data", "learn"):
        monkeypatch.setattr(sys, "argv", ["lab.py", action, "--profile", "small", "--seed", "42"])
        assert cli.main() == 0
        if action == "data":
            output, = tmp_path.glob("*_data_*/world")
            check_exports(read_exports(output), 1000, 42)
            # The learner must not ingest these 30-day labels.
            (output / "history.csv").write_text("invalid", encoding="utf-8")
            (output / "future.csv").write_text("invalid", encoding="utf-8")
    results, = tmp_path.glob("*_learn_*/P10/calibration.json")
    card = json.loads(results.read_text(encoding="utf-8"))
    diagnostics = card["fit"]["diagnostics"]
    assert len(diagnostics) == 3
    assert sum(d["train_n"] for d in diagnostics) == 5400
    assert sum(d["valid_n"] for d in diagnostics) == 1800
    assert all(d["last_training_label"] < d["first_valid_event"] <= d["last_valid_label"] <= 0
               for d in diagnostics)
    assert card["metrics"]["logit"]["n"] == card["metrics"]["constant"]["n"]
