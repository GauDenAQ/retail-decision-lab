"""Reconcile retained v1.1.0 runs against the released summaries. No solver calls."""

from pathlib import Path
import argparse
import json
import os
import sys
from hashlib import sha256

if __name__ == "__main__":
    for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[_key] = "1"
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import lab  # noqa: F401

from studies.verification.certify import verify_folder, _match, _require, NOTICE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def collect():
    papers = json.loads((ROOT / "reports/evaluation.json").read_bytes())["projects"]
    for n in range(13, 17):
        pid = f"P{n}"
        papers[pid] = json.loads((ROOT / f"reports/extended/{pid}.json").read_bytes())
    out = {}
    policy_count = 0
    for pid, release in sorted(papers.items()):
        checks = []
        for record in release["runs"]:
            extra = "meta" in record
            entry = record["meta"] if extra else record
            seed = entry["seed"]
            path = ROOT / "runs" / release["evidence"] / str(seed) / pid
            result = verify_folder(path)
            manifest = json.loads((path / "run_manifest.json").read_bytes())
            _require(result["code_hash"] == release["code_hash"] and result["seed"] == seed, pid)
            _require(
                manifest["decisions"]
                == (entry["decisions"] if extra else entry["decision_hashes"]),
                pid,
            )
            _require(
                manifest["data_hash"] == (entry["data_hash"] if extra else entry["input_hash"]), pid
            )
            details = record["methods" if extra else "details"]
            scores = {key: row["kpi"] for key, row in details.items()}
            _match(result["scores"], scores, pid)
            _match(json.loads((path / "metrics.json").read_bytes())["methods"], details, pid)
            if not extra:
                _match(result["scores"], record["scores"], pid)
            checks.append(seed)
            policy_count += len(scores)
        _require(checks == release["seeds"], f"{pid}: missing seed")
        out[pid] = {"seeds": checks, "source_hash": release["code_hash"], "runs": len(checks)}
    chains = json.loads((ROOT / "reports/acceptance.json").read_bytes())["integration"]
    integrated = []
    for chain in chains:
        meta = chain["manifest"]
        folder = ROOT / "runs" / meta["run_id"] / "integrated"
        verdict = verify_folder(folder)
        _match(meta, json.loads((folder / "run_manifest.json").read_bytes()), "integrated manifest")
        _match(
            chain["metrics"],
            json.loads((folder / "metrics.json").read_bytes()),
            "integrated metrics",
        )
        integrated.append(verdict)
    paths = [HERE / name for name in ("certify.py", "minute_ref.py", "retrospective.py")]
    source = sha256(b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in paths)).hexdigest()
    return dict(
        disclaimer=NOTICE,
        source=source,
        release="v1.1.0",
        policy_count=policy_count,
        runs=sum(item["runs"] for item in out.values()),
        verified=out,
        integration=integrated,
        finding="NO_CONTRADICTION_FOUND",
        global_optimality_proven=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    text = json.dumps(collect(), indent=2, ensure_ascii=False, allow_nan=False)
    if args.write:
        (HERE / "retrospective.json").write_text(text + "\n", encoding="utf8")
    print(text)
