"""Execute the reviewed CLI in the current checkout, also with embedded CPython."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TARGET = ROOT / "research/trial_revision"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
BOOT = ("import os,sys,runpy;sys.path[:0]=[os.getcwd(),os.path.abspath('src')];"
        "runpy.run_module('research.trial_revision',run_name='__main__',alter_sys=True)")


def invoke(*argv, raw=None):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", BOOT, *map(str,argv)],
                       cwd=ROOT,input=raw,capture_output=True,timeout=240)
    if p.stderr or not p.stdout:
        raise AssertionError((argv, p.returncode, p.stderr.decode(errors="replace")[:400]))
    o = json.loads(p.stdout)
    if o.get("disclaimer") != NOTICE or type(o.get("verified")) is not bool:
        raise AssertionError((argv, o))
    return p.returncode,o


def main():
    print(NOTICE,sys.version.split()[0],flush=True)
    drift = TARGET/"drift.json"
    corrected = TARGET/"corrected.json"
    original = ROOT/"research/sequential/development.json"
    failed = 0
    for expected,args in (
        (0,["check","--file",TARGET/"golden.json"]),
        (1,["check","--file",TARGET/"forged.json"]),
        (1,["diagnose","--file",original]),
        (0,["diagnose","--file",corrected]),
        (0,["report","--verify","--file",corrected]),
        (0,["drift","--verify","--file",drift])):
        rc,out = invoke(*args)
        if rc!=expected or out["verified"]!=(expected==0):
            failed += 1
        if args[0]=="diagnose" and out.get("invalid_count") != 27*expected:
            failed += 1
        print(args[0],Path(args[-1]).name,rc,out.get("invalid_count"),out.get("error"),
              out.get("edge_null_bands",{}).get("mean"), flush=True)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
