"""Package an audited P01 stream and its compact ledger. No additional solver pass."""

from pathlib import Path
import sys, argparse, shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, read, write
from projects.P01.stream import replay


def package(root: Path):
    folder = root / "P01"
    meta = read(folder / "run_manifest.json")
    cfg = meta["config"]
    name = {
        (1000, 1000, True): "single",
        (1000, 250, True): "split",
        (1000000, 10000, False): "million",
        (10000000, 10000, False): "ten-million",
    }[(cfg["n"], cfg["block"], cfg["exact"])]
    if cfg["products"] != 50 or cfg["seed"] != 42:
        raise ValueError(cfg)
    last = (cfg["n"] - 1) // cfg["block"]
    checks = sorted({0, last // 2, last})
    for j in checks:
        metrics = replay(root, j)
    dest = ROOT / "reports/scale"
    dest.mkdir(exist_ok=True, parents=True)
    output = dest / name / "P01"
    output.mkdir(exist_ok=True, parents=True)
    for f in [
        "config.json",
        "run_manifest.json",
        "metrics.json",
        "validator.json",
        "blocks.jsonl",
        "command.log",
    ]:
        shutil.copyfile(folder / f, output / f)
    replay(dest / name, last)
    write(dest / (name + ".json"), dict(manifest=meta, metrics=metrics, replayed=checks))
    print(name, metrics["status"], metrics["n"], checks, metrics["violations"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="+")
    for root in parser.parse_args().run:
        package(root)
