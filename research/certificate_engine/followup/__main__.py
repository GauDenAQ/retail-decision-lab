"""Separate post-hoc analysis. The archived primary result remains untouched."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path

from .. import DISCLAIMER
from ..__main__ import read
from ..reduction import need
from ..replay import ARCHIVE, HOME, METHODS, RESULTS, UNIT, check
from ..verify import canonical, stamp
from . import finish

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "after.json"


def panel_check():
    report, packed = json.loads(RESULTS.read_bytes()), ARCHIVE.read_bytes()
    check(report, packed)
    root = HOME.parents[1]
    files = (HERE / "__init__.py", HERE / "__main__.py", root / "dispatch/audit.py",
             root / "research/scheduling/certificate.py")
    sources = {f.relative_to(root).as_posix():
               sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in files}
    rows = []
    with gzip.open(ARCHIVE, "rb") as stream:
        for item, line in zip(report["rows"], stream, strict=True):
            pending = [k for k in METHODS if item[k]["summary"]["open_gap"]]
            if not pending:
                continue
            data = json.loads(line)
            for k in pending:
                claim = data["certificates"][k]
                need(stamp(claim) == item[k]["certificate_sha256"], "Unmatched original claim")
                result = finish(data["problem"], claim["original"], claim)
                rows.append(dict(profile=item["profile"], phase=item["phase"], seed=item["seed"],
                                 method=k, **result))
    return dict(disclaimer=DISCLAIMER, unit=UNIT, scope="post_hoc_all_open_only",
                archive_sha256=report["archive_sha256"], supplementary_sources=sources, rows=rows)


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--panel", action="store_true")
    cli.add_argument("--write", action="store_true")
    cli.add_argument("--problem", type=Path)
    cli.add_argument("--schedule", type=Path)
    cli.add_argument("--certificate", type=Path)
    args = cli.parse_args(argv)
    bundle = (args.problem, args.schedule, args.certificate)
    if args.panel:
        if any(bundle):
            cli.error("Provide --panel or a single case")
        report = panel_check()
        if args.write:
            with OUTPUT.open("xb") as dst:
                dst.write(json.dumps(report, ensure_ascii=False, indent=2).encode() + b"\n")
        else:
            need(canonical(report) == canonical(json.loads(OUTPUT.read_bytes())),
                 "Different supplementary result")
        print(DISCLAIMER)
        for row in report["rows"]:
            print(row["profile"], row["seed"], row["phase"], row["method"], row["score"],
                  row["primary_upper"], row["second_upper"], row["reason"])
    else:
        if not all(bundle) or args.write:
            cli.error("Use --problem, --schedule and --certificate together")
        result = finish(read(args.problem, 32), read(args.schedule, 3), read(args.certificate, 16))
        print(json.dumps(dict(disclaimer=DISCLAIMER, unit=UNIT, **result), ensure_ascii=False))


if __name__ == "__main__":
    main()
