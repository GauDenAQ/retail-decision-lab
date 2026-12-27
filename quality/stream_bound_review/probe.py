"""Fault injection at the data, solver, CLI and JSON boundaries. No archive writes."""
import argparse
from copy import deepcopy
import json
import subprocess
import sys
from unittest.mock import patch
from . import AUTHOR, NOTICE, ROOT, need
from .review import pinned, read, stream, verify_case


def probes():
    pinned()
    from research.stream_bound import audit, trial, packing, integer
    first = read((AUTHOR/"development.jsonl").read_bytes().splitlines()[0])
    case = (17,1000,250)
    d = stream.build_block(0,250,17,50)[0]
    j = first["blocks"][0]["picks"]["v0"][0]
    i = int(d["id"][j])
    need(i==61 and bool(d["consent"][i]) and d["recent"][i]<2,"witness")
    results = {}
    original = trial.observed
    for key in ("consent","recent","days","value"):
        calls = []
        def changing(start,count,seed):
            data = original(start,count,seed)
            calls.append(start)
            if len(calls)==5:
                need(start==0,"second pass alignment")
                if key=="consent":
                    data[key][i]=False
                elif key=="recent":
                    data[key][i]=3
                elif key=="days":
                    data[key]=[]
                else:
                    data[key][j]+=1
            return data
        with patch.object(trial,"observed",changing):
            try:
                record=trial.run(*case)
            except ValueError as exc:
                results[key]=dict(rejected=True,reason=str(exc))
            else:
                results[key]=dict(rejected=False,record_unchanged=record==first,
                                  still_chosen=j in record["blocks"][0]["picks"]["v0"],
                                  clean_source_audit_passed=not audit.audit(record))
    fake = deepcopy(first)
    fake["v0_float_k"]["objective"]+=9e-8
    results["float_9e_8"] = dict(rejected=bool(audit.audit(fake)))
    try:
        verify_case(fake,case,replay=False,relax=False)
    except ValueError as exc:
        need(str(exc)=="v0 floating totals","float check")
    else:
        raise AssertionError("reviewer accepted altered objective")
    # Inject an upstream failure with rows. The policy must not silently report it as normal.
    solve = stream.model.solve
    def failed(*args):
        ans = solve(*args)
        ans["status"]="INFEASIBLE"
        return ans
    with patch.object(stream.model,"solve",failed):
        try:
            picks,_,_=packing.solve(d,integer.Block.load(d),[15,37,55,625000])
        except (RuntimeError,ValueError):
            results["bad_solver_status"]=dict(rejected=True)
        else:
            results["bad_solver_status"]=dict(rejected=False,accepted_picks=len(picks))
    proc = subprocess.run([sys.executable,"-B","-X","utf8","-m","research.stream_bound",
                           "--run","17","1000","250","--run","59","1000","250"],
                          cwd=ROOT,timeout=25,capture_output=True,encoding="utf8")
    repeat = dict(rejected=proc.returncode!=0,code=proc.returncode)
    if proc.returncode==0:
        repeat["seed"]=read(proc.stdout)["rows"][0]["seed"]
    results["duplicate_run"]=repeat
    pinned()
    return dict(disclaimer=NOTICE,case=list(case),local_customer=i,offer=j,tests=results,
                pass_gate=all(entry["rejected"] for k,entry in results.items() if k!="float_9e_8"))


def main():
    cli=argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("--gate",action="store_true",help="Exit 1 for unhandled faults")
    args=cli.parse_args()
    out=probes()
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return int(args.gate and not out["pass_gate"])


if __name__=="__main__":
    raise SystemExit(main())
