"""Serial, warm-process scale test. Peak working set may include earlier trials."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
import psutil
from retail_lab.engine import (
    IDS,
    ROOT,
    DISCLAIMER,
    read,
    write,
    execute,
    new_run,
    audit_files,
    code_hash,
)


def main():
    folder = new_run("loads")
    frozen = {p: code_hash(p) for p in IDS[:4]}
    doc = dict(notice=DISCLAIMER, state="RUNNING", evidence=folder.name, freeze=frozen, runs=[])
    for profile in ("small", "standard", "stress"):
        for pid in IDS[:4]:
            if psutil.virtual_memory().available < 5 * 2**30:
                raise MemoryError("At least 5 GiB available required")
            dest = folder / profile
            out = execute(pid, profile, 42, dest, mode="load")
            meta = out["meta"]
            if audit_files(dest / pid)["violations"] or meta["code_hash"] != frozen[pid]:
                raise ValueError(pid)
            doc["runs"].append(
                dict(
                    project=pid,
                    profile=profile,
                    n=meta["n"],
                    seed=42,
                    wall_s=meta["wall_s"],
                    timing=meta["timing_s"],
                    resources=meta["resources"],
                    decisions=read(dest / pid / "run_manifest.json")["decisions"],
                    input_hash=meta["data_hash"],
                    methods=out["methods"],
                    violations=out["violations"],
                )
            )
            write(folder / "loads.json", doc)
            print(profile, pid, meta["n"], round(meta["wall_s"], 3), flush=True)
    doc["state"] = "VERIFIED"
    (ROOT / "reports").mkdir(exist_ok=True)
    write(folder / "loads.json", doc)
    write(ROOT / "reports/loads.json", doc)
    print(folder.name, "VERIFIED")


if __name__ == "__main__":
    main()
