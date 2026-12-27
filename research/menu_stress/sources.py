from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ("research/menu_stress/PROTOCOL.md", "research/menu_stress/__init__.py",
           "research/menu_stress/policy.py", "research/menu_stress/experiment.py",
           "research/menu_stress/audit.py", "research/menu_stress/sources.py", "research/menu_option/decision.py",
           "research/menu_option/market.py", "research/menu_option/tables.json",
           "research/menu_option/scores.csv", "pilots/pricing/design.py", "pilots/pricing/policy.py",
           "projects/P02/market.py", "src/retail_lab/world.py", "quality/menu/oracle.py")


def hashes():
    return {name: sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            for name in SOURCES}


