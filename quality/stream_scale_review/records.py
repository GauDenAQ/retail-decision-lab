"""Validate external pins, reports and compressed ledgers without importing stream_scale."""
from hashlib import sha256
import gzip
import json
import math
from . import SRC, DEV, NOTICE, MANIFEST, PLAN, need, S
from quality.stream_bound_review.review import read, same, pinned, SOURCE, CASES


def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def hash_of(obj):
    return sha256(encoded(obj)).hexdigest()


def lf(file):
    return file.read_bytes().replace(b"\r\n",b"\n")


def lock():
    pinned()
    manifest=lf(SRC/"SHA256SUMS")
    need(sha256(manifest).hexdigest()==MANIFEST,"RDL-134 manifest")
    seen=set()
    for line in manifest.decode().splitlines():
        tag,key=line.split("  ")
        path=SRC/key
        need(key not in seen and not path.is_symlink(),"duplicate or symlink")
        seen.add(key)
        blob=path.read_bytes() if key.endswith(".gz") else lf(path)
        need(sha256(blob).hexdigest()==tag,key)
    need(len([x for x in seen if x.endswith(".gz")])==60,"file count")
    plans=lf(SRC/"plans.json")
    need(sha256(plans).hexdigest()==PLAN,"RDL-134 plan pin")
    raw=read(plans)
    need(plans==encoded(raw) and raw["disclaimer"]==NOTICE,"manifest format")
    for key,item in zip(DEV,raw["cases"],strict=True):
        p=identity(key)
        same(item,dict(name=f"dev_{key[1]}_{key[0]}",plan=p,sha256=hash_of(p)),"plan order or identity")
    return raw["cases"]


def identity(key):
    need(key in DEV+CASES,"outside reviewed cases")
    s,n,b=key
    files={"stream_bound":"__init__.py integer.py master.py packing.py trial.py audit.py",
           "stream_scale":"__init__.py journal.py guard.py pipeline.py check.py __main__.py measure.py PROTOCOL.md"}
    hashes={f"{k}/{f}":sha256(lf(SRC.parent/k/f)).hexdigest() for k,v in files.items() for f in v.split()}
    return dict(n=n,block=b,seed=s,products=50,threads=1,schema="P01-scale-v1",scale=S,source=hashes,
                p01=SOURCE,disclaimer=NOTICE,seconds=180,memory_mib=512,disk_mib=16)


def chain(root,key,anchor):
    plan=identity(key)
    count=key[1]//key[2]
    stages=["plan"]+["first"]*count+["prices"]+["second"]*count+["summary"]
    names=[f"{k:06}.json.gz" for k in range(len(stages))]
    same(sorted(p.name for p in root.iterdir()),names,"journal coverage")
    prior="0"*64
    data=[]
    size=0
    for seq,(name,stage) in enumerate(zip(names,stages,strict=True)):
        path=root/name
        need(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**21,"file")
        size+=path.stat().st_size
        with gzip.open(path) as file:
            blob=file.read(2**21+1)
        need(len(blob)<=2**21,"expanded size")
        obj=read(blob)
        need(blob==encoded(obj),"noncanonical JSON")
        body=dict(data=obj["data"],stage=stage,seq=seq,plan_sha256=hash_of(plan),prev=prior,disclaimer=NOTICE)
        prior=hash_of(body)
        same(obj,dict(**body,sha256=prior),"journal links")
        data.append(body["data"])
    same(data[0],plan,"journal plan")
    need(size<=16*2**20 and prior==anchor,"anchor or size")
    return data,size


def archived(key):
    s,n,b=key
    need(key in DEV,"scope")
    name=f"dev_{n}_{s}"
    report=read(lf(SRC/(name+".json")))
    rows,size=chain(SRC/"evidence"/name,key,report["head"])
    for tag in ("run","check"):
        m=report[tag]
        need(all(type(t) is float and math.isfinite(t) and t>=0 for t in m.values())
             and 0<m["peak_mib"]<=512 and m["lp_s"]<=m["wall_s"]<=min(180,m["elapsed_s"])
             and (m["lp_s"]>0)==(tag=="run"),"timing fields")
    same(report,dict(name=name,plan_sha256=hash_of(rows[0]),head=report["head"],result=rows[-1],
                     steps=len(rows),bytes=size,disclaimer=NOTICE,run=report["run"],check=report["check"]),
         "summary report")
    return rows,report
