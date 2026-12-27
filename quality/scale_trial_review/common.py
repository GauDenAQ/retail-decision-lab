"""Strict local JSON, independent manifest and public event format checks."""
import gzip
from hashlib import sha256
import json
import math
import re
from . import ROOT,SRC,HERE,P01,NOTICE,need,DEV,STAGES


def encoded(x):
    return (json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))+"\n").encode()


def tag(x):
    return sha256(encoded(x)).hexdigest()


def same(a,b,key):
    need(encoded(a)==encoded(b),key)


def hexid(x,n=64):
    return type(x) is str and len(set(x))>1 and bool(re.fullmatch("[a-f0-9]{"+str(n)+"}",x))


def safe(path, *, checkout=False):
    need(path.absolute()==path.resolve(),"noncanonical or redirected input")
    # The repository can be checked out below a build cache. Only source
    # files and the pin use a path relative to its root. Trial exports do not.
    for part in (path.relative_to(ROOT) if checkout else path).parts:
        name=part.lower()
        need(name!="private" and not name.endswith((".private",".cache")),"restricted input")


def read(path,compressed=False):
    safe(path, checkout=path == HERE/'source.json')
    size=2**21 if compressed else 2**20
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=size,"missing or oversized record")
    if compressed:
        with gzip.open(path) as inp:
            blob=inp.read(size+1)
    else:
        blob=path.read_bytes()
    need(len(blob)<=size,"expanded record")
    obj=json.loads(blob)
    need(blob==encoded(obj),"noncanonical JSON")
    return obj


def file_hash(path):
    safe(path, checkout=True)
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def sources():
    paths=[ROOT/"requirements.lock",ROOT/"research/stream_scale/NEXT.md",
           ROOT/"research/stream_bound/PROTOCOL.md",SRC/"PROTOCOL.md"]
    paths.extend(ROOT/"src/retail_lab"/k for k in ("__init__.py","world.py","engine.py"))
    for folder in (SRC,ROOT/"projects/P01",ROOT/"research/stream_bound",ROOT/"research/stream_scale",
                   ROOT/"quality/stream_bound_review",ROOT/"quality/stream_scale_review"):
        paths.extend(folder.glob("*.py"))
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in paths}


def verify_pin():
    now=sources()
    same(read(HERE/"source.json"),dict(disclaimer=NOTICE,sources=now),"reviewed version changed")
    return now


def layout(dry):
    sizes=[(1000,250,3),(20000,10000,3),(50000,10000,3)] if dry else [
        (100000,10000,30),(1000000,10000,3),(10000000,10000,1)]
    budgets=[(180,512,16),(600,768,32),(7200,1024,128)]
    return {k:dict(n=n,block=b,count=c,seconds=t,memory_mib=m,disk_mib=d)
            for k,(n,b,c),(t,m,d) in zip(STAGES,sizes,budgets,strict=True)}


def registration(p,pin,dry):
    need(type(dry) is bool and tag(p)==pin and hexid(pin),"registration digest")
    commitment=p["seeds_sha256"]
    need(hexid(commitment) and (commitment==tag(DEV))==dry,"wrong commitment")
    machine=p["machine"]
    need(set(machine)==set("python compiler implementation os release arch logical_cpu ram_mib versions libraries build".split())
         and set(machine["versions"])=={"numpy","scipy","orjson","psutil","threadpoolctl"},"environment schema")
    for k in ("logical_cpu","ram_mib"):
        need(type(machine[k]) is int and machine[k]>0,"machine")
    need(all(type(x) is str and x for x in [*machine["versions"].values(),machine["python"],
                                            machine["implementation"],machine["arch"],machine["os"]]),"versions")
    same(p,dict(schema="P01-trial-1",disclaimer=NOTICE,dry=dry,protocol="RDL-140",
                seeds_sha256=commitment,domain=list(DEV) if dry else [1<<62,1<<63],
                order=list(STAGES),stages=layout(dry),products=50,threads=1,p01=P01,
                sources=verify_pin(),machine=machine,
                primary=dict(condition="G0>0 & 5*G1<=4*G0 & Lpooled>=L0",minimum=20,
                             alpha=[1,20],distribution="hypergeometric")),"registration settings")


def decision(results,dry):
    need(len(results)==(3 if dry else 30),"incomplete sample")
    successes=zero=0
    for r in results:
        g0=r["upper"]["v0"]-r["lower"]["v0"]
        g1=r["upper"]["nested"]-r["lower"]["pooled"]
        need(type(g0) is int and type(g1) is int and min(g0,g1)>=0,"invalid primary gap")
        hit=g0>0 and g1<=4*g0//5 and r["lower"]["pooled"]>=r["lower"]["v0"]
        same([r["hit"],r["g0"],r["g1"]],[hit,g0,g1],"raw comparison")
        successes+=hit
        zero+=g0==0
    if dry:
        return dict(hits=successes,zero=zero,inference=None,confirmed=False)
    # Sum the complement via consecutive hypergeometric mass ratios. No floats in the test.
    K=1<<61
    denom=math.comb(2*K,30)
    term=math.comb(K,30)
    numer=denom
    for i in range(successes):
        numer-=term
        term,rem=divmod(term*(K-i)*(30-i),(i+1)*(K-29+i))
        need(rem==0,"nonintegral probability count")
    return dict(hits=successes,zero=zero,numerator=str(numer),denominator=str(denom),
                p_value=numer/denom,confirmed=successes>=20 and numer*20<=denom)
