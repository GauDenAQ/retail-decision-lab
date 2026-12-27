"""Reconstruct all development ledgers. Only the two registered seed ranges are available."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from statistics import fmean

import lab
from pilots.deposits import api as deposits
from pilots.reserves import api as reserves
from retail_lab import DISCLAIMER

from .deposits import DepositCheck
from .reserves import ReserveCheck

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAMPLES = {
    "deposits": (range(4501,4531), deposits, DepositCheck),
    "reserves": (range(4201,4231), reserves, ReserveCheck),
}
SCENES = ("base","shift","reversal")


def files(key):
    area = ROOT/"pilots"/key
    sources = [p for p in area.glob("*.py") if not p.name.startswith("test")]
    paths = [*HERE.glob("*.py"),*sources,area/"PROTOCOL.md",ROOT/"src/retail_lab/world.py"]
    if key=="reserves":
        paths.extend([ROOT/"projects/P04/model.py",ROOT/"research/p04_audit/audit.py",
                      *(ROOT/"studies/capital").glob("*.py")])
    else:
        paths.append(ROOT/"projects/P03/funding.py")
    return {p.relative_to(ROOT).as_posix():
            hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for p in paths if not p.name.startswith("test")}


def check(key):
    seeds,module,ledger = SAMPLES[key]
    start = files(key)
    snapshots = []
    gaps = []
    for seed in seeds:
        ledger_check = ledger(seed)
        common = None
        attempts = {}
        for scenario in SCENES:
            raw = module.run(seed,scenario)
            data = json.loads(json.dumps(raw,allow_nan=False))
            assert data["scenario"] == scenario and data["seed"] == seed
            problems = module.audit(data)
            assert not problems, (key,seed,scenario,problems)
            shared = (data["input_hash"],data["decisions"],data.get("certificate"))
            if common is None:
                common = shared
                if key=="deposits":
                    for name in ("reference","candidate"):
                        d = data["decisions"][name]
                        ledger_check.check_price_bound(d["certificate"],name=="candidate")
                        gaps.append(d["certificate"]["upper"]-d["objective"])
            assert shared==common, (key,seed,scenario,"information leak")
            gap = ledger_check.verify(data)
            if gap is not None:
                gaps.append(gap)
            attempts[scenario] = data["methods"]
        snapshots.append(attempts)
    assert start == files(key), "Source changed during review. Repeat after the source is stable."
    candidate_scores = [a[s]["candidate"] for a in snapshots for s in SCENES]
    scores = {}
    for scenario in SCENES:
        scores[scenario] = {}
        for name in snapshots[0][scenario]:
            method = [record[scenario][name] for record in snapshots]
            stats = dict(mean=fmean(r["score"] for r in method),
                         losses_vs_zero=sum(r["score"]<0 for r in method),
                         violations=sum(r["violations"] for r in method))
            if key=="deposits":
                stats.update(negative_paths=sum(r["negative_paths"] for r in method),
                             cost_k=fmean(r["cost_k"] for r in method),
                             organic_interest_k=fmean(r["organic_interest_k"] for r in method),
                             surplus_paths=sum(r["surplus_paths"] for r in method))
            else:
                stats.update(total_breaches=sum(r["over_count"] for r in method),
                             regional_breaches=sum(r["regions_over_count"]>0 for r in method),
                             outside=sum(r["outside_count"] for r in method),
                             el_breaches=sum(r["el_excess_k"]>1e-7 for r in method))
            scores[scenario][name] = stats
    def summary(vals):
        return dict(mean=fmean(vals), wins=sum(v>1e-8 for v in vals),
                    ties=sum(abs(v)<=1e-8 for v in vals), losses=sum(v< -1e-8 for v in vals))
    by_seed = [fmean(a[s]["candidate"]["score"]-a[s]["reference"]["score"] for s in SCENES)
               for a in snapshots]
    worst = [min(a[s]["candidate"]["score"] for s in SCENES)
             -min(a[s]["reference"]["score"] for s in SCENES) for a in snapshots]
    return dict(disclaimer=DISCLAIMER, source_hashes=start, study=key,
                development_seeds=[seeds[0],seeds[-1]], runs=len(candidate_scores),
                decisions=sum(len(a[s]) for a in snapshots for s in SCENES),
                max_checked_lp_gap_k=max(gaps),scores=scores,program=summary(by_seed),
                difference_of_minima=summary(worst))


def main():
    if not __debug__:
        raise RuntimeError("Development QA requires assertions")
    cli = argparse.ArgumentParser()
    cli.add_argument("study",choices=["both",*SAMPLES],default="both",nargs="?")
    cli.add_argument("--write",action="store_true")
    args = cli.parse_args()
    print(DISCLAIMER)
    for key in SAMPLES if args.study=="both" else [args.study]:
        report = check(key)
        path = HERE/(key+".json")
        body = json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n"
        if args.write:
            path.write_bytes(body.encode())
        assert path.read_text(encoding="utf8")==body, "Reproduction differs"
        print(key,report["runs"],report["decisions"],report["program"],flush=True)


if __name__=="__main__":
    main()
