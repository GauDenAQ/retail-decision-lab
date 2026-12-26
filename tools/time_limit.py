"""Compare one longer P04 solve with the earlier stress study. No policy refit."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import (
    DISCLAIMER,
    ROOT,
    RUNS,
    read,
    write,
    audit_files,
    execute,
    new_run,
    code_hash,
)


def compare(longer=None):
    loads = read(ROOT / "reports/loads.json")
    prior = RUNS / loads["evidence"] / "stress" / "P04"
    cfg = read(prior / "config.json")
    if longer is None:
        base = new_run("stress_timeout_comparison")
        execute("P04", "stress", 42, base, {"seconds": 30})
        longer = base / "P04"
    changed = read(longer / "config.json")
    if changed != {**cfg, "seconds": 30} or cfg["seconds"] != 4:
        raise ValueError("Expected only the time limit to change")
    pairs = []
    for src in (prior, longer):
        if audit_files(src)["violations"]:
            raise ValueError(src)
        meta = read(src / "run_manifest.json")
        if (
            meta["seed"] != 42
            or meta["profile"] != "stress"
            or meta["code_hash"] != code_hash("P04")
        ):
            raise ValueError(src)
        pairs.append(
            dict(
                manifest=meta, config=read(src / "config.json"), metrics=read(src / "metrics.json")
            )
        )
    original, second = pairs
    if original["manifest"]["data_hash"] != second["manifest"]["data_hash"]:
        raise ValueError("Different population or offers")
    for k in ("baseline", "density"):
        if original["manifest"]["decisions"][k] != second["manifest"]["decisions"][k]:
            raise ValueError("Changed competing policy")
    diff = (
        second["metrics"]["methods"]["solve"]["kpi"]
        - original["metrics"]["methods"]["solve"]["kpi"]
    )
    write(ROOT / "reports/time_limit.json", dict(disclaimer=DISCLAIMER, runs=pairs, delta_k=diff))
    print(diff)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--existing", type=Path)
    compare(parser.parse_args().existing)
