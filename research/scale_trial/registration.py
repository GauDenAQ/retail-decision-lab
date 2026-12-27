"""No seed generation. Only the digest is required for the public registration."""
import hashlib
import importlib.metadata as md
import json
import math
import platform
import re
import sys
import psutil
from threadpoolctl import threadpool_info

from . import HERE,ROOT,VERSION,NOTICE,stream,canonical,digest,same,store,require

LOW = 2**62
HIGH = 2**63
DEV = (17,42,59)
STAGES = ("100k","1m","10m")


def hexid(value,length=64):
    require(type(value) is str and re.fullmatch("[a-f0-9]{"+str(length)+"}",value)
            and len(set(value))>1,"invalid digest or revision")
    return value


def layout(dry):
    sizes = ((1000,250,3),(20000,10000,3),(50000,10000,3)) if dry else (
             (100000,10000,30),(1000000,10000,3),(10000000,10000,1))
    caps = ((180,512,16),(600,768,32),(7200,1024,128))
    return {s:dict(n=n,block=b,count=k,seconds=t,memory_mib=m,disk_mib=d)
            for s,(n,b,k),(t,m,d) in zip(STAGES,sizes,caps)}


def raw_hash(blob):
    return hashlib.sha256(blob).hexdigest()


def machine():
    libraries = [{k:item.get(k) for k in ("internal_api","version","architecture","threading_layer")}
                 for item in threadpool_info()]
    return dict(python=platform.python_version(),compiler=platform.python_compiler(),
                implementation=sys.implementation.name,os=platform.system(),release=platform.release(),
                libraries=libraries,build=platform.version(),
                arch=platform.machine(),logical_cpu=psutil.cpu_count(),ram_mib=psutil.virtual_memory().total//2**20,
                versions={k:md.version(k) for k in ("numpy","scipy","orjson","psutil","threadpoolctl")})


def sources():
    require(stream._version()==VERSION,"P01 version")
    paths = [ROOT/"requirements.lock",ROOT/"research/stream_scale/NEXT.md",
             ROOT/"research/stream_bound/PROTOCOL.md",HERE/"PROTOCOL.md"]
    paths.extend(ROOT/"src/retail_lab"/k for k in ("__init__.py","world.py","engine.py"))
    for folder in (HERE,ROOT/"projects/P01",ROOT/"research/stream_bound",
                   ROOT/"research/stream_scale",ROOT/"quality/stream_scale_review",
                   ROOT/"quality/stream_bound_review"):
        require(folder.is_dir(),"missing source folder")
        paths.extend(sorted(folder.glob("*.py")))
    return {p.relative_to(ROOT).as_posix():raw_hash(p.read_bytes().replace(b"\r\n",b"\n")) for p in paths}


def build(commitment,dry=False):
    require(type(dry) is bool,"mode")
    if dry:
        require(commitment==digest(DEV),"development commitment")
    else:
        hexid(commitment)
        require(commitment!=digest(DEV),"wrong commitment")
    return dict(schema="P01-trial-1",disclaimer=NOTICE,dry=dry,protocol="RDL-140",
                seeds_sha256=commitment,domain=list(DEV) if dry else [LOW,HIGH],
                order=list(STAGES),stages=layout(dry),products=50,threads=1,p01=VERSION,
                sources=sources(),machine=machine(),
                primary=dict(condition="G0>0 & 5*G1<=4*G0 & Lpooled>=L0",minimum=20,
                             alpha=[1,20],distribution="hypergeometric"))


def freeze(path,commitment,dry=False):
    p = build(commitment,dry)
    store(path,canonical(p))
    return digest(p)


def read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<2**20,"file")
    b = path.read_bytes().replace(b"\r\n",b"\n")
    p = json.loads(b)
    require(b==canonical(p),"noncanonical registration/event")
    return p


def verify(p,pin):
    require(digest(p)==pin,"registration SHA-256 mismatch")
    require(same(p,build(p["seeds_sha256"],p["dry"])),"source, machine or settings drift")


def seeds(p,path):
    if p["dry"]:
        require(path is None,"no external input for rehearsal")
        return DEV
    require(path is not None and path.is_file() and path.stat().st_size<=1024,"missing committed input")
    data = path.read_bytes()
    require(raw_hash(data)==p["seeds_sha256"],"ordered input digest")
    x = json.loads(data)
    require(data==canonical(x) and type(x) is list and len(x)==30
            and all(type(i) is int and LOW<=i<HIGH for i in x) and len(set(x))==30,
            "not exactly 30 distinct ordered integers")
    return tuple(x)


def tail(N,K,n,h):
    require(0<=K<=N and 0<=h<=n<=N,"hypergeometric domain")
    a = sum(math.comb(K,k)*math.comb(N-K,n-k) for k in range(h,n+1))
    return a,math.comb(N,n)


def decision(results,dry):
    require(len(results)==(3 if dry else 30),"incomplete primary sample")
    require(all(type(x["hit"]) is bool and type(x["g0"]) is int and x["g0"]>=0
                and (x["g0"]>0 or not x["hit"]) for x in results),"invalid hit")
    wins = sum(x["hit"] for x in results)
    zero = sum(x["g0"]==0 for x in results)
    if dry:
        return dict(hits=wins,zero=zero,inference=None,confirmed=False)
    n = HIGH-LOW
    a,b = tail(n,n//2,30,wins)
    return dict(hits=wins,zero=zero,numerator=str(a),denominator=str(b),
                p_value=a/b,confirmed=bool(wins>=20 and 20*a<=b))
