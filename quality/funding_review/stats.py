"""Paired descriptive uncertainty on the thirty published profiles."""
import numpy as np
from scipy.stats import t
from .inputs import SEEDS,Z,check
from .replay import compare

T = t.isf(.025,len(SEEDS)-1)


def describe(v):
    x = np.asarray(v)
    check(x.shape==(30,) and np.isfinite(x).all(),"incomplete pairs")
    m,s = x.mean(),x.std(ddof=1)
    d = T*s/np.sqrt(len(x))
    return dict(mean=m,minimum=x.min(),maximum=x.max(),sd=s,median=np.median(x),
                p10=np.quantile(x,.1),n=len(x),ci95=[m-d,m+d],wins=int((x>1e-7).sum()),
                ties=int((abs(x)<=1e-7).sum()),losses=int((x< -1e-7).sum()))


def means(rows):
    return {k:{f:np.mean([x[k][f] for x in rows]) for f in row} for k,row in rows[0].items()}


def diff(rows,f="score_k",left="dated",right="bucket"):
    return np.array([r[left][f]-r[right][f] for r in rows])


def fieller(x,y):
    # Solve (mean(x)-b*mean(y))^2 <= t^2 * var(x-b*y)/n for b>=0.
    # Both published panels have positive intercept, positive root and nonzero curvature.
    m = np.array([x.mean(),y.mean()])
    C = np.outer(m,m) - T*T*np.cov(x,y,ddof=1)/len(x)
    a,b,c = C[1,1],-2*C[0,1],C[0,0]
    check(a!=0 and c>0 and b*b>4*a*c,"unhandled confidence-set geometry")
    positive = sorted(float(r) for r in np.roots([a,b,c]) if r>0)
    check(len(positive)==(2 if a>0 else 1),"unexpected roots")
    return positive if a>0 else [positive[0],None]


def sensitivity(rows,suffix):
    x,y = [diff(rows,k,"dated"+suffix,"bucket"+suffix) for k in ("score_k","shortage_k_days")]
    def crossing(num,den):
        return num*Z/den if den!=0 and num/den>=0 else None
    leave = [crossing(x.sum()-v,y.sum()-s) for v,s in zip(x,y)]
    roots = [r for r in leave if r is not None]
    pair = dict(marginal_k_per_bp=-y.mean()/Z,break_even_bp=crossing(x.mean(),y.mean()),
                omitted_one_no_root=leave.count(None),
                omitted_one_range_bp=[min(roots),max(roots)] if roots else None,
                short_k_days=describe(y),
                effect_k={str(b):describe(x-b*y/Z) for b in (0,25,100,250,500)})
    return pair,fieller(x,y/Z)


def statistics(data,summary,menu,bridge):
    scores = {}
    compare(summary["avg_principal_k"],np.mean([r["principal"] for r in data]))
    compare(summary["total_feasible"],sum(r["valid"] for r in data))
    compare(summary["equal_plans"],sum(r["equal"] for r in data))
    compare(summary["base_organic_6m"],means([r["alt"] for r in data]))
    for scene in data[0]["scenes"]:
        panel = [r["scenes"][scene] for r in data]
        delta = diff(panel)
        effects = {f:describe(diff(panel,f)) for f in
                   ("score_k","bucket_score_k","timing_k","breach_rate","gap_k",
                    "tail90_k","days_short","loss_rate")}
        other = describe(diff(panel,right="nominal"))
        avg = means(panel)
        worst = SEEDS[int(np.argmin(delta))]
        compare(summary["scenarios"][scene],dict(means=avg,dated_minus_bucket=effects,
                worst_seed=worst,dated_minus_nominal=other),scene)
        scores[scene] = dict(**effects["score_k"],worst_seed=worst,
                             score_by_method={k:v["score_k"] for k,v in avg.items()},
                             negative_dated=sum(float(r["dated"]["score_k"])<0 for r in panel))
    compare(summary["paired"],describe(diff([r["scenes"]["base"] for r in data])))
    full = [r["menu"] for r in data]
    compare(menu["means"],means(full))
    compare(menu["score_k"],{a+"_minus_"+b:describe(diff(full,"score_k",a,b))
            for a,b in (("dated","bucket"),("dated","dated20"),("bucket","bucket20"),
                         ("dated20","bucket"))})
    short = [r["short"] for r in data]
    compare(bridge["mean_shortage_k_days"],
            {k:v["shortage_k_days"] for k,v in means(short).items()},tol=1e-6)
    results = {}
    for name,suffix in (("fixed","20"),("full","")):
        stats,interval = sensitivity(short,suffix)
        compare(bridge["paired"][name],stats,name,1e-6)
        results[name] = dict(break_even_bp=stats["break_even_bp"],fieller_bp=interval,
                             leave_one_out_bp=stats["omitted_one_range_bp"],
                             excess_k_days=stats["short_k_days"]["mean"],
                             effect_k={k:stats["effect_k"][k] for k in ("0","250","500")})
    mc_se = {k:np.sqrt(sum(r["mc"][k] for r in data))/len(data) for k in data[0]["mc"]}
    return dict(fixed=scores,bridge=results,conditional_mc_se_k=mc_se)
