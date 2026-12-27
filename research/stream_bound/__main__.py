"""Read-only check or reproducible development run."""
import argparse
import json
import time
from hashlib import sha256
from pathlib import Path
from threadpoolctl import threadpool_limits

from . import HERE,KEYS,NOTICE,require
from .audit import validate, verify
from .trial import run

ARCHIVE = HERE/"development.jsonl"


def peak():
    try:
        import psutil
        info = psutil.Process().memory_info()
        if hasattr(info,"peak_wset"):
            return round(info.peak_wset/(2**20),2)
    except ImportError:
        pass
    try:
        import resource,sys
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/
                     (2**20 if sys.platform=="darwin" else 1024),2)
    except ImportError:
        return None


def metrics(r):
    low = r["schedules"]["v0"]["lower_vnd"]
    high = r["bounds"]["v0"]
    return dict(seed=r["seed"],n=r["n"],blocks=len(r["blocks"]),gap0=high-low,
                gain_pooled=r["schedules"]["pooled"]["lower_vnd"]-low,
                gain_free=r["schedules"]["free"]["lower_vnd"]-low,
                free_prefix_ok=r["schedules"]["free"]["prefix_ok"],
                tighten_shared=high-r["bounds"]["shared"],
                tighten_nested=high-r["bounds"]["nested"],
                **{k:r[k]["gap_vnd"] for k in ("prefix","final")})


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def check_files():
    expected = {"PROTOCOL.md","SCHEMA.md","development.jsonl","ablation.json",
                "__init__.py","__main__.py","audit.py","integer.py","master.py",
                "packing.py","trial.py","tiny.py","ablation.py","test_stream_bound.py"}
    for line in (HERE/"SHA256SUMS").read_text(encoding="utf8").splitlines():
        h,name = line.split("  ")
        require(name in expected and Path(name).name==name and digest(HERE/name)==h,"changed "+name)
        expected.remove(name)
    require(not expected,"manifest incomplete")


def main():
    args = argparse.ArgumentParser(description=NOTICE,allow_abbrev=False)
    mode = args.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build",action="store_true")
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--replay",action="store_true")
    mode.add_argument("--run",nargs=3,type=int,metavar=("SEED","N","BLOCK"))
    cmd = args.parse_args()
    result = dict(disclaimer=NOTICE,unit="VND",ok=False)
    start,cpu = time.perf_counter(),time.process_time()
    try:
        with threadpool_limits(limits=1):
            if cmd.build:
                times,rows = [],[]
                with ARCHIVE.open("x",encoding="utf8",newline="\n") as f:
                    for key in KEYS:
                        t = time.perf_counter()
                        r = run(*key)
                        times.append(round(time.perf_counter()-t,4))
                        validate(r)
                        rows.append(metrics(r))
                        f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n")
                result.update(two_pass_seconds=times,rows=rows)
            elif cmd.run:
                r = run(*cmd.run)
                validate(r)
                result.update(rows=[metrics(r)])
            else:
                check_files()
                rows = [metrics(r) for r in verify(ARCHIVE,cmd.replay)]
                check_files()
                result.update(rows=rows,replay=cmd.replay)
            result["ok"] = True
    except Exception as e:
        result["error"] = f"{type(e).__name__} {e}"
    result.update(wall_s=round(time.perf_counter()-start,3),
                  cpu_s=round(time.process_time()-cpu,3),peak_mib=peak())
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
    return int(not result["ok"])


if __name__=="__main__":
    raise SystemExit(main())
