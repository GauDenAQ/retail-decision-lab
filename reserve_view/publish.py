"""Publish the five audited P04 files in the public lab."""
import argparse
from hashlib import sha256
from pathlib import Path
from . import build

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "reserve_view"
SUMMARY = ROOT / "reports/reserve/evidence/summary.json"
PIN = "8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f"
TAIL = "acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430"
SOURCES = ("index.html","app.css","app.js","data.js","model.js")


def publish(write=False, target=ROOT / "docs/reserve"):
    expected = build.javascript(build.project(SUMMARY, PIN, TAIL))
    if (APP / "data.js").read_bytes() != expected:
        raise ValueError("Build the site data from the checked P04 summary first")
    if write:
        target.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError("Unexpected redirect")
    for name in SOURCES:
        src, page = APP / name, target / name
        if page.is_symlink() or src.is_symlink():
            raise ValueError("Unexpected redirect")
        content = src.read_bytes()
        if write:
            page.write_bytes(content)
        if page.read_bytes() != content:
            raise ValueError("P04 page differs: "+name)
    if set(p.name for p in target.iterdir()) != set(SOURCES):
        raise ValueError("Unexpected file under docs/reserve")
    return sha256(expected).hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Verify P04 site files.",allow_abbrev=False)
    p.add_argument("--write",action="store_true")
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print("P04", publish(p.parse_args().write))
