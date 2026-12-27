"""Read-only verification by default. Creation requires an explicit fresh folder."""

import argparse
from contextlib import ExitStack
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

import lab
import psutil
from threadpoolctl import threadpool_info

from quality.cashback_review.cash import check
from quality.cashback_review.review import decode, equal
from research.cashback_cycles.spec import CASES, DISCLAIMER, instance
from .api import audit, run, score
from .audit import parameters, verify
from .policy import plan
from .study import SEEDS, entry, original_match, summary

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / "research/cashback_cycles/development/records.jsonl.gz"
ARCHIVE = "c3fd719c0e64b4aa02548988daf5018b0685027b7c62040776f9dc6c982be3ba"


def packed(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),
                       allow_nan=False)+"\n").encode("utf8")


def file_id(path):
    raw = path.read_bytes()
    if path.suffix != ".gz":
        raw = raw.replace(b"\r\n",b"\n")
    return sha256(raw).hexdigest()


def pins():
    check(file_id(OLD) == ARCHIVE, "RDL-56 archive changed")
    sources = [ROOT/x for x in ("lab.py","requirements.lock","src/retail_lab/world.py",
                                 "src/retail_lab/__init__.py","projects/P06/model.py",
                                 "projects/P06/audit.py","projects/P06/__init__.py")]
    for base, names in ((HERE,"__init__.py policy.py audit.py api.py study.py cli.py PROTOCOL.md"),
                        (ROOT/"quality/cashback_review","__init__.py cash.py belief.py review.py"),
                        (ROOT/"research/cashback_cycles","__init__.py ledger.py spec.py policy.py PROTOCOL.md")):
        sources.extend(base/x for x in names.split())
    return dict(disclaimer=DISCLAIMER,old_archive=ARCHIVE,
                sources={f.relative_to(ROOT).as_posix():file_id(f) for f in sources})


def write(path, obj):
    with path.open("xb") as f:
        f.write(packed(obj))


def storage(folder, name, value, create):
    p = folder/name
    if create:
        write(p,value)
    else:
        equal(decode(p.read_bytes()),value,name,approx=name=="report.json")


def batch(folder, create=False):
    start = perf_counter()
    check(all(info["num_threads"]==1 for info in threadpool_info()), "single thread required")
    sources = pins()
    if create:
        folder.mkdir(exist_ok=False)
    storage(folder,"source.json",sources,create)
    files = ("source.json","records.jsonl.gz","pairs.json","report.json")
    if not create:
        manifest = decode((folder/"manifest.json").read_bytes())
        equal(manifest["files"],{f:file_id(folder/f) for f in files},"manifest")
    rows = []
    with ExitStack() as stack:
        old = stack.enter_context(gzip.open(OLD,"rb"))
        dest = folder/"records.jsonl.gz"
        if create:
            raw = stack.enter_context(dest.open("xb"))
            archive = stack.enter_context(gzip.GzipFile(fileobj=raw,filename="",mode="wb",mtime=0))
        else:
            archive = stack.enter_context(gzip.open(dest,"rb"))
        for seed in SEEDS:
            if create:
                data, _ = instance(seed)
                solution = plan(data)
            params = parameters(seed)
            group = {}
            for case in CASES:
                if create:
                    d, hidden = instance(seed)
                    data_line = packed(score(seed,case,d,hidden,solution))
                    archive.write(data_line)
                else:
                    data_line = archive.readline()
                record = decode(data_line)
                verify(record,seed,case,params)
                original_match(record,decode(old.readline()))
                group[case] = record
            rows.append(entry(group,params))
        check(not old.read(1) and (create or not archive.read(1)), "trailing records")
    report = summary(rows)
    storage(folder,"pairs.json",dict(disclaimer=DISCLAIMER,rows=rows),create)
    storage(folder,"report.json",report,create)
    equal(pins(),sources,"source changed")
    mem = psutil.Process().memory_info()
    stats = dict(disclaimer=DISCLAIMER,records=120,ledgers=1080,
                 tail3_improvement_vnd=report["tail3_improvement_vnd"],
                 seconds=round(perf_counter()-start,3),
                 peak_or_current_mib=round(getattr(mem,"peak_wset",mem.rss)/2**20,2))
    if create:
        write(folder/"manifest.json",dict(stats,files={f:file_id(folder/f) for f in files}))
    else:
        for field in ("disclaimer","records","ledgers","tail3_improvement_vnd"):
            equal(manifest[field],stats[field],field)
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False,description=DISCLAIMER)
    sub = parser.add_subparsers(dest="cmd",required=True)
    for name in ("create","verify"):
        cmd = sub.add_parser(name,allow_abbrev=False)
        cmd.add_argument("folder",nargs="?" if name=="verify" else None,default="development")
    cmd = sub.add_parser("run",allow_abbrev=False)
    cmd.add_argument("seed",type=int,choices=SEEDS)
    cmd.add_argument("scenario",choices=CASES)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "run":
            result = run(args.seed,args.scenario)
            errors = audit(result)
            check(not errors,errors)
        else:
            check(args.folder.isascii() and args.folder.isidentifier(), "new child folder only")
            folder = HERE/args.folder
            check(folder.resolve().parent == HERE and not folder.is_symlink(),"invalid folder")
            result = batch(folder,args.cmd=="create")
        print(packed(result).decode().strip())
        return 0
    except (ValueError,OSError,LookupError,ArithmeticError,TypeError,EOFError,RuntimeError) as exc:
        print(json.dumps(dict(disclaimer=DISCLAIMER,error=str(exc)),ensure_ascii=False),file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
