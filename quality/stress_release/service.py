"""P13: determine eligibility before ranking unconditional operating costs."""
from fractions import Fraction
from itertools import product
from math import comb
from statistics import mean

from .common import SCENES, document, near, number, paired, records, require

ROOT = "research/service_level/"
NEW = ("premium","shield","reserve")
METHODS = ("periodic","baseline","reference","simple","candidate","state")+NEW
RATIO = Fraction(98,100)


def max_misses():
    total = 0
    for k in range(151):
        total += comb(150,k)*9**(150-k)
        if 20*27*total > 10**150:
            return k-1
    raise ValueError("P13 cận")


def choice(frontier, target):
    """Compare against rational breakpoints, including equality."""
    q = Fraction(str(target))
    require(0<=q<=1,"P13 ngưỡng")
    return next((r["method"] for r in frontier if q<=Fraction(r["through"])),None)


def ledger(data,phase,seeds):
    db = records(data[ROOT+phase+".csv"],("seed","scene","method"))
    require(db.keys()==set(product(seeds,SCENES,METHODS)), "P13 ma trận")
    for (seed,scene,method),r in db.items():
        x = {k:int(r[k]) for k in ("trips","transport_k","holding_k","shortage_cost_k",
             "idle_bundle_days","revision_k","operating_k","full_k","terminal_cost_k",
             "terminal_shortfall_bundles","demand_bundles","served_bundles","shortage_bundles",
             "machines_short3","machine_days_short","below90","empty_trips")}
        require(min(x.values())>=0 and x["empty_trips"]<=x["trips"]<=604, "P13 lượt")
        n, served = x["demand_bundles"],x["served_bundles"]
        require(n>0 and n-served==x["shortage_bundles"],"P13 cầu")
        near(served/n,number(r["fill_rate"]),"P13 tỷ lệ",1e-12)
        met = 100*served>=98*n
        require(r["met"]==str(met),"P13 đạt")
        require(x["transport_k"]==25*x["trips"] and x["holding_k"]==x["idle_bundle_days"]
                and x["shortage_cost_k"]==12*(n-served)
                and x["revision_k"]==(0 if method in METHODS[:3] else 300)
                and x["terminal_cost_k"]==12*x["terminal_shortfall_bundles"], "P13 thành phần")
        require(sum(x[k] for k in ("transport_k","holding_k","shortage_cost_k","revision_k"))
                == x["operating_k"] == x["full_k"]-x["terminal_cost_k"], "P13 chi phí")
        db[seed,scene,method] = dict(seed=seed,scene=scene,method=method,met=met,
                                     fill_rate=served/n,**x)
    return db


def build(data):
    dev = document(data,ROOT+"development.json")
    locked = document(data,ROOT+"LOCK.json")
    ref = document(data,ROOT+"evaluation.json")
    cohort = document(data,ROOT+"cohort.json")
    train,seeds = cohort["development"],cohort["evaluation"]
    require(len(train)==32 and len(seeds)==150 and len(set(train+seeds))==182, "P13 hạt")
    training = ledger(data,"development",train)
    candidates = {}
    for m in NEW:
        costs = [training[i,"shift",m]["operating_k"] for i in train]
        if 100*sum(training[i,"shift",m]["met"] for i in train) >= 95*len(train):
            candidates[m] = mean(costs)
        near(mean(costs),dev["scenes"]["shift"]["methods"][m]["means"]["operating_k"],"P13 chọn")
    require(len(candidates)==3 and min(candidates,key=candidates.get)==dev["selected"]
            == locked["selected"]==ref["selected"]=="premium","P13 bản khóa")
    k = max_misses()
    require(k==ref["maximum_misses"] and ref["target_pct"]==98
            and ref["required_probability"]==.9, "P13 quy tắc")
    db = ledger(data,"evaluation",seeds)
    prefix = records(data[ROOT+"evaluation_prefix.csv"],("seed","scene"))
    require(prefix.keys()==set(product(seeds,SCENES)),"P13 cận theo hạt")
    scenes,pairs = {},[]
    for s in SCENES:
        table = ref["scenes"][s]
        bounds = dict.fromkeys(("min_lost_free","min_lost_fixed4","locked4_lost"),0)
        for i in seeds:
            cap = prefix[i,s]
            n = int(cap["demand"])
            require(all(db[i,s,m]["demand_bundles"]==n for m in METHODS),"P13 ghép cầu")
            for f in bounds:
                bounds[f] += 100*int(cap[f])>2*n
            pairs.append(dict(seed=i,scene=s,
                              extra_cost_k=db[i,s,"premium"]["operating_k"]-db[i,s,"simple"]["operating_k"],
                              **{f:int(cap[f]) for f in bounds}))
        require(all(table["limits"][f]["impossible"]==v for f,v in bounds.items()),"P13 cận")
        stats = {}
        for m in METHODS:
            rows = [db[i,s,m] for i in seeds]
            saved = table["methods"][m]
            levels = sorted(Fraction(x["served_bundles"],x["demand_bundles"]) for x in rows)
            fails = sum(q<RATIO for q in levels)
            allowed = levels[k]>=RATIO
            require(allowed==(fails<=k)==saved["acceptance"] and fails==saved["failures"]
                    and levels[k]==Fraction(saved["threshold_fraction"]),"P13 điều kiện")
            mid = mean(r["fill_rate"] for r in rows)
            near(mid,saved["average_fill"],"P13 phục vụ",1e-10)
            cost = mean(r["operating_k"] for r in rows)
            full = mean(r["full_k"] for r in rows)
            near(cost,saved["means"]["operating_k"],"P13 chi")
            near(full,saved["means"]["full_k"],"P13 phạt cuối")
            stats[m] = dict(operating_k=cost,full_k=full,mean_fill=mid,met=150-fails,
                            eligible=allowed,through=str(levels[k]),
                            any_below90=sum(r["below90"]>0 for r in rows),
                            any_short3=sum(r["machines_short3"]>0 for r in rows))
        frontier, through = [], Fraction(-1)
        for m in sorted(METHODS,key=lambda x:stats[x]["operating_k"]):
            q = Fraction(stats[m]["through"])
            if q>through:
                frontier.append(dict(method=m,through=str(q)))
                through = q
        require(frontier==[dict(method=f["method"],through=str(Fraction(f["exact"])))
                           for f in table["frontiers"]["operating_k"]], "P13 ngưỡng")
        delta = [x["extra_cost_k"] for x in pairs if x["scene"]==s]
        other = table["paired_other_cost_minus_selected"]["simple"]["operating_k"]
        effect = paired(delta,other,reverse=True)
        scenes[s] = dict(eligible_count=sum(v["eligible"] for v in stats.values()),
                         cheapest_at_98=choice(frontier,RATIO),premium_minus_simple=effect,
                         impossible=bounds,methods=stats,posthoc_frontier=frontier)

    days = records(data[ROOT+"evaluation_days.csv"],("scene","method","day"))
    require(days.keys()==set(product(SCENES,METHODS,map(str,range(14)))),"P13 ngày")
    daily = []
    for s,m in product(SCENES,METHODS):
        part = [days[s,m,str(d)] for d in range(14)]
        require(all(int(r["trials"])==150 for r in part),"P13 mẫu ngày")
        for x,y in (("total_lost_bundles","shortage_bundles"),("total_visits","trips"),
                    ("total_short_machines","machine_days_short")):
            require(sum(int(r[x]) for r in part)==sum(db[i,s,m][y] for i in seeds),"P13 tổng ngày")
        daily.extend(dict(scene=s,method=m,day=d,mean_lost=int(r["total_lost_bundles"])/150)
                     for d,r in enumerate(part))
    shock = sum(r["mean_lost"] for r in daily if r["scene"]=="reversal"
                and r["method"]=="premium" and 7<=r["day"]<=9)
    worst = min((db[i,"shift","premium"] for i in seeds),
                key=lambda x:Fraction(x["served_bundles"],x["demand_bundles"]))
    summary = dict(unit=ref["unit"],phase="locked_simulation_evaluation",training_n=len(train),
                   contrast="premium − simple, operating cost, shift",
                   primary=scenes["shift"]["premium_minus_simple"],max_misses=k,scenes=scenes,
                   worst_shift_premium=worst,mean_lost_days_7_to_9_reversal_premium=shock,
                   stop="Nếu không có lịch đủ chứng cứ ở 98% thì không chọn. Kiểm cả từng máy.")
    return summary,dict(rows=list(db.values()),pairs=pairs,daily=daily)
