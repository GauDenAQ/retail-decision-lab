"""Pack the 16 original, isolated holdouts for distribution alongside their index."""
import csv
import hashlib
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


def assemble(source: Path, out: Path):
    files = []
    ledger = source / "runs" / "summary.csv"
    with ledger.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if [r["project"] for r in rows] != [f"P{i:02d}" for i in range(1, 17)]:
        raise ValueError("Project roster")
    for row in rows:
        code = row["project"]
        if not re.fullmatch(r"\d{8}T\d{6}Z_holdout_" + code + r"_[a-f0-9]{8}", row["run"]):
            raise ValueError("Run identifier")
        run = ledger.parent / row["run"]
        if run.resolve() != run.absolute():
            raise ValueError("Run outside archive")
        for name in sorted(run.rglob("*")):
            if name.resolve() != name.absolute() or name.is_symlink():
                raise ValueError("Links are not part of the archive")
            if name.is_file():
                files.append(name)
    if len(files) != 1151 or sum(f.stat().st_size for f in files) != 224691381:
        raise ValueError("Unexpected inventory")
    with ZipFile(out, "x") as z:
        for name in files:
            path = name.relative_to(source).as_posix()
            data = name.read_bytes()
            if not re.fullmatch(r"[A-Za-z0-9_/]+[.](json|sha256|log)", path):
                raise ValueError(path)
            if re.search(rb"(?i)([a-z]:[\\/]|[\\/]users[\\/]|[\\/]home[\\/]|@|ghp_|github_pat_|password|private key|api_key|token=|[+]84\d{8})", data):
                raise ValueError("Review before distribution " + path)
            info = ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(out) as z:
        for name in files:
            if z.read(name.relative_to(source).as_posix()) != name.read_bytes():
                raise ValueError("Archive mismatch")
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print(len(files), out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory containing the historical runs/ tree")
    parser.add_argument("out", type=Path, help="New portfolio-100.zip path")
    args = parser.parse_args()
    assemble(args.source.resolve(), args.out)
