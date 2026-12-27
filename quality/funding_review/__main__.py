"""Read only the public evidence. Return 1 for a mismatch or an incomplete proof."""
import os
if __name__=="__main__":
    for key in ("MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","BLIS_NUM_THREADS",
                "NUMEXPR_NUM_THREADS","OMP_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
        os.environ[key]="1"

import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from threadpoolctl import threadpool_info,threadpool_limits

from .inputs import MENU,METHODS,NOTICE,ROOT,SCENES,SEEDS,SRC,check,parse,digest
from .replay import compare,replay
from .stats import statistics

HERE = Path(__file__).parent


def hashes():
    paths = [p for p in SRC.rglob("*") if p.suffix in (".md",".jsonl",".py",".csv",".json")]
    paths += [ROOT/f for f in ("lab.py","projects/P03/funding.py","src/retail_lab/world.py",
                                "requirements.lock","pilots/deposits/population.py",
                                "pilots/deposits/cash.py","pilots/deposits/planner.py")]
    return {f.relative_to(ROOT).as_posix():sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for f in sorted(paths)}


def check_versions():
    # Historical evidence and the added application have separate, exact manifests.
    pins = hashes()
    new = {k:v for k,v in pins.items() if k.startswith("research/funding_stress/verified/")}
    original = {k:v for k,v in pins.items() if k not in new}
    compare(original,parse((HERE/"sha256.json").read_bytes()),"sha256")
    compare(new,parse((HERE/"verified_sha256.json").read_bytes()),"verified sha256")
    return original


def files():
    pins = check_versions()
    a,b = [[parse(line) for line in (SRC/d/"development.jsonl").read_bytes().splitlines()]
           for d in ("","menu")]
    main,menu,bridge = [parse((SRC/f).read_bytes()) for f in
                        ("summary.json","menu/summary.json","bridge/development.json")]
    prefix = "research/funding_stress/"
    core = {name:v for name,v in pins.items() if not name.startswith(prefix) or
            ("/" not in name[len(prefix):] and name.endswith((".py","PROTOCOL.md")))}
    compare(main["source_sha256_lf"],sha256(json.dumps(core,sort_keys=True).encode()).hexdigest())
    compare(menu["main_sha256_lf"],main["source_sha256_lf"])
    compare(main["protocol_sha256_lf"],pins[prefix+"PROTOCOL.md"])
    for sub,doc in (("menu/",menu),("bridge/",bridge)):
        compare(doc["scope_sha256_lf"],pins[prefix+sub+"SCOPE.md"])
        compare(doc["source_sha256_lf"],digest({Path(k).name:v for k,v in pins.items()
                if k.startswith(prefix+sub) and k.endswith(".py")}))
    for f in ("development.csv","development.jsonl"):
        compare(main["files"][f],pins[prefix+f])
    compare(menu["development_sha256_lf"],pins[prefix+"menu/development.jsonl"])
    compare(bridge["inputs_sha256_lf"],dict(fixed=main["files"]["development.jsonl"],
                                           full=menu["development_sha256_lf"]))
    for records in (a,b,bridge["rows"]):
        compare([r["seed"] for r in records],list(SEEDS),"panel")
    for doc in (main,menu,bridge):
        compare(doc["notice"],NOTICE)
    with (SRC/"development.csv").open(encoding="utf-8",newline="") as f:
        reader = csv.DictReader(f)
        for r in a:
            for scene in SCENES:
                for method in METHODS:
                    expected = dict(seed=r["seed"],scenario=scene,method=method,notice=NOTICE,
                                    **r["scenarios"][scene][method])
                    compare(next(reader,None),{k:str(v) for k,v in expected.items()},"CSV")
        check(next(reader,None) is None,"extra row")
    return a,b,main,menu,bridge


def verify():
    with threadpool_limits(limits=1):
        check(all(d["num_threads"]==1 for d in threadpool_info()),"threads")
        a,b,main,menu,bridge = files()
        data = []
        for i,seed in enumerate(SEEDS):
            try:
                data.append(replay(seed,a[i],b[i],bridge["rows"][i]))
            except Exception as ex:
                raise ValueError(f"{seed} {ex}") from ex
        totals = {k:sum(r["verification"][k]["split_examined"] for r in b) for k in MENU}
        compare(menu["split_examined"],totals)
        results = statistics(data,main,menu,bridge)
        check_versions()
        return dict(notice=NOTICE,development_seeds=[min(SEEDS),max(SEEDS)],
                    fixed_feasible=sum(r["valid"] for r in data),
                    fixed_rows=len(data)*len(METHODS)*len(SCENES),menu_candidates=totals,
                    max_abs_error_fixed=max(r["max_error"] for r in data),**results)


if __name__=="__main__":
    try:
        check(len(sys.argv)==1,"no parameters")
        report = verify()
        compare(parse((HERE/"evidence.json").read_bytes()),report,"review evidence",1e-6)
        print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    except Exception as ex:
        print(json.dumps(dict(notice=NOTICE,error=str(ex)),ensure_ascii=False))
        sys.exit(1)
