"""Consistency checks for the local evidence and report tables."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import fmean, stdev

import pytest

HERE = Path(__file__).resolve().parent
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def read(name):
    return (HERE / name).read_text(encoding="utf-8")


def data(name):
    obj = json.loads(read(name))
    assert obj["notice"] == NOTICE
    return obj


def rows(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    assert all(r["notice"] == NOTICE for r in records)
    return records


def number(x, signed=False):
    formatted = format(x, "+,.2f" if signed else ",.2f")
    return formatted.translate(str.maketrans({",": ".", ".": ",", "-": "−"}))


def test_cross_checks_scores_summary_and_option_outcomes():
    summary = data("summary.json")
    scores = rows("scores.csv")
    embedded = {(r["fold"], int(r["seed"]), r["scene"], r["method"]): r for r in scores}
    assert len(embedded) == len(scores) == (12+30)*3*10
    for split, count in [("split", 12), ("oof", 30)]:
        seeds = summary[split]["seeds"]
        assert len(seeds) == count
        diffs = []
        for i in seeds:
            gain = []
            for s in ("base", "shift", "reversal"):
                row = embedded[split, i, s, "option"]
                forecast = float(row["score"])
                paid = float(row["fee"])
                gross = float(row["gross"])
                oracle = float(embedded[split, i, s, "perfect"]["score"])
                assert forecast == pytest.approx(gross * 11/12 - paid, abs=1e-6)
                assert paid == 1120
                assert oracle >= forecast
                assert float(row["gap"]) == pytest.approx(oracle-forecast, abs=1e-6)
                gain.append(forecast-float(embedded[split, i, s, "immediate"]["score"]))
            diffs.append(fmean(gain))
        r = summary[split]["scenes"]["equal"]["paired"]["option_minus_immediate"]
        assert r["mean"] == pytest.approx(fmean(diffs), abs=1e-6)
        assert r["sd"] == pytest.approx(stdev(diffs), abs=1e-6)
        assert r["worst"] == pytest.approx(min(diffs), abs=1e-6)
        assert r["wins"] == sum(d > 1e-8 for d in diffs)
        if split == "split":
            assert seeds[diffs.index(min(diffs))] == 4625
            t = 2.200985160082949
            radius = t*stdev(diffs)/len(diffs)**.5
            assert r["ci95"] == pytest.approx([fmean(diffs)-radius, fmean(diffs)+radius], abs=1e-6)
        else:
            assert r["ci95"] is None


def test_sealed_ranges_and_forecasts():
    plans = data("tables.json")["records"]
    budgets = rows("planning.csv")
    assert len(plans) == 42 and len(budgets) == 168
    for plan in plans:
        h = plan.pop("table_hash")
        assert sha256(json.dumps(plan, sort_keys=True, allow_nan=False).encode()).hexdigest() == h
        assert plan["target_hash"] not in plan["training_hashes"]
        assert len(set(plan["training_hashes"])) == (18 if plan["fold"] == "split" else 24)
        for name, ranges in plan["menu_by_k"].items():
            end = -1
            for a, b, code in ranges:
                assert a == end + 1 and b >= a and -1 <= code < 1872
                end = b
            assert end in (0, 16, 48, 144)
        selected = [r for r in budgets if int(r["seed"]) == plan["seed"]
                    and r["fold"] == plan["fold"] and r["selected"] == "True"]
        assert len(selected) == 1 and int(selected[0]["m"]) == plan["menu_by_k"]["option"][-1][1]
    for r in budgets:
        assert -1e-6 <= float(r["evsi"]) <= float(r["evpi"]) + 1e-6
        expected = float(r["evsi"]) - float(r["delay"]) - float(r["fee"])
        assert float(r["gain"]) == pytest.approx(expected, abs=1e-6)
        if int(r["m"]) > 0:
            assert float(r["hold_break_even"]) == pytest.approx(expected+250, abs=1e-6)


def test_visible_report_primary_tables():
    obj = data("summary.json")["split"]
    report = read("README.md").replace("**", "")
    for m in ["none", "nominal", "immediate", "trial16", "trial48", "option", "perfect"]:
        times = [obj["scenes"][s]["methods"][m]["score"]
                 for s in ("base", "shift", "reversal", "equal")]
        assert " | ".join(number(x) if x else "0" for x in times) in report
    for s in ("base", "shift", "reversal", "equal"):
        d = obj["scenes"][s]["paired"]["option_minus_immediate"]
        text = f'{number(d["mean"], True)} | [{", ".join(number(x, True) for x in d["ci95"])}]'
        assert text + f' | {d["wins"]} / {d["ties"]} / {d["losses"]}' in report
    for m in ("16", "48", "144"):
        f = obj["plan"][m]
        fee = number(f["fee"]).removesuffix(",00")
        text = f'{m} | {number(f["evsi"])} | {number(f["delay"])} | {fee} | '
        assert text + f'{number(f["gain"], True)} | {number(f["hold_break_even"])}' in report


def test_visible_report_sensitivity_and_tickets():
    report = read("README.md")
    stress = rows("sensitivity.csv")
    assert len(stress) == 12*4
    for s in stress:
        if s["scene"] != "equal" or s["setting"] == "default":
            continue
        n = str(12 - int(s["n_0"]))
        if s["lo95"]:
            ci = ", ".join(number(float(s[k]), True) for k in ("lo95", "hi95"))
            assert f'{n} | {number(float(s["gain"]), True)} | [{ci}]' in report
        else:
            assert n == "0" and float(s["gain"]) == 0
    diagnostics = data("diagnostics.json")
    t = diagnostics["example"]["tickets"]
    assert len(t) == 145 and fmean(row["probability"] for row in t)*len(t) == pytest.approx(1)
    for i in (5, 6, 7):
        r = t[i]
        text = f'{i} | {number(r["conditional_launch_advantage"], True)} | '
        assert text + number(r["loss_if_launched"]*100) + "%" in report
        assert number(r["conditional_net"], True) in report
    for s, metrics in [("equal", ["uptake", "high_fee"]), ("base", ["high_fee"])]:
        for key in metrics:
            for m in ("immediate", "option"):
                assert number(diagnostics["percentages"][s][m]["watch"][key]) + "%" in report
    assert number(diagnostics["fixed_policy_weights"]["shift_break_even"] * 100) + "%" in report
    example = next(r for r in rows("scores.csv") if r["fold"] == "split" and r["seed"] == "4625"
                   and r["scene"] == "shift" and r["method"] == "option")
    assert int(example["observed"]) == 7
    assert int(example["menu"]) == t[7]["menu"] and number(float(example["path"])) in report


def test_scope_and_reference_integrity():
    for p in HERE.glob("*.md"):
        s = read(p.name)
        assert NOTICE in s and "\ufffd" not in s
        for link in re.findall(r"\]\(([^)]+)\)", s):
            if not link.startswith("https://"):
                assert (HERE / link).is_file(), link
    with (HERE / "sources.csv").open(encoding="utf-8") as stream:
        refs = list(csv.DictReader(stream))
    assert len(refs) == 4
    for r in refs:
        assert r["url"] in read("METHODS.md") and r["limit"]
