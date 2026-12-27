"""Independent timed driver. Reads only the portfolio development record."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter, process_time
from unittest.mock import patch

import numpy
import psutil
import scipy
from threadpoolctl import threadpool_info

from dispatch import audit, market, optimizer
from research.portfolio_solver import cases, review, solver
from research.scheduling import solver as challenger
from quality.scheduling_review.proof import require

from . import NOTICE
from .independent import canonical, digest, inspect, stress_value

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AUTHOR = ROOT / "research/portfolio_solver"
RECORD = "ff34a77d228dccfd8a557d3e1c030251a74b2cb6798d3f869a8480e29fcdf0c9"
PROFILES = ("smoke","small","standard")
MODES = ("v0","v1","guard","compare")


def hash_file(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def load_reference():
    raw = (AUTHOR / "development_isolated.json").read_bytes().replace(b"\r\n",b"\n")
    require(sha256(raw).hexdigest() == RECORD,"Measurements changed")
    data = json.loads(raw)
    files = [*AUTHOR.glob("*.py")]
    for folder,names in (
        ("research/scheduling","__init__ blocks certificate digital patterns relaxation solver"),
        ("dispatch","audit market opt_flow opt_model optimizer"),
    ):
        files.extend(ROOT / folder / f"{s}.py" for s in names.split())
    require({p.relative_to(ROOT).as_posix():hash_file(p) for p in files} == data["source"], "Manifest")
    require(data["disclaimer"] == NOTICE and len(data["rows"]) == 51, "Incomplete study")
    return data


def _combined(p, original, seed):
    q = deepcopy(p)
    q["budget"] = p["budget"] * 4 // 5
    q["prior"] = deepcopy(original)
    def order(stream, n):
        return sorted(range(n), key=lambda i: sha256(f"redispatch/{stream}/{seed}/{i}".encode()).digest())
    q["blocked"] = sorted(order("withdraw",p["n"])[:p["n"]*6//100])
    q["staff"][order("staff",len(q["staff"]))[0]]["minutes"] = 0
    return q


def _measure(p, src, target, index, known=None):
    audit.validate(p)
    before = digest(p)
    scores, books, solve, check, counts, dp = {}, {}, {}, {}, {}, {}
    k = index % 4
    reference = optimizer.solve
    # Reverse each worker schedule. Record the actual number of baseline invocations.
    for m in reversed(MODES[k:]+MODES[:k]):
        counts[m] = 0
        def counted(q):
            counts[m] += 1
            return reference(q)
        with patch.object(optimizer,"solve",counted):
            start = perf_counter()
            if m == "v0":
                scores[m] = optimizer.solve(p)
            elif m == "v1":
                scores[m] = challenger.solve(p)
            else:
                scores[m],books[m] = solver.run(p,mode=m,strict=True)
            solve[m] = round(perf_counter()-start,8)
        require(digest(p) == before,"Solver mutation")
    measure = dict(input_sha256=before)
    for m,x in scores.items():
        start = perf_counter()
        audit.audit(p,x)
        if src is not None:
            market.source_check(p,src,x["rows"])
        if m in books:
            review.verify(p,x,books[m],reference=scores["v0"])
        check[m] = round(perf_counter()-start,8)
        if target is None:
            continue
        row = dict(score=x["score"],ceiling=x["ceiling"],strategy=x["strategy"],digest=digest(x))
        if m in books:
            book = books[m]
            dp[m] = inspect(p,x,book,v0=scores["v0"],v1=scores["v1"],optimum=known,
                            mode=m,witnessed=counts[m])
            active = next((j for j in ("grid","pair","sparse") if j in book["solutions"]),None)
            row.update(book["summary"],record_sha256=digest(book),specialist=active,passes=len(book["checks"]))
        measure[m] = row
    if target is None:
        return
    require(counts["v0"] == 1 and counts["v1"] == 0,"Unexpected baseline invocation")
    require(scores["guard"]["score"] == scores["compare"]["score"],"Modes disagree")
    require(digest(p) == before,"Checker mutation")
    if known is not None:
        measure["known_optimum"] = known
    selected = {k:v for k,v in target.items() if k not in ("seconds","verification_s","profile","seed","case")}
    require(canonical(measure) == canonical(selected),"Mismatch with worker evidence")
    out = dict(profile=target["profile"],seed=target["seed"],case=target["case"],input_sha256=before,
               score={m:scores[m]["score"] for m in MODES},dp=dp,calls=counts,
               solve_s=solve,external_s=check,
               proof={m:dict(books[m]["summary"],record_sha256=digest(books[m])) for m in books},
               known=known)
    return out, scores["v0"]["rows"]


def summarize(rows, author):
    results = {}
    for profile in (*PROFILES,"stress"):
        saved = [r for r in author["rows"] if r["profile"] == profile]
        group = [r for r in rows if r["profile"] == profile]
        require(len(saved) == len(group) == (21 if profile == "stress" else 10),"Incomplete profile")
        one = {}
        for m in MODES:
            delta = [r["score"][m]-r["score"]["v0"] for r in group]
            orig = [r["seconds"]["v0"]/r["seconds"][m] for r in saved]
            single = [r["solve_s"]["v0"]/r["solve_s"][m] for r in group]
            with_checks = [(r["solve_s"]["v0"]+r["external_s"]["v0"])/
                           (r["solve_s"][m]+r["external_s"][m]) for r in group]
            check = dict(wins=sum(d>0 for d in delta),ties=delta.count(0),losses=sum(d<0 for d in delta),
                         min_delta=min(delta),max_delta=max(delta),
                         median_ratio=round(median(orig),5),slower=sum(v<1 for v in orig),
                         median_s=round(median(r["seconds"][m] for r in saved),6),
                         max_s=max(r["seconds"][m] for r in saved),
                         median_external_s=round(median(r["verification_s"][m] for r in saved),6))
            if m in ("guard","compare"):
                check.update(proved=sum(r["proof"][m]["basis"]=="optimal" for r in group),
                             v0_called=sum(r["calls"][m] for r in group),
                             specialists=sum(r[m]["specialist"] is not None for r in saved))
            if profile == "stress":
                check["matches"] = sum(r["score"][m] == r["known"] for r in group)
            require(check == author["summary"][profile][m],"Summary mismatch")
            one[m] = dict(original=check,ratio=round(median(single),5),slower=sum(v<1 for v in single),
                          ratio_checked=round(median(with_checks),5),
                          slower_checked=sum(v<1 for v in with_checks),
                          median_s=round(median(r["solve_s"][m] for r in group),6),
                          max_s=max(r["solve_s"][m] for r in group),
                          median_external_s=round(median(r["external_s"][m] for r in group),6))
            if m in ("guard","compare"):
                one[m]["unresolved_proofs"] = [
                    [r["seed"],r["case"]] for r in group if not r["dp"][m]["supported"]]
        results[profile] = one
    return results


def execute():
    process = psutil.Process()
    threads = [t["num_threads"] for t in threadpool_info()]
    require(threads and all(t == 1 for t in threads),"Numerical library thread count")
    reference = load_reference()
    records = []
    start,cpu = perf_counter(), process_time()
    _measure(*market.eligible(7022,"smoke"),None,0)

    def check_one(p, src, profile, seed, case, index, known=None):
        target = reference["rows"][len(records)]
        require((profile,seed,case) == (target["profile"],target["seed"],target["case"]),"Cohort order")
        row, prior = _measure(p,src,target,index,known)
        records.append(row)
        print(profile, seed, case, row["score"]["guard"] - row["score"]["v0"],
              row["proof"]["guard"]["basis"], row["dp"]["guard"], flush=True)
        return prior

    for i, profile in enumerate(PROFILES):
        for seed in range(7201,7206):
            p,src = market.eligible(seed,profile)
            prior = check_one(p,src,profile,seed,"initial",i+seed)
            q = _combined(p,prior,seed)
            check_one(q,src,profile,seed,"combined",i+seed+1)
    for j,(case,p,claimed) in enumerate(cases.stress()):
        known = stress_value(p)
        require(known == claimed,"Wrong stated optimum")
        check_one(p,None,"stress",None,case,j,known)
    require(load_reference() == reference, "Source changed during measurement")
    mem = process.memory_info()
    return dict(disclaimer=NOTICE,source_sha256=RECORD,unit=reference["unit"],
                environment=dict(os=platform.system(),python=platform.python_version(),
                                 numpy=numpy.__version__,scipy=scipy.__version__,blas_threads=threads,
                                 elapsed_s=round(perf_counter()-start,4),cpu_s=round(process_time()-cpu,4),
                                 peak_rss_mib=round(getattr(mem,"peak_wset",mem.rss)/(2**20),2)),
                summary=summarize(records,reference),rows=records)

