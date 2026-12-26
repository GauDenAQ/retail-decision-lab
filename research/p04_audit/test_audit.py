"""Run with python -m pytest -q research/p04_audit. No pre-existing runs required."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pytest

from research.p04_audit.audit import audit, METHODS, POLICY, _flows
from retail_lab.engine import execute

HERE = Path(__file__).resolve().parent


def test_hand_ledger_and_saturation():
    p = dict(risk=.02, activity=.4, income=3700., spend=1000.)
    noise = (4., 1.1, 1.5)
    # u=.426, q=.37. At the draw ceiling, EAD rises from 418.7578 to 565.3.
    forecast, outcome, _ = _flows(p, "low", 1000, noise, POLICY)
    assert forecast == pytest.approx((50.250936, 4.68439225392, -5.62702585392))
    assert outcome == pytest.approx((67.836, 9.48550788, 5.44089212))
    # Review does not create exposure. Only its information value varies.
    forecast, outcome, _ = _flows(p, "review", 0, noise, POLICY)
    assert forecast == pytest.approx((0, 0, 2.4))
    assert outcome == pytest.approx((0, 0, 3.84))


@pytest.fixture
def folder():
    with TemporaryDirectory(dir=HERE) as tmp:
        execute("P04", "smoke", 2301, Path(tmp))
        yield Path(tmp) / "P04"


def cli(folder):
    run = subprocess.run(
        [sys.executable, "-B", str(HERE / "audit.py"), str(folder)],
        capture_output=True, check=False, timeout=30,
    )
    return run.returncode, json.loads(run.stdout)


def replace(folder, name, transform):
    """Change a file and reissue local checksums, to exercise the independent arithmetic."""
    path = folder / f"{name}.json"
    obj = json.loads(path.read_bytes())
    transform(obj)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")
    manifest = folder / "run_manifest.json"
    meta = json.loads(manifest.read_bytes())
    value = sha256(path.read_bytes()).hexdigest()
    if name in METHODS:
        meta["decisions"][name] = value
    else:
        meta[("data" if name == "input" else name) + "_hash"] = value
    manifest.write_text(json.dumps(meta), encoding="utf8")
    stamp = sha256(manifest.read_bytes() + b"\n" + (folder / "command.log").read_bytes())
    (folder / "integrity.sha256").write_text(stamp.hexdigest(), encoding="ascii")


def test_reproduce_one_saved_heldout_seed_and_hypothetical_lower_cap():
    reference = json.loads((HERE.parents[1] / "reports/evaluation.json").read_bytes())
    stored = next(x for x in reference["projects"]["P04"]["runs"] if x["seed"] == 811)
    with TemporaryDirectory(dir=HERE) as tmp:
        path = Path(tmp)
        execute("P04", "standard", 811, path / "a")
        result = audit(path / "a" / "P04")
        assert result["capital_cap"] == result["original_cap"] == 550_000
        for name, row in result["methods"].items():
            assert row["planned_capital"] <= 550_000 < row["realized_capital"]
            assert row["feasible_at_plan"] and row["over_cap"] and row["over_original"]
            assert row["kpi"] == pytest.approx(stored["scores"][name], abs=1e-6)
            assert row["excess_capital"] == pytest.approx(
                row["utilization_impact"] - row["planned_headroom"], abs=1e-6
            )
        assert result["methods"]["solve"]["delta_original"] == pytest.approx(20908.0941215, abs=1e-6)

        execute("P04", "standard", 2301, path / "b", {"capital_each": 48})
        lower = audit(path / "b" / "P04")
        assert lower["capital_cap"] == 480_000 and lower["original_cap"] == 550_000
        for row in lower["methods"].values():
            assert row["realized_capital"] > 480_000 and row["realized_capital"] < 550_000
            assert row["over_cap"] and not row["over_original"]
            assert row["delta_capital"] - row["delta_original"] == pytest.approx(70_000)
            assert row["excess_capital"] > 0 and row["excess_original"] == 0


def test_zero_budget_and_zero_reviews():
    with TemporaryDirectory(dir=HERE) as tmp:
        execute("P04", "smoke", 33, Path(tmp), {"capital_each": 0, "review_pct": 0})
        result = audit(Path(tmp) / "P04")
        for row in result["methods"].values():
            assert row["kpi"] == row["reviews"] == row["realized_capital"] == 0
            assert not row["over_cap"] and row["delta_original"] == -80 * 55


def test_shocks_affect_only_scoring():
    with TemporaryDirectory(dir=HERE) as tmp:
        path = Path(tmp)
        execute("P04", "smoke", 2301, path / "normal")
        execute("P04", "smoke", 2301, path / "shock", {
            "pd_shock": 1.75, "util_shock": 1.4, "funding_shock": 0.02,
        })
        normal, shock = (audit(path / x / "P04") for x in ("normal", "shock"))
        assert normal["input_hash"] == shock["input_hash"]
        for m in METHODS:
            a, b = normal["methods"][m], shock["methods"][m]
            assert a["objective"] == b["objective"]
            assert a["realized_capital"] < b["realized_capital"]
            assert a["realized_loss"] < b["realized_loss"]
            assert a["kpi"] != b["kpi"]


def test_cli_valid_then_changed_decision(folder):
    code, good = cli(folder)
    assert code == 0 and good["verified"] and set(good["methods"]) == set(METHODS)
    path = folder / "solve.json"
    path.write_bytes(path.read_bytes() + b" ")
    code, bad = cli(folder)
    assert code != 0 and bad["verified"] is False and "solve.json checksum" in bad["error"]


def test_missing_folder_and_modified_log(folder):
    with pytest.raises(ValueError):
        audit(folder / "missing")
    (folder / "command.log").write_text("exit=0", encoding="utf8")
    with pytest.raises(ValueError, match="manifest/log"):
        audit(folder)


@pytest.mark.parametrize("name,modify,reason", [
    ("baseline", lambda d: d.update(objective=123), "objective"),
    ("density", lambda d: d["rows"].append(d["rows"][0]), "duplicate"),
    ("solve", lambda d: d["rows"][0].update(offer=-1), "invalid row"),
    ("solve", lambda d: d["rows"][0].update(id=False), "invalid row"),
    ("input", lambda d: d.update(capital_cap=55_000), "capital_cap"),
    ("input", lambda d: d["profiles"][0].update(risk=.999), "profile 0 risk"),
    ("input", lambda d: d["offers"][0].update(net=-9000), "offer 0 net"),
    ("config", lambda d: d.update(capital_each=60), "config capital_each"),
    ("metrics", lambda d: d["methods"]["density"].update(realized_capital=0), "realized_capital"),
    ("metrics", lambda d: d["methods"]["solve"].update(kpi=0), "solve kpi"),
    ("metrics", lambda d: d.update(delta=0.117), "paired delta"),
    ("validator", lambda d: d.update(violations=1), "validator"),
    ("test_report", lambda d: d.update(passed=False), "validator"),
])
def test_resealed_evidence_still_rejected(folder, name, modify, reason):
    replace(folder, name, modify)
    with pytest.raises(ValueError, match=reason):
        audit(folder)
