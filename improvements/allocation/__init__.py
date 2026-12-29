"""P08 paired allocation diagnostics on synthetic loss matrices."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from retail_lab import DISCLAIMER

PLAN = json.loads((HERE / "design.json").read_text(encoding="utf8"))
if PLAN["notice"] != DISCLAIMER:
    raise ValueError("Missing notice")
