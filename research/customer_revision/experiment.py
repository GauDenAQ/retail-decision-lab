"""Compare original and corrected versions without changing the original frozen records."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from statistics import fmean, stdev

import numpy as np
from scipy.special import stdtrit

from . import NOTICE, VERSION, journey, merchant
from research.journey.experiment import DEV, confirmation
from research.journey.world import CONDITIONS
from research.merchant import trial, METHODS, SCENES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
J = ROOT/"research/journey/evidence"
M = ROOT/"research/merchant"
NAMES = (*METHODS,"perfect")
DEV_PHASE = "development"
PHASES = (DEV_PHASE,"reused")
LOCK = HERE/"SOURCE_LOCK.json"
LABEL = "Hồi cứu sau khi biết kết quả cũ, không phải xác nhận độc lập."


def require(condition,why):
    if not condition:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def sha(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def write_once(path,record):
    text = json.dumps(record,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    with path.open("x",encoding="utf8",newline="\n") as f:
        f.write(text+"\n")


def sources():
    a = read(J/"lock.json")
    require(sha256(trial.canonical(a["body"])).hexdigest()==a["sha256"]==
            "4e51169cc9811c2662371b7f258a837129bd477680863c8bcbe359ac5a3cac42","journey seal")
    require(sha(M/"LOCK.json")=="89cd90d446c5824a8c67c8a7da03e9aa00e6c13b3c53d8b969dae25466c87886",
            "merchant seal")
    for batch in (a["body"]["source_sha256_lf"],read(M/"LOCK.json")["sha256_lf"]):
        for p,h in batch.items():
            require(sha(ROOT/p)==h,"parent drift "+p)
    paths = [HERE/"PROTOCOL.md",*sorted(HERE.glob("*.py")),M/"LOCK.json",J/"lock.json"]
    for phase,mer in (("develop","development"),("confirm","evaluation")):
        paths += [J/phase/"metrics.csv",J/phase/"days.csv",M/f"{mer}.csv",M/f"{mer}_clusters.csv"]
    return dict(disclaimer=NOTICE,revision=VERSION,status=LABEL,
                sha256_lf={p.relative_to(ROOT).as_posix():sha(p) for p in paths})


def verify_lock():
    require(read(LOCK)==sources(),"source seal mismatch")
    return sha(LOCK)


def index(path,*keys):
    out = {}
    with path.open(encoding="utf8",newline="") as f:
        for r in csv.DictReader(f):
            key = tuple(r.pop(k) for k in keys)
            require(key not in out and r.pop("notice" if "notice" in r else "disclaimer")==NOTICE,
                    "duplicated key or missing notice")
            out[key] = r
    return out


def same(left,right,tol=1e-6):
    if type(right) is dict:
        require(type(left) is dict and set(left)==set(right),"fields")
        for k in right:
            same(left[k],right[k],tol)
    elif type(right) is list:
        require(type(left) is list and len(left)==len(right),"length")
        for a,b in zip(left,right):
            same(a,b,tol)
    elif type(right) is float:
        require(type(left) in (int,float) and abs(left-right)<=tol,"numeric mismatch")
    else:
        require(type(left) is type(right) and left==right,"value mismatch")


def contrast(v):
    n = len(v)
    mean,sd = fmean(v),stdev(v)
    width = float(stdtrit(n-1,.975))*sd/sqrt(n)
    return dict(n=n,mean=mean,sd=sd,ci95=[mean-width,mean+width] if sd else None,
                wins=sum(x>1e-8 for x in v),ties=sum(abs(x)<=1e-8 for x in v),
                losses=sum(x< -1e-8 for x in v),lo=min(v),hi=max(v))


def journey_row(seed,position,book,headers):
    rows = {}
    for sc in CONDITIONS:
        before = journey.old.run(seed,sc)
        after = journey.revised(before)
        require(not journey.audit(after),"journey audit")
        require(after["decisions"]==before["decisions"],"journey decisions")
        key = (str(position),sc)
        header = headers.pop(key)
        require(header["seed"]==str(seed),"journey seed")
        for name,metrics in before["methods"].items():
            archived = book.pop((*key,name))
            same({k:json.loads(v) for k,v in archived.items()},metrics,1.1e-8)
            require(int(header[name])==metrics["score"],"journey score")
            same(after["methods"][name],metrics,0.)  # No empty booking on the locked panels.
        rows[sc] = dict(scores={k:v["score"] for k,v in after["methods"].items()},
                        outside=[r["methods"]["candidate"]["reallocated"] for r in (before,after)],
                        plan_sha256=sha256(trial.canonical(after["decisions"])).hexdigest())
    return dict(seed=str(seed),branches=rows)


def merchant_row(seed,book,clusters):
    before,after,filt = merchant.compare(seed)
    require(not merchant.audit(after),"merchant audit")
    header = clusters.pop((str(seed),))
    require(header["actions_hash"]==before["actions_hash"],"old actions")
    rows = {}
    for sc in SCENES:
        a,b = (r["worlds"][sc] for r in (before,after))
        require(a["perfect"]==b["perfect"],"clairvoyant drift")
        same(b["methods"]["perfect"],a["methods"]["perfect"],0.)
        same(b["daily"]["perfect"],a["daily"]["perfect"],0.)
        rows[sc] = {}
        for k in NAMES:
            item = book.pop((str(seed),sc,k))
            old = before["choices"][k] if k!="perfect" else a["perfect"]
            new = after["choices"][k] if k!="perfect" else b["perfect"]
            require(item.pop("plan_hash")==sha256(bytes(old)).hexdigest(),"archived plan")
            for i in range(7):
                require(int(item.pop(f"offer_{i}"))==old.count(i),"package totals")
            base = a["methods"][k]
            require(set(item)==set(base) and all(abs(float(item[t])-base[t])<=1e-6 for t in base),
                    "archived metrics")
            rows[sc][k] = dict(changed=sum(x!=y for x,y in zip(old,new)),
                               **{field:[base[field],b["methods"][k][field]] for field in
                                  ("score","spend","selected","misdirected","active","newly_active")})
        require(abs(float(header[sc])-a["methods"]["candidate"]["score"]+
                    a["methods"]["reference"]["score"])<=1e-6,"archived contrast")
    return dict(seed=seed,branches=rows,old_sha256=before["actions_hash"],new_sha256=after["actions_hash"],
                **filt)


def summarize_merchants(rows):
    result = {}
    for s in (*SCENES,"equal"):
        scenes = SCENES if s=="equal" else (s,)
        changes,methods = {},{}
        for k in NAMES:
            arms = [[r["branches"][sc][k] for sc in scenes] for r in rows]
            old,new = [[fmean(v["score"][i] for v in values) for values in arms] for i in range(2)]
            delta = [y-x for x,y in zip(old,new)]
            changes[k] = (old,new)
            ratios = []
            for i in range(2):
                totals = {f:sum(v[f][i] for a in arms for v in a)
                          for f in ("misdirected","selected","spend","active","newly_active")}
                ratios.append(dict(**totals,misdirected_rate=totals["misdirected"]/totals["selected"]
                                   if totals["selected"] else None))
            methods[k] = dict(before=fmean(old),after=fmean(new),delta=contrast(delta),
                              changed=fmean(a[0]["changed"] for a in arms),totals=ratios)
        gap = [[a-b for a,b in zip(left,right)]
               for left,right in zip(changes["candidate"],changes["reference"])]
        result[s] = dict(methods=methods,old_gap=contrast(gap[0]),new_gap=contrast(gap[1]),
                         change_in_gap=contrast([b-a for a,b in zip(*gap)]))
    return result


def panel(phase):
    require(phase in PHASES,"phase")
    pin = verify_lock()
    dev = phase==DEV_PHASE
    jp,mp = ("develop","development") if dev else ("confirm","evaluation")
    js,ms = list(DEV if dev else confirmation()),trial.seeds(mp)
    require(len(js)==len(ms)==(12 if dev else 100) and len(set((*js,*ms)))==2*len(js),"cohorts")
    jbook = index(J/jp/"metrics.csv","index","scenario","method")
    headers = index(J/jp/"days.csv","index","scenario")
    jobs = [journey_row(seed,i,jbook,headers) for i,seed in enumerate(js)]
    require(not jbook and not headers,"leftover journey records")
    mbook = index(M/f"{mp}.csv","seed","scene","method")
    clusters = index(M/f"{mp}_clusters.csv","seed")
    sales = [merchant_row(seed,mbook,clusters) for seed in ms]
    require(not mbook and not clusters,"leftover merchant records")
    results = summarize_merchants(sales)
    primary = [row["branches"]["base"]["scores"] for row in jobs]
    totals = contrast([v["candidate"]-v["rolling"] for v in primary])
    require(verify_lock()==pin,"changed during run")
    return dict(disclaimer=NOTICE,revision=VERSION,status=LABEL,phase=phase,lock_sha256_lf=pin,
                journey=dict(unit="lượt hoàn tất tăng thêm / 180 hồ sơ / 7 ngày",rows=jobs,
                             unchanged=True,before=totals,after=totals),
                merchant=dict(unit="nghìn đồng / 320 hộ / 90 ngày",rows=sales,summary=results,
                              filtered_cells=sum(r["filtered_cells"] for r in sales),
                              filtered_k=sum(r["filtered_k"] for r in sales)))

