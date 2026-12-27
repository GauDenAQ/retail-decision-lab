"""python -m research.trial_revision {check,check-run,diagnose,report,drift}"""

import argparse
import json
from pathlib import Path
import sys

from threadpoolctl import threadpool_limits

from . import NOTICE
from .correction import corrected, identity
from .records import HERE, compare, load, one, parse, require, run_folder


class Parser(argparse.ArgumentParser):
    def error(self,message):
        raise ValueError(message)


def options(argv):
    parser=Parser(description=NOTICE,allow_abbrev=False)
    commands=parser.add_subparsers(dest="task",required=True)
    commands.add_parser("check",allow_abbrev=False).add_argument("--file",type=Path)
    commands.add_parser("check-run",allow_abbrev=False).add_argument("--folder",type=Path,required=True)
    commands.add_parser("diagnose",allow_abbrev=False).add_argument("--file",type=Path,required=True)
    for key in ("report","drift"):
        task=commands.add_parser(key,allow_abbrev=False)
        task.add_argument("--save",action="store_true",help="Create the package artifact once")
        task.add_argument("--verify",action="store_true",help="Check a saved artifact")
        if key=="drift":
            task.add_argument("--portable",action="store_true",help="Check the recorded noise grid and list differing raw digests")
        task.add_argument("--file",type=Path,help="Read an alternative artifact when verifying")
    flags=[a.split("=",1)[0] for a in argv if a.startswith("--")]
    require(len(flags)==len(set(flags)),"duplicate option")
    result=parser.parse_args(argv)
    if result.task in ("report","drift"):
        require(result.verify != result.save,"choose exactly one of --verify or --save")
        require(result.verify or result.file is None,"--file requires --verify")
        require(result.verify or not getattr(result,"portable",False),"--portable requires --verify")
    return result


def diagnose(path):
    """Only compare RDL-57 aggregate statistics with their verified revision."""
    obj=parse(load(path,2**21))
    require(type(obj) is dict and obj.get("disclaimer")==NOTICE,"report header")
    if "payload" in obj:
        require(identity(obj["payload"])==obj["sha256"],"report fingerprint")
        obj=obj["payload"]
    require(obj["disclaimer"]==NOTICE,"payload header")
    ref=corrected()
    incorrect=[]
    for part in ("methods","differences"):
        for case,table in ref[part].items():
            for name,metrics in table.items():
                for metric,expected in metrics.items():
                    key=".".join([part,case,name,metric])
                    actual=obj[part][case][name][metric]
                    if expected["se"]==0 and (actual["se"]!=0 or actual["ci95"] is not None):
                        incorrect.append(key)
                        actual.update(se=0.,ci95=None)  # local copy, only for the remaining comparisons
        compare(obj[part],ref[part],part,0.)
    return dict(disclaimer=NOTICE,scope="RDL-57 aggregates only",verified=not incorrect,
                statistics=ref["statistics"],invalid_count=len(incorrect),invalid=incorrect)


def artifact(args):
    from .drift import measure
    report=args.task=="report"
    filename="corrected.json" if report else "drift.json"
    path=args.file if args.file is not None else HERE/filename
    if args.save:
        require(not path.exists() and not path.is_symlink(),"refuse overwrite")
    else:
        old=parse(load(path,2**21))
        require(type(old) is dict and set(old)=={"sha256","payload","disclaimer"}
                and old["disclaimer"]==NOTICE and identity(old["payload"])==old["sha256"],
                "artifact integrity")
    portable=getattr(args,"portable",False)
    mismatches=[]
    current=corrected() if report else (measure(discrepancies=mismatches) if portable else measure())
    if args.save:
        old=dict(disclaimer=NOTICE,payload=current,sha256=identity(current))
        raw=json.dumps(old,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n"
        with path.open("xb") as stream:
            stream.write(raw.encode("utf8"))
        old=parse(load(path,2**21))
        require(identity(old["payload"])==old["sha256"],"serialization mismatch")
    # Regenerate from fixed source. Independently verify the public hash too.
    comparable=current
    if mismatches:
        by_seed={d["seed"]:d["reference"] for d in mismatches}
        comparable=dict(current,traces=[
            dict(row,noise_hash=by_seed.get(row["seed"],row["noise_hash"]))
            for row in current["traces"]])
    compare(old["payload"],comparable,tol=0. if report else 1e-10)
    brief=(dict(changed=len(current["changed"]),statistics=current["statistics"])
           if report else dict(edge_null_bands=current["primary"],seeds=len(current["traces"])))
    if portable:
        brief.update(noise_check="portable-grid",differing_raw_digests=mismatches)
    return dict(disclaimer=NOTICE,task=args.task,posthoc=True,created=args.save,
                verified=True,sha256=old["sha256"],**brief)


def main(argv=None):
    try:
        opts=options(sys.argv[1:] if argv is None else argv)
        with threadpool_limits(limits=1):
            if opts.task=="check":
                response=one(load(opts.file) if opts.file is not None else sys.stdin.buffer.read(65537))
                response["verified"]=True
            elif opts.task=="check-run":
                response=run_folder(opts.folder)
            elif opts.task=="diagnose":
                response=diagnose(opts.file)
            else:
                response=artifact(opts)
        print(json.dumps(response,allow_nan=False,ensure_ascii=False))
        return 0 if response.get("verified",True) else 1
    except (OSError,TypeError,ValueError,KeyError,IndexError,AttributeError,ArithmeticError,
            RuntimeError,RecursionError) as exc:
        print(json.dumps(dict(disclaimer=NOTICE,verified=False,error=str(exc)[:250]),
                         ensure_ascii=False))
        return 1


if __name__=="__main__":
    raise SystemExit(main())

