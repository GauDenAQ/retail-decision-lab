"""Validate all development paths and summaries. RDL-57 code is never imported."""

from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import expm1, fsum, log, sqrt
from pathlib import Path
from statistics import stdev

import lab  # noqa: F401
import numpy as np
from retail_lab.world import make_world

from .p12 import (NOTICE, DEFAULT, PROFILES, enumerate_portfolio, expected_data, menu, number, require)
from .paths import NEW, OLD, WORLDS, boundaries, expected, replay, stages
from quality.portability.values import check_noise, require_exact, noise

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = ROOT/"research/sequential"
PIN = {
    "configs/profiles.json":"606307858ae2345578257b2b779f841ea220dee2333fdf4cb29f315f1e0ecb55",
    "research/sequential/SHA256SUMS":"3b72357e742dcbd975d1c42ec79228a1bef6d26c19528c1ef88e964b3cbd2ba8",
    "projects/P12/audit.py":"f4d8695b30db64929b63c252981e2ccc194910e30e3515c1a9bd9ac8659694df",
    "projects/P12/README.md":"9a6e3336dcdd5ace68f59fa9e3e2ddc38508b63760e4474f9608b8013ae6fe5e",
    "lab.py":"5817a6555c30c37e2c1947b66c6fa263d09a02f907dc2336e9732471bdb04b96",
}
NAMES = NEW+OLD
SEEDS = range(5201,5231)
R = 10_000
PAIRS = (("peek","adjacent"),("adjacent","fixed"),("adjacent","bonf"),
         ("fixed","v1_neyman"),("adjacent","v1_opt"),("guard","adjacent"))
FIELDS = ("fwer wrong power harm missed early pairs unused days spent_k profit_k regret_k "
          "trial_loss_k selection_loss_k during_k release_0 release_1 release_2").split()
FLAGS = {"fwer","harm","missed","early","wrong","release_0","release_1","release_2"}


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def close(x,y,label,tol=1e-8):
    require(number(x) and number(y) and abs(x-y) <= tol, f"{label} {x} != {y}")
    return abs(x-y)


def read():
    for file, h in PIN.items():
        require(digest(ROOT/file) == h, "changed "+file)
    for item in (ORIGIN/"SHA256SUMS").read_text("utf8").splitlines():
        h,file = item.split()
        require(digest(ORIGIN/file) == h, "changed "+file)
    require(json.loads((ROOT/"configs/profiles.json").read_bytes())==PROFILES,"profile sizes")
    saved = json.loads((ORIGIN/"development.json").read_bytes())
    for file,h in saved["sources"].items():
        require(digest(ROOT/file) == h, "source "+file)
    return saved


def allocate(d):
    # Exact variance minimum by spend. Store only the best prefix at equal price.
    states = {0:(Fraction(0),())}
    for g,c in enumerate(d["capacity"]):
        new = {}
        for n in range(20,241,20):
            if not c or n>28*c:
                continue
            cost = n*(g+1)+(4+2*g)*(-(-n//c))
            risk = Fraction(2*(d["traffic"][g]*(4+3*g))**2,n)
            for used,(value,path) in states.items():
                price = used+cost
                if price>950:
                    continue
                option = value+risk, path+(n,)
                if price not in new or option < new[price]:
                    new[price] = option
        states = new
    return min((v,p,path) for p,(v,path) in states.items())[2] if states else (0,0,0)


def rounds(d,groups,name):
    looks = 2 if name=="v1_interim" else 1
    options = [sorted(k for k in m if k[1] in (0,looks)) for m in groups]
    idx = [0,0,0]
    budget = 950
    while True:
        offers = []
        for g,items in enumerate(options):
            j = idx[g]
            if j+1 == len(items):
                continue
            extra = groups[g][items[j+1]][0]-groups[g][items[j]][0]
            if extra > budget:
                continue
            weight = Fraction(1)
            if name == "v1_neyman":
                cost = g+1 + Fraction(4+2*g,max(1,d["capacity"][g]))
                weight = (d["traffic"][g]*(4+3*g))**2/cost
            offers.append((weight/(j+1)**2,-g,extra))
        if not offers:
            return tuple(a[j] for a,j in zip(options,idx))
        _,minus_g,extra = max(offers)
        idx[-minus_g] += 1
        budget -= extra


def schedules(d,plans):
    require(set(plans)==set(NAMES),"methods")
    sizes = allocate(d)
    groups = [menu(d,DEFAULT,g) for g in range(3)]
    count,best,_,opt = enumerate_portfolio(groups,950)
    for name,v in plans.items():
        if name in NEW:
            rows = tuple((n,1 if name=="fixed" else min(4,n//20),-(-n//c))
                         for n,c in zip(sizes,d["capacity"]))
        else:
            rows = opt if name=="v1_opt" else rounds(d,groups,name)
        price = sum((g+1)*n+(4+2*g)*days for g,(n,_,days) in enumerate(rows))
        require(set(v)=={"pairs","days","looks","committed_k","variance"} and
                type(v["committed_k"]) is int and price==v["committed_k"]<=950,"commitment")
        for j,k in enumerate(("pairs","looks","days")):
            require(v[k]==[r[j] for r in rows] and all(type(x) is int for x in v[k]), name+" "+k)
        if all(r[0] for r in rows):
            variance = sum(Fraction(2*(a*(4+3*g))**2, r[0]*sum(d["traffic"])**2)
                           for g,(a,r) in enumerate(zip(d["traffic"],rows)))
            close(v["variance"],float(variance),"variance",1e-13)
        else:
            require(v["variance"] is None,"no variance")
    return count,best


def inputs(i):
    require(i in SEEDS,"development only")
    world,_ = make_world(1000,i)
    counts = [int(np.count_nonzero(world["segment"]==g)) for g in range(3)]
    data = expected_data(counts)
    stream = np.random.default_rng(np.random.SeedSequence(i,spawn_key=(57,0)))
    x = stream.standard_normal((R,3,12))
    return data,sha256(x.astype("<f8").tobytes()).hexdigest(),np.pad(
        x.cumsum(axis=-1),((0,0),(0,0),(1,0)))


def moment(v):
    # Multiples of 1/20 for money and 1/3 for power. Exact zero variance.
    z = np.rint(60*v).astype(np.int64)
    require(len(v)==R and np.abs(z).max()<5_000_000 and np.max(np.abs(v*60-z))<1e-7,
            "units or overflow risk")
    total = int(z.sum())
    numerator = R*int(z@z)-total*total
    require(numerator>=0,"negative variance")
    return total/(60*R), numerator/(3600*R*(R-1))


def accumulate(bank,cell,observed,integral,trace=None,other=None):
    if trace is not None:
        require(len(trace)==len(FIELDS),"trace shape")
    for j,field in enumerate(FIELDS):
        if field not in observed:
            require(field=="power" and (trace is None or trace[j] is None),"unexpected omission")
            continue
        v = observed[field]
        theory = integral.get(field)
        if other is not None:
            v = v-other[0][field]
            if theory is not None:
                theory -= other[1][field]
        mu,var = moment(v)
        if trace is not None:
            close(trace[j],mu,"trace "+field,1e-9)
        bank[cell][field].append((mu,var,theory))


def verify_summary(bank,saved):
    roundoff = []
    outside = {}
    totals = 0
    max_spurious = 0.
    checks = 0
    largest = 0.
    require(set(saved)=={k for k,_,_ in bank},"sections")
    for section,items in saved.items():
        require(set(items)=={w for k,w,_ in bank if k==section},"worlds")
        for w,book in items.items():
            require(set(book)=={n for k,scene,n in bank if k==section and scene==w},"comparisons")
            for n,fields in book.items():
                source = bank[section,w,n]
                require(set(fields)==set(source),"metrics")
                for f,row in fields.items():
                    totals += 1
                    label = ".".join((section,w,n,f))
                    samples = source[f]
                    require(len(samples)==len(SEEDS),"missing sample")
                    means,variances,theory = zip(*samples)
                    avg = fsum(means)/30
                    se = sqrt(fsum(variances)/(R*900))
                    expected_fields = dict(mean=avg,se=se,lo_seed=min(means),hi_seed=max(means),
                                           sd_seed=stdev(means))
                    if theory[0] is not None:
                        expected_fields["integral"] = fsum(theory)/30
                    if section=="methods" and f in FLAGS and not avg and not se:
                        expected_fields["zero_upper95"] = -expm1(log(.05)/(30*R))
                    require(set(row)==set(expected_fields)|{"ci95"},label+" keys")
                    for key,x in expected_fields.items():
                        err = close(row[key],x,label+" "+key,1e-8 if f.endswith("_k") else 1e-10)
                        if key=="integral":
                            checks += 1
                            largest = max(err,largest)
                    if not se and row["se"] != 0:
                        require(0<row["se"]<1e-12 and f.endswith("_k"),label+" unexpected variance")
                        roundoff.append(label)
                        max_spurious = max(max_spurious,row["se"])
                    if se and theory[0] is not None:
                        normalized = (avg-expected_fields["integral"])/se
                        if abs(normalized)>1.96:
                            outside[label] = normalized
                    if se or row["se"]:
                        require(type(row["ci95"]) is list and len(row["ci95"])==2,label+" ci95")
                        for i,sign in enumerate((-1,1)):
                            close(row["ci95"][i],avg+sign*1.96*se,label+" interval")
                    else:
                        require(row["ci95"] is None,label+" false precision")
    return dict(statistics=totals, integrals=checks, max_integral_error=largest,
                roundoff=roundoff, max_spurious_se=max_spurious, outside_95=outside)


def verify(saved=None):
    if saved is None:
        saved = read()
    require(saved["disclaimer"]==NOTICE and saved["seeds"]==list(SEEDS)
            and saved["fields"]==FIELDS and saved["trials_per_seed"]==R
            and saved["v1_trials_checked"]==3_600_000,"panel")
    require(saved["worlds"]=={name:dict(effect=[x/20 for x in effects],multiplier=scale,lag=lag)
                              for name,(effects,scale,lag) in WORLDS.items()},"world setup")
    close(saved["fwer_hoeffding_radius"],sqrt(log(40)/600_000),"Hoeffding",1e-14)
    budgets = [sum(v[-1] for v in boundaries(b)) for b in range(1,13)]
    require(max(budgets)<=1/60,"alpha")
    records = defaultdict(lambda:defaultdict(list))
    count = 0
    divergent = 0
    winners = {}
    for i,r in zip(SEEDS,saved["traces"],strict=True):
        d,h,prefix = inputs(i)
        flow = d["traffic"]
        require(r["seed"]==i and r["traffic"]==flow,"market")
        sample = noise(i)
        require(sha256(sample.astype("<f8").tobytes()).hexdigest()==h and
                np.array_equal(sample.cumsum(axis=-1),prefix[:,:,1:]),"noise source")
        check_noise(i,sample,r["noise_hash"])
        divergent += r["noise_hash"]!=h
        if require_exact():
            require(r["noise_hash"]==h,"raw noise bytes differ")
        feasible,price = schedules(d,r["plans"])
        count += feasible
        require(set(r["trials"])==set(WORLDS),"worlds")
        for case,world in WORLDS.items():
            require(set(r["trials"][case])==set(NAMES),"trial methods")
            values = {}
            for name in NAMES:
                plan = r["plans"][name]
                ev = [stages(name,g,plan,x,world[-1]) for g,x in enumerate(flow)]
                forecast = expected(ev,flow,world)
                if name=="v1_opt" and case=="benefit":
                    close(price,forecast["profit_k"],"forecast oracle")
                observed = replay(ev,flow,world,prefix,plan["committed_k"])
                values[name] = observed,forecast
                accumulate(records,("methods",case,name),observed,forecast,r["trials"][case][name])
            for a,b in PAIRS:
                accumulate(records,("differences",case,a+"-"+b),*values[a],other=values[b])
            if case=="mixed":
                mixed = values
            if case=="delayed":
                for name in NAMES:
                    for field in ("release_0","release_1","release_2","early"):
                        require(np.array_equal(mixed[name][0][field],values[name][0][field]),"lag")
                    accumulate(records,("differences","delayed-mixed",name),*values[name],
                               other=mixed[name])
    for world in WORLDS:
        vals = records["differences",world,"adjacent-fixed"]["profit_k"]
        winners[world] = dict(observed_losses=sum(x<0 for x,_,_ in vals),
                              integrated_losses=sum(y<0 for _,_,y in vals))
    if divergent:
        import warnings
        warnings.warn(f"P12 {divergent}/30 noise files numerically matched but not byte-identical", RuntimeWarning)
    summary = verify_summary(records,{k:saved[k] for k in ("methods","differences")})
    def mean(key, metric):
        return fsum(x for x,_,_ in records[key][metric])/30
    return dict(disclaimer=NOTICE,feasible=count,trials=30*R*len(NAMES)*len(WORLDS),
                methods=30*len(NAMES),crossings=sum(len(boundaries(i)) for i in range(1,13)),
                fwer={w:{n:mean(("methods",w,n),"fwer") for n in NEW} for w in ("null","volatile")},
                delta_profit_k={w:mean(("differences",w,"adjacent-fixed"),"profit_k") for w in WORLDS},
                losses=winners,**summary)

