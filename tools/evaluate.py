"""Rebuild paired holdouts from the seed list committed before the comparison."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import (
    IDS,
    PLAN,
    ROOT,
    DISCLAIMER,
    audit_files,
    read,
    write,
    code_hash,
    new_run,
)
from retail_lab.benchmark import series


def main():
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    audit = new_run("evaluation")
    frozen = {p: code_hash(p) for p in IDS}
    doc = dict(state="RUNNING", notice=DISCLAIMER, freeze=frozen, plan=PLAN, projects={})
    write(audit / "evaluation.json", doc)
    for pid in IDS:
        n = PLAN["core" if pid in IDS[:4] else "ordinary"]
        seeds = PLAN["holdout_seeds"][:n]
        folder = series(pid, "standard", seeds, {}, "holdout")
        item = read(folder / "series.json")
        if item["code_hash"] != frozen[pid] or len(item["runs"]) != n:
            raise ValueError(pid)
        for trial in item["runs"]:
            d = folder / str(trial["seed"]) / pid
            if audit_files(d)["violations"]:
                raise ValueError(d)
            trial["details"] = read(d / "metrics.json")["methods"]
            trial["decision_hashes"] = read(d / "run_manifest.json")["decisions"]
        item["evidence"] = folder.name
        doc["projects"][pid] = item
        write(audit / "evaluation.json", doc)
    if frozen != {p: code_hash(p) for p in IDS}:
        raise ValueError("Source changed during evaluation")
    doc["state"] = "VERIFIED"
    write(audit / "evaluation.json", doc)
    write(reports / "evaluation.json", doc)
    print(audit.name, "VERIFIED")


if __name__ == "__main__":
    main()
