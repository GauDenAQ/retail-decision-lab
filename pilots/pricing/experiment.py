"""Reproduce the predeclared 30-seed exploratory report. No confirmation seed input."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
from statistics import fmean

import lab  # one thread and source root
from workbench.statistics import paired, summarize

from .api import audit, run
from .design import METHODS, NOMINAL, NOTICE, SHOCKS, UNIT, VERSION, population, reveal
from .policy import grid, market
from .score import score

ROOT = Path(__file__).resolve().parent
SEEDS = range(4601,4631)
PROTOCOL = "2d0054730a8914cdf1e965a68a197b251da5c2c8ea2c09c1eb797468286ac415"
FIELDS = ("mass","beta","usage","demand","balance")


def source_hashes():
    external = ("lab.py","src/retail_lab/world.py","projects/P02/market.py",
                "workbench/statistics.py")
    sources = [*ROOT.glob("*.py"), ROOT/"PROTOCOL.md", *(ROOT.parents[1]/k for k in external)]
    return {p.relative_to(ROOT.parents[1]).as_posix():
            hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for p in sources}


def hash_record(r):
    return hashlib.sha256(json.dumps(r,sort_keys=True,allow_nan=False,
                                     separators=(",",":")).encode()).hexdigest()


def collect():
    hashes = source_hashes()
    if hashes["pilots/pricing/PROTOCOL.md"] != PROTOCOL:
        raise ValueError("Protocol changed after preregistration")
    rows = {s:[] for s in SHOCKS}
    ablations = {field:[] for field in FIELDS}
    compact = []
    for seed in SEEDS:
        try:
            views = {s:run(seed,s) for s in SHOCKS}
            base = views["base"]
            x, hidden = population(seed)
            truth = reveal(hidden)
            for scene, record in views.items():
                check = audit(json.loads(json.dumps(record,allow_nan=False)))
                if check:
                    raise ValueError((scene,check))
                if any(base[k] != record[k] for k in ("input_hash","decisions","certificate")):
                    raise ValueError("Look-ahead")
                # All plans have been persisted in memory and checked. Hindsight is
                # diagnostic only and is never included as a selectable method.
                amounts = grid(*market(x,SHOCKS[scene],truth))
                oracle = float(amounts.max())
                line = dict(seed=seed,scenario=scene,oracle=oracle,input_hash=record["input_hash"],
                            record_hash=hash_record(record))
                for name in METHODS:
                    m = record["methods"][name]
                    idx = record["certificate"]["indices"][name]
                    if abs(amounts[idx]-m["score"]) > 1e-7:
                        raise ValueError("Hindsight grid and decision score disagree")
                    line[name+"_idx"] = idx
                    line[name] = m["score"]
                line["delta"] = line["candidate"]-line["reference"]
                line["notice"] = NOTICE
                compact.append(line)
                rows[scene].append(record)
            for key in FIELDS:
                one = replace(NOMINAL, **{key:getattr(SHOCKS["shift"],key)})
                m = score(x,one,truth,base["decisions"],base["certificate"])
                ablations[key].append(m["candidate"]["score"]-m["reference"]["score"])
        except Exception as exc:
            raise RuntimeError(f"Development failure at seed {seed}") from exc
    report = dict(notice=NOTICE,version=VERSION,unit=UNIT,code=hashes,seeds=list(SEEDS),
                  scenarios={},first_order={},worst_of_three={})
    gaps = {}
    for scenario,records in rows.items():
        section = summarize(records)
        table = [line for line in compact if line["scenario"] == scenario]
        gaps[scenario] = [r["delta"] for r in table]
        section["losses_vs_no_launch"] = {m:sum(r[m]<0 for r in table) for m in METHODS}
        section["oracle_gap"] = {m:fmean(r["oracle"]-r[m] for r in table) for m in METHODS}
        section["oracle_mean"] = fmean(r["oracle"] for r in table)
        section["oracle_negative"] = sum(r["oracle"]<0 for r in table)
        for method in METHODS:
            section["paired"][method+"_vs_none"] = paired(r[method] for r in table)
        section["worst_example"] = min(table,key=lambda r:r["delta"])["seed"]
        section["best_example"] = max(table,key=lambda r:r["delta"])["seed"]
        report["scenarios"][scenario] = section
    for factor, diffs in ablations.items():
        report["first_order"][factor] = dict(
            contrast=paired(diffs), effect_vs_base=paired(
                a-b for a,b in zip(diffs,gaps["base"])))
    for tag in ("shift","reversal"):
        report["scenarios"][tag]["effect_vs_base"] = paired(
            d-b for d,b in zip(gaps[tag],gaps["base"]))
    menus = [r["certificate"]["indices"] for r in rows["base"]]
    report["menu_counts"] = {m:dict(Counter(str(x[m]) for x in menus)) for m in METHODS}
    floors = {m:[min(records[i]["methods"][m]["score"] for records in rows.values())
                 for i in range(len(SEEDS))] for m in METHODS}
    report["worst_of_three"] = dict(
        means={m:fmean(floors[m]) for m in METHODS},
        paired={m:paired(a-b for a,b in zip(floors["candidate"],floors[m]))
                for m in METHODS if m != "candidate"})
    if hashes != source_hashes():
        raise RuntimeError("Source changed during the run")
    return report, compact


def artifacts():
    report, compact = collect()
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf,list(compact[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(compact)
    report["csv_sha256"] = hashlib.sha256(buf.getvalue().encode()).hexdigest()
    data = json.dumps(report,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+"\n"
    return {"summary.json":data, "by_seed.csv":buf.getvalue()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true",help="Save development evidence locally.")
    group.add_argument("--check",action="store_true",help="Compare recomputed snapshots.")
    args = p.parse_args()
    files = artifacts()
    for name, data in files.items():
        path = ROOT/name
        if args.write:
            path.write_bytes(data.encode())
        if data != path.read_text(encoding="utf-8"):
            raise RuntimeError("Snapshot mismatch "+name)
    print(NOTICE)
    print("90/90 decisions audited, 30 paired seeds, CSV SHA256",
          json.loads(files["summary.json"])["csv_sha256"])


if __name__ == "__main__":
    main()
