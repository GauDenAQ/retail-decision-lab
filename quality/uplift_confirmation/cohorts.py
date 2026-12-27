"""Narrow post-hoc diagnosis of two raw history signatures observed on Ubuntu."""

import io
import platform
import sys
import numpy as np

from .inputs import HERE, NOTICE, need,read,sha
from .panel import build,signature

PARTS=("train","validation","target")
SPECIAL={
 (4078390027,0):(71,10573,"68e3bd184462cf21e53616b11501fd94fd714e90c7f05c95740a0e790339ae4f",
                 "3bd1644905dee902b7f2d55d7592b8844545d5116f8895dd583eea91fc725876"),
 (3966525580,1):(97,2621,"e9748016ffa32f736e70513014644f962be8e1fadb284519c5b9986c37ceb9ff",
                 "4315fad27aff78981c74189bf89ab54999e54fc6f20f5c815bd94ef1b7c5b26d")
}
FIELDS=("day","level","decline","uid","digital","consent","segment","recent","spend")
MEASUREMENTS=("level","decline","digital")
FILE=HERE/"history-win310.npz"
SIZE=376194
DIGEST="1b47f66c1aa93dbba29a26cbf85fc8f8561bba3e2a185fe35432dbcd0895d7de"
EPS=8*2.**-53


def write():
    need(sys.platform=="win32" and platform.python_version()=="3.10.7" and
         np.__version__=="2.2.6","Expected original platform")
    rows=read()[0]
    archive={"notice":np.asarray(NOTICE)}
    for (seed,period),(idx,n,exact,_) in SPECIAL.items():
        x,_=build(seed,period)
        need(rows[idx]["seed"]==seed and x.n==n and
             x.digest==exact==rows[idx]["inputs"][PARTS[period]],"Reference cohort changed")
        for name in FIELDS:
            archive[f"r{idx}_{name}"]=np.asarray(x.raw[name])
    out=io.BytesIO()
    np.savez_compressed(out,**archive)
    raw=out.getvalue()
    need(len(raw)==SIZE and sha(raw)==DIGEST,"Changed NPZ bytes")
    with FILE.open("xb") as f:
        f.write(raw)
    print(len(raw),sha(raw))


def reference(key):
    idx,n,exact,_=SPECIAL[key]
    need(FILE.stat().st_size==SIZE,"History file size")
    raw=FILE.read_bytes()
    need(len(raw)==SIZE and sha(raw)==DIGEST,"History file digest")
    names={f"r{i}_{name}" for i,*_ in SPECIAL.values() for name in FIELDS}|{"notice"}
    with np.load(io.BytesIO(raw),allow_pickle=False) as archive:
        need(len(archive.files)==len(names) and set(archive.files)==names and
             archive["notice"].item()==NOTICE,"History schema")
        data={k:archive[f"r{idx}_{k}"] for k in FIELDS}
    need(data["level"].shape==(n,) and signature(data)==exact,"History signature")
    return data


def compare(raw,expected,*,verbose=False):
    """Compare original bit patterns, including the missing mask. Never edit raw."""
    need(set(raw)==set(expected)==set(FIELDS),"History fields")
    copy=dict(raw)
    changes=[]
    for field in FIELDS:
        a,b=np.asarray(raw[field]),np.asarray(expected[field])
        need(a.shape==b.shape and a.dtype==b.dtype,"History schema "+field)
        if a.tobytes()==b.tobytes():
            continue
        if field not in MEASUREMENTS:
            if verbose:
                print("Rejected exact field",field,np.flatnonzero(a!=b)[:10].tolist(),flush=True)
            raise ValueError("History exact field "+field)
        need(a.dtype==np.float64 and np.array_equal(np.isnan(a),np.isnan(b)),
             "History mask "+field)
        positions=np.flatnonzero(a.view(np.uint64)!=b.view(np.uint64))
        for index in positions[:8]:
            old=float(b[index])
            new=float(a[index])
            changes.append(dict(field=field,row=int(index),uid=int(expected["uid"][index]),
                                reference=old.hex(),local=new.hex(),error=abs(old-new)))
            if verbose:
                print("History cell",changes[-1],flush=True)
        need(len(positions)==1 and np.isfinite(a[positions]).all() and
             np.all(abs(a[positions]-b[positions])<=EPS),"History numeric change "+field)
        if field=="digital":
            need(np.array_equal(a>=.5,b>=.5),"History digital stratum")
        copy[field]=b
    need(len({d["row"] for d in changes})<=1,"History row count")
    return signature(copy),changes


def check(x,record,period,*,verbose=False):
    part=PARTS[period]
    key=record["seed"],period
    label="Inputs."+part
    need(signature(x.raw)==x.digest,label+" modified")
    declared=record["inputs"][part]
    if key not in SPECIAL:
        need(x.digest==declared,label+" mismatch")
        return x.digest
    idx,n,exact,ubuntu=SPECIAL[key]
    need(n==x.n and exact==declared,label+" record")
    ref=reference(key)
    restored,changes=compare(x.raw,ref,verbose=verbose)
    need(restored==exact,label+" reference mismatch")
    if x.digest==exact:
        need(not changes,label+" unexpected bit change")
        return x.digest
    need(sys.platform=="linux" and x.digest==ubuntu and changes,label+" unknown signature")
    if verbose:
        print("Verified historical signature",idx,part,x.digest,restored,flush=True)
    return restored
