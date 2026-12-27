"""Public registration and private execution use separate commands."""
import argparse
import json
from pathlib import Path
import sys
import time
from tempfile import TemporaryDirectory
from threadpoolctl import threadpool_limits,threadpool_info

from research.stream_scale.guard import unique_options
from research.stream_bound import tiny
from . import HERE,NOTICE,require,digest,canonical,store,START
from .probe import challenge
from . import registration as reg
from .runner import Batch,exclusive

PUBLIC = HERE/"registration.json"
PRIVATE = HERE/"private"


def cli():
    root = argparse.ArgumentParser(description=NOTICE,allow_abbrev=False)
    s = root.add_subparsers(dest="action",required=True)
    for mode in ("doctor","dry","freeze","status","gate","batch","recover","check"):
        parser = s.add_parser(mode,allow_abbrev=False)
        if mode=="freeze":
            parser.add_argument("--seeds-sha256",required=True)
        if mode in ("status","gate","batch","recover","check"):
            parser.add_argument("--registration-sha256",required=True)
        if mode in ("gate","batch","recover","check"):
            parser.add_argument("--expect-head",required=True)
        if mode=="gate":
            parser.add_argument("--stage",choices=reg.STAGES,required=True)
            parser.add_argument("--git-commit",required=True)
            parser.add_argument("--review-sha256",required=True)
        if mode in ("batch","check"):
            parser.add_argument("--seeds",required=True,type=Path)
        if mode=="batch":
            parser.add_argument("--count",type=int,default=30)
            parser.add_argument("--max-new",type=int)
        if mode=="recover":
            parser.add_argument("--case-head",required=True)
        if mode=="status":
            parser.add_argument("--details",action="store_true")
    return root


def doctor():
    with TemporaryDirectory(dir=HERE) as tmp:
        probe = Path(tmp)/"record"
        store(probe,b"ok")
        require(probe.read_bytes()==b"ok","atomic publish")
    return dict(disclaimer=NOTICE,machine=reg.machine(),sources=reg.sources(),
                exact=[tiny.experiment(seed) for seed in reg.DEV],r139=challenge())


def dry():
    p = reg.build(digest(reg.DEV),True)
    pin = digest(p)
    with TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp)
        with exclusive(root):
            b = Batch(root,p,pin)
            for stage in reg.STAGES:
                b.approve(stage,digest("development only")[:40],digest("exercise"))
                if stage=="100k":
                    b.batch(steps=3)
                    b = Batch(root,p,pin,b.head)
                    require(b.state.mode=="PAUSED","exercise interruption")
                b.batch()
                b.certify()
                b = Batch(root,p,pin,b.head)
            return dict(**b.status(),cases=b.state.runs,layout=p["stages"],
                        history=[e["kind"] for e in b.history],machine=p["machine"],
                        rechecks={e["stage"]:e["data"]["timing"] for e in b.history
                                  if e["kind"]=="CHECKED"},
                        interruptions=[e["data"] for e in b.history if e["kind"]=="PAUSE"])


def command(a):
    if a.action=="doctor":
        return doctor()
    if a.action=="dry":
        return dry()
    if a.action=="freeze":
        pin = reg.freeze(PUBLIC,a.seeds_sha256)
        return dict(disclaimer=NOTICE,registration=pin,opened=False)
    p = reg.read(PUBLIC)
    require(p.get("dry") is False and digest(p)==a.registration_sha256,"registration mismatch")
    with exclusive(PRIVATE):
        b = Batch(PRIVATE,p,a.registration_sha256,getattr(a,"expect_head",None))
        if a.action=="gate":
            if a.stage=="100k" and b.state.mode=="NEW":
                doctor()
            b.approve(a.stage,a.git_commit,a.review_sha256)
        elif a.action=="batch":
            b.batch(a.seeds,a.count,a.max_new)
        elif a.action=="recover":
            b.recover(a.case_head)
        elif a.action=="check":
            b.certify(a.seeds)
        result = b.status()
        if getattr(a,"details",False):
            result["history"] = b.history
            if b.state.mode=="OPEN":
                from research.stream_scale.journal import load
                from . import ZERO
                case = b.case(len(b.state.runs[b.state.stage]))
                files = sorted(case.glob("*.json.gz"))
                result["observed_case_head"] = load(files[-1])["sha256"] if files else ZERO
        return result


def main():
    parser = cli()
    unique_options(parser,sys.argv[1:])
    a = parser.parse_args()
    try:
        with threadpool_limits(limits=1):
            require(all(x["num_threads"]==1 for x in threadpool_info()),"unexpected thread count")
            startup = time.perf_counter()-START
            out = command(a)
        ok = out.get("mode")!="FAILED"
        print(canonical(dict(out,ok=ok,startup_s=startup,command_s=time.perf_counter()-START)).decode("utf8"),end="")
        return int(not ok)
    except (Exception,KeyboardInterrupt) as exc:
        print(json.dumps(dict(disclaimer=NOTICE,ok=False,error=type(exc).__name__,
                              reason=str(exc) if type(exc) is ValueError and not any(
                                  c.isdigit() for c in str(exc)) else "see status or local logs"),
                         ensure_ascii=False))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
