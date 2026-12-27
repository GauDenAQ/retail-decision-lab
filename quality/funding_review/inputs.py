"""Public development population only. Keep settlement data out of pricing."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from src.retail_lab.world import make_world

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research/funding_stress"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SEEDS = range(4501,4531)
Z = 3650000
MONTHS = (3,6,12)
FIT = (1.12,1.,.82)
BP = (10,20,30)
L = (91,182,365)
Q = (.018,.030,.022)
START = (1,12,24)
CURVES = ((165,190,215),(120,145,170),(205,170,125),(205,230,255))
SCENES = dict(base=(CURVES[0],.08,START,0), lag=(CURVES[0],.08,START,7),
              late=(CURVES[0],.08,(31,31,31),0),stress=((105,130,155),.36,START,7),
              reversal=((235,165,75),.36,START,0))
METHODS = ("keep","uniform","nominal","bucket","dated")
MENU = ("bucket","dated")
WEIGHTS = (.4,.2,.2,.2)
D = tuple((date(2027,m,1)-date(2026,10,1)).days for m in (1,4,10))
LABELS = [(g,m,b) for g in range(12) for m in MONTHS for b in BP]
EMPTY = len(LABELS)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(x, names):
    check(type(x) is dict and set(x)==set(names), f"expected keys {list(names)}")


def parse(raw):
    def unique(pairs):
        result = dict(pairs)
        check(len(result)==len(pairs), "duplicate field")
        return result
    def number(s):
        x = float(s)
        check(np.isfinite(x), "nonfinite")
        return x
    return json.loads(raw, object_pairs_hook=unique, parse_float=number, parse_constant=number)


def digest(x):
    return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),
                             allow_nan=False).encode()).hexdigest()


class Profile:
    def __init__(self,w):
        check(np.array_equal(w["id"],np.arange(8000)), "order")
        i = self.ids = np.flatnonzero(w["consent"] & (w["recent"]<2) & (w["deposit"]>0))
        h,a = w["digital"][i],w["activity"][i]
        self.d = i%30+1
        self.g = 4*w["segment"][i] + 2*(a>.5) + (self.d>15)
        self.p = np.where(a>.82,1.,.26+.4*a+.13*h)
        self.e = .010+.021*h
        def cents(key):
            v = w[key][i]*100
            check(np.all(abs(v-np.rint(v))<1e-5) and np.all(v>=0), "amount")
            return np.rint(v).astype(np.int64)
        self.A,self.B = cents("deposit"),cents("balance")
        self.I4 = np.minimum(self.A*21,self.B*100)
        self.E4 = self.A*100-self.I4
        total = int(self.A.sum())
        check(0 < total < 10**13 and set(self.g)==set(range(12)),"population")
        self.P = total/100
        self.caps = total*np.array([1825,42,60,40],np.int64)
        self.use = np.zeros((EMPTY+1,4),np.int64)
        for j,(g,m,b) in enumerate(LABELS):
            t = MONTHS.index(m)
            mask = self.g==g
            principal = int(self.A[mask].sum())
            self.use[j,0] = principal*D[t]*b + int(mask.sum())*40*Z
            self.use[j,t+1] = 100*principal

    def signature(self):
        meta = (MONTHS,BP,FIT,(42,60,40),Q,L,365,5,.21,60,25,40,CURVES,WEIGHTS,.2,.16)
        h = sha256(digest(meta).encode())
        for v in (self.ids,self.g,self.A,self.B,self.p,self.e,np.tile(D,(len(self.ids),1))):
            a = np.array(v,dtype='<f8' if v.dtype.kind=='f' else '<i8')
            h.update(digest([a.dtype.str,a.shape]).encode())
            h.update(a.tobytes())
        return sha256(h.hexdigest().encode()+self.d.astype('<i8').tobytes()).hexdigest()

    def columns(self,rows,masks=None):
        check(type(rows) is list and len(rows)<=12, "offers")
        last = -1
        ids, bits = [],[0,0,0]
        for row in rows:
            fields(row,("group","months","bp"))
            key = row["group"],row["months"],row["bp"]
            g,m,b = key
            check(all(type(x) is int for x in key) and key in LABELS and g>last, "group or term")
            last = g
            ids.append(LABELS.index(key))
            bits[MONTHS.index(m)] |= 1<<g
            if masks is not None:
                check(b==20,"fixed rate")
        if masks is not None:
            check(type(masks) is list and all(type(x) is int for x in masks)
                  and bits==masks, "masks")
        check(np.all(self.use[ids].sum(axis=0)<=self.caps),"resource cap")
        return ids

    def uniform(self):
        ids = []
        for j in range(4,EMPTY,9):
            if np.all(self.use[ids+[j]].sum(axis=0)<=self.caps):
                ids.append(j)
        return ids


def cohort(seed):
    check(type(seed) is int and seed in SEEDS,"development only")
    w,truth = make_world(8000,seed)
    return Profile(w),truth
