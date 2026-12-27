"""Six paired single-worker processes, with a separate read-only verification command."""
import argparse
import json
import subprocess
import sys
import time

from . import HERE,DEV,NOTICE,require
from .journal import plan,digest,same,canonical,store
from .guard import unique_options

MANIFEST = HERE/"plans.json"


def cases(pin):
    obj = json.loads(MANIFEST.read_bytes())
    require(digest(obj)==pin and set(obj)=={"disclaimer","cases"} and obj["disclaimer"]==NOTICE,
            "unexpected frozen plan")
    for spec,key in zip(obj["cases"],DEV,strict=True):
        p = plan(*key)
        require(same(spec,dict(name=f"dev_{key[0]}_{key[2]}",plan=p,sha256=digest(p))),
                "plan mismatch")
    return obj["cases"]


def child(spec,anchor=None):
    p,name = spec["plan"],spec["name"]
    mode = "run" if anchor is None else "check"
    argv = [sys.executable,"-B","-X","utf8","-m","research.stream_scale",mode,
            "--name",name,"--plan-sha256",spec["sha256"]]
    if anchor is None:
        for k in ("n","seed","block","seconds","memory_mib","disk_mib"):
            argv += ["--"+k.replace("_","-"),str(p[k])]
    else:
        argv += ["--head",anchor]
    start = time.perf_counter()
    proc = subprocess.run(argv,capture_output=True,encoding="utf8",cwd=HERE.parents[1],check=False)
    elapsed = time.perf_counter()-start
    require(proc.returncode==0,proc.stdout[-600:]+proc.stderr[-600:])
    out = json.loads(proc.stdout)
    require(out["ok"] and out["complete"] and out["checked"]==(anchor is not None)
            and out["plan_sha256"]==spec["sha256"] and out["name"]==name,"child status")
    out["elapsed_s"] = round(elapsed,6)
    return out


def summary(spec,run,check):
    require(run["head"]==check["head"] and same(run["result"],check["result"])
            and run["bytes"]==check["bytes"] and run["steps"]==check["steps"],"check disagreement")
    def metrics(record):
        return {k:record[k] for k in ("wall_s","cpu_s","elapsed_s","lp_s","peak_mib")}
    return dict(disclaimer=NOTICE,name=spec["name"],head=run["head"],plan_sha256=spec["sha256"],
                bytes=run["bytes"],steps=run["steps"],run=metrics(run),check=metrics(check),
                result=check["result"])


def batch(pin,readonly):
    for spec in cases(pin):
        name = spec["name"]
        path = HERE/(name+".json")
        if readonly:
            saved = json.loads(path.read_bytes())
            out = child(spec,saved["head"])
            require(saved["name"]==name and saved["plan_sha256"]==spec["sha256"]
                    and saved["disclaimer"]==NOTICE and same(saved["result"],out["result"])
                    and saved["steps"]==out["steps"] and saved["bytes"]==out["bytes"],"summary drift")
        else:
            require(not path.exists(),"existing measurement")
            run = child(spec)
            saved = summary(spec,run,child(spec,run["head"]))
            store(path,canonical(saved))
        print(json.dumps(saved,ensure_ascii=False),flush=True)


def main():
    ap = argparse.ArgumentParser(description=NOTICE,allow_abbrev=False)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--measure",action="store_true")
    group.add_argument("--check",action="store_true")
    ap.add_argument("--plans-sha256",required=True)
    unique_options(ap,sys.argv[1:])
    args = ap.parse_args()
    batch(args.plans_sha256,args.check)


if __name__=="__main__":
    main()
