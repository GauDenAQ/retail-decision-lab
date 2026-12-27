"""P03: fixed premium calendar test, then separate base-only post-hoc repricing."""
from itertools import product
from statistics import mean, stdev

from .common import NOTICE, document, near, number, paired, parse, records, require

ROOT = "research/funding_stress/"
SEEDS = range(4501,4531)
SCENES = ("base","lag","late","stress","reversal")
METHODS = ("keep","uniform","nominal","bucket","dated")
Z = 3650000


def build(data):
    ref = document(data, ROOT+"summary.json")
    review = document(data,"quality/funding_review/evidence.json")
    expanded = document(data,ROOT+"menu/summary.json")
    bridge = document(data,ROOT+"bridge/development.json")
    db = records(data[ROOT+"development.csv"],("seed","scenario","method"))
    require(db.keys()==set(product(SEEDS,SCENES,METHODS))
            and len(db)==review["fixed_rows"],"P03 ma trận")
    rows = []
    for (seed,scene,m),r in db.items():
        v = {k:number(value) for k,value in r.items() if k.endswith("_k")}
        near(v["gross_k"]-sum(v[k] for k in ("idle_k","contact_k","bonus_k","internal_cost_k")),
             v["score_k"],"P03 lãi")
        near(v["bucket_score_k"]-v["timing_k"],v["score_k"],"P03 thời gian")
        near(v["product_k"]-v["internal_k"],v["net_bank_k"],"P03 gốc")
        require(0<=v["organic_in_bonus_k"]<=v["bonus_k"]
                and v["contact_k"]+v["bonus_k"]<=v["reserved_k"]+1e-7
                and 0<=v["locked_within_idle_k"]<=v["idle_k"]+1e-7, "P03 chi phí")
        require(m!="keep" or v["score_k"]==0, "P03 mốc")
        db[seed,scene,m] = dict(seed=seed,scene=scene,method=m,**v,contacts=int(r["contacts"]),
                                breach_rate=number(r["breach_rate"]),days_short=number(r["days_short"]),
                                loss_rate=number(r["loss_rate"]))
        rows.append(db[seed,scene,m])

    scenarios, pairs = {}, []
    for s in SCENES:
        refscene = ref["scenarios"][s]
        means = {}
        for m in METHODS:
            for k, expected in refscene["means"][m].items():
                actual = mean(db[i,s,m][k] for i in SEEDS)
                near(actual, expected, "P03 "+k)
                if k=="score_k":
                    means[m] = actual
        diff = [db[i,s,"dated"]["score_k"]-db[i,s,"bucket"]["score_k"] for i in SEEDS]
        effect = paired(diff,refscene["dated_minus_bucket"]["score_k"])
        paired(diff,review["fixed"][s])
        worst = SEEDS[diff.index(min(diff))]
        require(worst==refscene["worst_seed"]==review["fixed"][s]["worst_seed"],"P03 hạt")
        scenarios[s] = dict(effect=effect,scores_k=means,worst_seed=worst,min_effect_k=min(diff),
                            negative_dated=sum(db[i,s,"dated"]["score_k"]<0 for i in SEEDS))
        for i,d in zip(SEEDS,diff):
            pairs.append(dict(seed=i,scene=s,effect_k=d))

    grid = [parse(line) for line in data[ROOT+"menu/development.jsonl"].splitlines()]
    priced = []
    for i,a,b in zip(SEEDS,grid,bridge["rows"],strict=True):
        require(i==a["seed"]==b["seed"] and a["notice"]==b["notice"]==NOTICE,"P03 ghép hạt")
        for name,suffix in (("fixed","20"),("full","")):
            item = dict(seed=i,grid=name,scene="base",keep_k_days=b["keep_k_days"])
            for m in ("dated","bucket"):
                key = m+suffix
                x = b["methods"][key]
                for f in ("score_k","gap_k","days_short","breach_rate"):
                    near(x[f],a["base"][key][f],"P03 sổ phụ")
                    if suffix:
                        near(x[f],db[i,"base",m][f],"P03 lưới cố định")
                require(x["shortage_k_days"]>=0,"P03 vốn-ngày")
                item[m+"_k"] = x["score_k"]
                item[m+"_k_days"] = x["shortage_k_days"]
                item[m+"_gap_k"] = x["gap_k"]
            item["effect_k"] = item["dated_k"]-item["bucket_k"]
            item["slope_k_per_bp"] = (item["bucket_k_days"]-item["dated_k_days"])/Z
            priced.append(item)

    fees = {}
    for name in ("fixed","full"):
        batch = [r for r in priced if r["grid"]==name]
        saved = bridge["paired"][name]
        other = review["bridge"][name]
        effects = {}
        for bp in (0,25,100,250,500):
            values = [r["effect_k"]+bp*r["slope_k_per_bp"] for r in batch]
            effects[str(bp)] = paired(values,saved["effect_k"][str(bp)])
            if str(bp) in other["effect_k"]:
                paired(values,other["effect_k"][str(bp)])
            if name=="full" and bp==0:
                paired(values,expanded["score_k"]["dated_minus_bucket"])
        slope = mean(r["slope_k_per_bp"] for r in batch)
        require(slope<0,"P03 hệ số phí")
        root = -effects["0"]["mean_k"]/slope
        near(root,saved["break_even_bp"],"P03 hòa vốn")
        near(root,other["break_even_bp"],"P03 ngưỡng")
        interval = other["fieller_bp"]
        for j,price in enumerate(interval):
            if price is None:
                require(j==1 and abs(slope)<2.045229642132703*stdev(
                        r["slope_k_per_bp"] for r in batch)/30**.5,"P03 biên trên mở")
                continue
            v = [r["effect_k"]+price*r["slope_k_per_bp"] for r in batch]
            near(mean(v),(-1)**j*2.045229642132703*stdev(v)/30**.5,"P03 biên phí")
        fees[name] = dict(break_even_bp=root, posthoc_fieller_bp=interval, effect_by_bp=effects,
                          extra_peak_k=mean(r["dated_gap_k"]-r["bucket_gap_k"] for r in batch),
                          slope_k_per_bp=slope)
    summary = dict(unit=ref["unit"],phase="reused_development",contrast="dated − bucket, base, 20 bp",
                   primary=scenarios["base"]["effect"],fixed_20bp=scenarios,posthoc_base=fees,
                   stop="Dừng nếu lợi ích so với giữ nguyên âm hoặc chưa kiểm được nguồn bù.")
    return summary,dict(rows=rows,pairs=pairs,posthoc_base=priced)
