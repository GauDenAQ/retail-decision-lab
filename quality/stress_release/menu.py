"""P02: average within seed and coverage before taking the adversarial maximum."""
from itertools import product
from statistics import mean

from .common import SCENES, document, near, number, paired, records, require

ROOT = "research/menu_stress/"
SEEDS = range(4619,4631)
METHODS = ("none","fixed","nominal","immediate","option","floor","mid","pure","robust",
           "blind120","plugin","probe")
GRID = ("0.25","0.5","0.625","0.75","1.0")
CASES = GRID + ("0.1","variable","false_positive")


def build(data):
    ref = document(data, ROOT+"summary.json")
    review = document(data, "quality/menu_review/evidence.json")
    db = records(data[ROOT+"scores.csv"], ("seed","scene","case","method"))
    require(db.keys() == set(product(SEEDS,SCENES,CASES,METHODS))
            and len(db)==review["rows"], "P02 ma trận")
    rows = []
    for (seed,scene,case,method), row in db.items():
        for k in ("q","p","score","ceiling","gap","opened","loss","fee"):
            row[k] = number(row[k])
        require(all(0<=row[k]<=1 for k in ("q","p","opened","loss"))
                and 0<=row["fee"]<=1120 and min(row["gap"],row["ceiling"])>=0, "P02 miền")
        require(row["q"] == (float(case) if case in GRID+("0.1",) else .25), "P02 q")
        near(row["ceiling"]-row["score"],row["gap"],"P02 bỏ lỡ")
        if method == "none":
            require(all(row[k]==0 for k in ("score","fee","opened","loss")), "P02 không mở")
        rows.append(dict(seed=seed,scene=scene,case=case,method=method,q=row["q"],
                         profit_k=row["score"],regret_k=row["gap"],ceiling_k=row["ceiling"],
                         opened=row["opened"],loss=row["loss"],fee_k=row["fee"],p=row["p"]))

    def avg(seed,case,method,key):
        return mean(db[seed,s,case,method][key] for s in SCENES)

    for c,m in product(CASES,METHODS):
        for f,wanted in ref["cases"][c][m].items():
            near(mean(avg(i,c,m,f) for i in SEEDS),wanted,"P02 bảng "+f)
    risk = {(i,m):max(avg(i,c,m,"gap") for c in GRID) for i,m in product(SEEDS,METHODS)}
    for j,i in enumerate(SEEDS):
        for m in METHODS:
            near(risk[i,m],ref["grid_risk_by_seed"][m][j],"P02 rủi ro")
    summary = {}
    for key,left,right in (("primary","option","robust"),("pure","pure","robust"),
                           ("mid","mid","robust"),("probe","blind120","probe"),
                           ("price","robust","option")):
        effects = [(avg(i,"1.0",left,"score")-avg(i,"1.0",right,"score") if key=="price"
                    else risk[i,left]-risk[i,right]) for i in SEEDS]
        summary[key] = paired(effects,ref[key],eps=1e-8)
        paired(effects,review["comparisons"][key],eps=1e-8)

    # Keep the post-hoc witnesses separate from homogeneous coverage experiments.
    evidence = document(data,ROOT+"witnesses.json")["records"]
    pairs = []
    for i,a,b in zip(SEEDS,evidence,review["details"],strict=True):
        lp = b["lp"]
        require(i==a["seed"]==b["seed"]==lp["seed"],"P02 hậu kiểm")
        near(a["selective_limit"],lp["original"],"P02 tỷ lệ loại")
        for m in ("mid","option","robust"):
            near(a["scores"][m],lp["fixed75" if m=="option" else m+"75"],"P02 lãi hậu kiểm")
        # Profit is affine under homogeneous coverage and fixed trial behavior.
        regular = .2*avg(i,"0.5","option","score") + .8*avg(i,"0.75","option","score")
        near(regular,lp["regular70"],"P02 nội suy")
        pairs.append(dict(seed=i,regret_k={m:risk[i,m] for m in METHODS},
                          reduction_k=risk[i,"option"]-risk[i,"robust"],
                          posthoc=dict(regular70_k=regular,thin70_k=lp["thin70"],
                                       strict70_k=lp["strict70"],delta75_low_k=lp["delta_low"],
                                       delta75_high_k=lp["delta_high"])))
    example = next(v["posthoc"] for v in pairs if v["seed"]==4620)
    require(example["regular70_k"]>0>example["strict70_k"],"P02 phản ví dụ")
    summary.update(unit=ref["unit"],phase="reused_development",training_n=18,
                   grid_q=list(map(float,GRID)),
                   contrast="max regret(option) − max regret(robust)",
                   grid_worst_regret_k={m:mean(risk[i,m] for i in SEEDS) for m in METHODS},
                   robust_profit_at_25_k=mean(avg(i,"0.25","robust","score") for i in SEEDS),
                   posthoc_4620=example,
                   stop="Chưa xác định giá trị của phần ngoài mẫu thì giữ quyền không mở.")
    return summary, dict(rows=rows, pairs=pairs)
