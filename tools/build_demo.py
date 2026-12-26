"""Refresh the presentation snapshot with audited, reproducible model calls."""

from pathlib import Path
import json, sys, os

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lab
from retail_lab.engine import IDS, load, config, execute, write, new_run, read, DISCLAIMER, RUNS
from retail_lab.web import payload
from retail_lab.integrated import build, coordinate, settle, make_world

GRID = {
    "P01": {"cash_per_client": [1, 2.5, 5], "call_pct": [0, 6, 12]},
    "P02": {"elasticity": [0.5, 1.0, 1.8], "waiver_scale": [0.7, 1.0, 1.4]},
    "P03": {"budget_bp": [0, 5, 10], "market_bp": [-50, 0, 50]},
    "P04": {"capital_each": [20, 55, 125], "pd_shock": [1.0, 2.0, 4.0]},
}


def main():
    dest = ROOT / "docs" / "evidence"
    dest.mkdir(exist_ok=True)
    cards = []
    import itertools

    for pid in IDS:
        if not (ROOT / f"projects/{pid}/audit.py").exists():
            print("Unavailable", pid)
            continue
        m, _ = load(pid)
        controls = m.CONTROLS
        grid = GRID.get(pid, {})
        snapshots = []
        for i, point in enumerate(itertools.product(*grid.values())):
            params = dict(zip(grid, point))
            folder = new_run("snapshot")
            out = execute(pid, "small", 42, folder, params, mode="snapshot")
            result = payload(out)
            default = all(controls[k][1] == v for k, v in params.items())
            report = dict(
                result,
                manifest=read(folder / pid / "run_manifest.json"),
                validator=read(folder / pid / "validator.json"),
                decision_sample={},
            )
            for k in result["methods"]:
                decision = read(folder / pid / f"{k}.json")
                sample = decision["rows"][:3] if type(decision["rows"]) == list else []
                report["decision_sample"][k] = sample
            name = f"{pid}{i}.json"
            (dest / name).write_text(
                json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            result["evidence"] = "evidence/" + name
            snapshots.append(dict(params=params, default=default, result=result))
        cards.append(
            dict(pid=pid, title=m.TITLE, controls=controls, grid=grid, snapshots=snapshots)
        )
        print(pid, len(snapshots), flush=True)
    scenarios = []
    for profile, params, label in [
        ("small", {}, "Kịch bản chuẩn"),
        ("small", dict(staff_pct=0), "Vắng chuyên viên"),
        (
            "smoke",
            dict(staff_pct=40, budget_each=100, call_pct=100, sms_pct=100, app_pct=100),
            "Dư công suất",
        ),
    ]:
        d = build(profile, 42, params)
        r = coordinate(d)
        truth = make_world(d["n"], 42)[1]
        for k in ("repaired", "joint"):
            r[k].update(settle(d, r[k], truth))
            for key in ("minutes", "rows", "unscheduled", "attempts"):
                r[k].pop(key, None)
        r["independent"].pop("indices")
        scenarios.append(dict(label=label, n=d["n"], params=params, budget=d["budget"], **r))
    write(
        ROOT / "docs/catalog.json", dict(disclaimer=DISCLAIMER, projects=cards, scenarios=scenarios)
    )
    print("Loaded", len(cards))
    if (ROOT / "reports/evaluation.json").exists():
        from explorer import main as attach_comparisons

        attach_comparisons()


if __name__ == "__main__":
    main()
