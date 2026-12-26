"""Compare two independently executed, frozen 100-scenario evaluations."""

from pathlib import Path
import argparse
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load(root):
    reports = root / "reports"
    projects = read(reports / "evaluation.json")["projects"]
    for i in range(13, 17):
        projects[f"P{i:02}"] = read(reports / f"extended/P{i:02}.json")
    return projects


def normalize(record):
    if "meta" in record:
        meta = record["meta"]
        scores = {k: v["kpi"] for k, v in record["methods"].items()}
        return (
            meta["seed"],
            meta["data_hash"],
            meta["decisions"],
            scores,
            record["methods"]["solve"]["status"],
            record["violations"],
        )
    return tuple(
        record[key]
        for key in ("seed", "input_hash", "decision_hashes", "scores", "status", "violations")
    )


def compare(other):
    a, b = load(ROOT), load(other)
    details = []
    differences = []
    max_delta = 0
    for i in range(1, 17):
        pid = f"P{i:02}"
        x, y = a[pid], b[pid]
        if x["evidence"] == y["evidence"]:
            raise ValueError(f"{pid} needs a fresh execution in the second copy")
        for key in ("project", "code_hash", "profile", "seeds", "params", "state"):
            if x[key] != y[key]:
                raise ValueError(f"{pid} has a different {key}")
        if x["state"] != "VERIFIED" or len(x["seeds"]) != (10 if i <= 4 else 5):
            raise ValueError(pid)
        n = 0
        for seed, u, v in zip(x["seeds"], x["runs"], y["runs"], strict=True):
            su, hu, du, ku, tu, vu = normalize(u)
            sv, hv, dv, kv, tv, vv = normalize(v)
            if (
                seed != su
                or seed != sv
                or vu
                or vv
                or du.keys() != dv.keys()
                or ku.keys() != kv.keys()
                or du.keys() != ku.keys()
            ):
                raise ValueError((pid, seed))
            if hu != hv or tu != tv:
                differences.append([pid, seed, "input" if hu != hv else "solver status"])
            for method in ku:
                n += 1
                delta = abs(ku[method] - kv[method])
                if not math.isfinite(delta):
                    raise ValueError("Invalid score")
                max_delta = max(max_delta, delta)
                if du[method] != dv[method] or delta != 0:
                    differences.append([pid, seed, method, du[method] == dv[method], delta])
        details.append(
            dict(
                project=pid,
                code_hash=x["code_hash"],
                scenarios=len(x["seeds"]),
                decisions=n,
                original=x["evidence"],
                repeated=y["evidence"],
            )
        )
    return dict(
        disclaimer=a["P01"]["disclaimer"],
        projects=details,
        scenarios=sum(p["scenarios"] for p in details),
        decisions=sum(p["decisions"] for p in details),
        max_absolute_difference=max_delta,
        differences=differences,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("other", type=Path, help="Root of the second run")
    parser.add_argument("--output", type=Path, help="Save comparison JSON")
    args = parser.parse_args()
    result = compare(args.other)
    if args.output:
        args.output.write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
    print({k: v for k, v in result.items() if k != "projects"})
    sys.exit(int(bool(result["differences"])))
