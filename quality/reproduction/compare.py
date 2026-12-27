"""Compare a new solve with immutable published records. Never refresh the benchmark."""

import argparse
import csv
import json
from pathlib import Path

import lab  # noqa: F401
from retail_lab import DISCLAIMER
from workbench.publication import check_record, check_status, item, verify, close
from workbench.registry import ROOT, STUDIES, SCENARIOS, canonical, load_plan, identity
from workbench.runner import read, require, unpack
from workbench.statistics import paired, holm

STORE = ROOT / "evidence"
HERE = Path(__file__).resolve().parent


def original():
    plan = load_plan(STORE / "confirmation-plan.json")
    with (STORE / "paired.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    data = {(x["study"], int(x["seed"]), x["scenario"]): x for x in rows}
    expected = {(n, s, c) for n, seeds in plan.items() for s in seeds for c in SCENARIOS}
    require(data.keys() == expected and len(rows) == len(data), "Published keys changed")
    return data, plan


def inspect(folder, old):
    key = (old["study"], int(old["seed"]), old["scenario"])
    blob = (folder / "record.json.gz").read_bytes()
    row, meta = check_record(
        *key, old["code_hash"], (folder / "run_manifest.json").read_bytes(), blob, True
    )
    latest = item(key[0], row, meta)
    require(
        latest["input_hash"] == old["input_hash"] and int(old["n"]) == latest["n"],
        "Different inputs",
    )
    if old["record_hash"] == latest["record_hash"]:
        require(
            all(
                latest[k] == float(old[k]) for k in ("candidate", "baseline", "reference", "delta")
            ),
            "Inconsistent score",
        )
        return None
    record = unpack(blob)[1]["record"]
    return dict(
        study=key[0],
        seed=key[1],
        scenario=key[2],
        reason=record.get("certificate", {}).get("reason"),
        changed={
            k: [float(old[k]), latest[k]]
            for k in ("baseline", "reference", "candidate", "delta")
            if latest[k] != float(old[k])
        },
        original=old["record_hash"],
        replica=latest["record_hash"],
    )


def describe(data, changes):
    original_scores = {k: float(x["delta"]) for k, x in data.items() if k[2] == "base"}
    updated = original_scores.copy()
    for r in changes:
        if r["scenario"] == "base" and "delta" in r["changed"]:
            updated[(r["study"], r["seed"], "base")] = r["changed"]["delta"][1]

    def metrics(table):
        result = {n: paired(v for k, v in table.items() if k[0] == n) for n in STUDIES}
        for n, p in holm({k: v["p_two_sided"] for k, v in result.items()}).items():
            result[n]["holm_p"] = p
        return result

    return dict(
        disclaimer=DISCLAIMER,
        compared=len(data),
        matched=len(data) - len(changes),
        differences=changes,
        base_original=metrics(original_scores),
        base_recomputed=metrics(updated),
    )


def compare(root):
    verify()
    data, plan = original()
    for n, seeds in plan.items():
        check_status(root / n, n, seeds, identity(n))
    changes = []
    for (n, s, c), row in data.items():
        difference = inspect(root / n / "records" / str(s) / c, row)
        if difference:
            changes.append(difference)
    return describe(data, changes)


def fixture():
    data, _ = original()
    old = data["coordination", 313893907, "base"]
    require(old["code_hash"] == identity("coordination")["code_hash"], "Policy changed")
    difference = inspect(HERE / "limit", old)
    require(difference is not None and difference["reason"] == "limit", "Expected a time limit")
    # Sensitivity test uses only the retained exception and the public table.
    result = describe(data, [difference])
    require(close(result, read(HERE / "comparison.json")), "Unexpected difference")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--root", type=Path)
    group.add_argument("--fixture", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = fixture() if args.fixture else compare(args.root)
    if args.out:
        with args.out.open("xb") as f:
            f.write(canonical(report) + b"\n")
    print(DISCLAIMER)
    if args.fixture:
        print("Sensitivity of the published table to the saved exception. No new solve.")
    else:
        print(f"{report['matched']} / {report['compared']} records matched")
    for change in report["differences"]:
        print(json.dumps(change))
    return 2 if not args.fixture and report["differences"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
