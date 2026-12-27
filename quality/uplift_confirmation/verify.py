"""Recompute scores from the observed arm log and separate synthetic truth."""
import numpy as np

from .decision import (check_fit, decide, difference, envelope, gains, off_policy,
                       select)
from .inputs import METHODS, REGIMES, need, same
from .cohorts import check as check_cohort
from .panel import FEES, build, ess, log_report, reveal


def calibration(log, pred, p):
    arms = []
    for a in range(3):
        subset = log.a == a
        y, f = log.y[subset], pred[subset,a]
        w = 1/log.e[subset,a]
        err = f-y
        bins = np.searchsorted([.2,.4,.6,.8],f,side="right")
        ece = sum(abs(w[bins==b] @ err[bins==b]) for b in range(5))/w.sum()
        arms.append(dict(brier=float(np.average(err**2,weights=w)), ece=float(ece),
                         frequency=float(np.average(y,weights=w)),
                         mean_prediction=float(np.average(f,weights=w))))
    raw = pred-p
    tau = raw[:,1:] - raw[:,[0]]
    return dict(arms=arms, brier=sum(z["brier"] for z in arms)/3, ece=sum(z["ece"] for z in arms)/3,
                rmse_uplift=float(np.sqrt(np.square(tau).mean())),
                rmse_by_arm=np.sqrt(np.square(tau).mean(axis=0)).tolist())


def score(x, a, forecast, log, p, outcomes, q, ipw, aipw, upper):
    fee = FEES[a]
    spend = int(fee.sum())
    need(spend <= x.budget, "Budget violation")
    active = a > 0
    change = difference(x,p,a)
    net = x.margin*change-fee

    def group(flag):
        chosen = active & flag
        d = change[flag]
        return dict(n=int(flag.sum()), contacts=int(chosen.sum()), harmed=int((d<0).sum()),
                    nonpositive=int((chosen & (change<=0)).sum()),
                    uncovered=int((chosen & (net<=0)).sum()), score_k=float(net[flag].sum()),
                    expected_durable=float(d.sum()), help_mass=float(d[d>0].sum()),
                    harm_mass=float(-d[d<0].sum()))

    treatment = active & (log.a == a)
    control = active & (log.a == 0)
    one = difference(x,outcomes,a)
    effect = difference(x,aipw,a)

    def total(mat):
        return float(x.margin @ difference(x,mat,a)-spend)

    result = group(np.ones(x.n,bool))
    need(result["score_k"] <= upper+1e-7, "Exceeded truth ceiling")
    return dict(**result, strata=[group(x.group == g) for g in range(3)], cost_k=spend,
                online=int((a==1).sum()), assisted=int((a==2).sum()), forecast_k=total(forecast),
                realized_k=total(outcomes), helped=int((one>0).sum()), lost=int((one<0).sum()),
                regret_k=max(0., upper-result["score_k"]), aipw_durable=float(effect.sum()),
                ipw_k=total(ipw), aipw_k=total(aipw), direct_k=total(q),
                matches=int(treatment.sum()), controls=int(control.sum()),
                ess_match=ess(1/log.e[treatment,a[treatment]]), ess_control=ess(1/log.e[control,0]))


def variance(margin, e, p, q, r, t):
    """Closed form, with q=0 for IPW. Common baseline cancels in R minus T."""
    ix = np.arange(len(r))
    mu = p-q
    second = (p*(1-p)+mu**2)/e
    v = second[ix,r] + second[ix,t] - (mu[ix,r]-mu[ix,t])**2
    v[r==t] = 0
    need(v.min(initial=0) >= -1e-11, "Negative variance")
    return float(np.dot(margin**2, v))


def moments(x, log, p, q, r, t, out):
    a, b = out["R"], out["T"]
    delta = a["score_k"]-b["score_k"]
    err = (a["aipw_k"]-b["aipw_k"])-delta
    v = variance(x.margin,log.e,p,q,r,t)
    return dict(active_rows=int(np.count_nonzero(r!=t)), aipw_error_k=err, variance_k2=v)


def examine(row):
    seed, fit = row["seed"], row["fit"]
    need(set(fit)=={"weights","constant","selected","validation"}
         and set(fit["weights"])=={"T","R"}, "Unexpected fit fields")
    train, a = build(seed,0)
    old, _ = reveal(train,a,"future")
    residual = check_fit(train,old,fit)
    valid, b = build(seed,1)
    tuning, _ = reveal(valid,b,"future")
    chosen = select(valid,tuning,fit)
    x, future = build(seed,2)
    need(train.ids[-1]<valid.ids[0] and valid.ids[-1]<x.ids[0], "Cohorts overlap")
    expected = dict(train=check_cohort(train,row,0,verbose=True),
                    validation=check_cohort(valid,row,1,verbose=True),
                    target=check_cohort(x,row,2,verbose=True),
                    n=x.n, budget_k=x.budget, train_log=log_report(train,old),
                    validation_log=log_report(valid,tuning))
    same(expected,row["inputs"],"Inputs")
    actions, forecasts, nuisance = decide(x, fit, chosen, row)
    diagnostics = {}
    for scene in REGIMES:
        log, p = reveal(x,future,scene)
        realized = (future.coin[:,None]<p).astype(int)
        ideal = envelope(gains(x,p), x.budget, trace=False)
        ipw, aipw = off_policy(log,nuisance)
        methods = {}
        for name in METHODS:
            f = forecasts["R" if name=="R" else "T"]
            methods[name] = score(x,actions[name],f,log,p,realized,nuisance,ipw,aipw,ideal)
        if scene=="null":
            need(ideal == 0 and all(w["score_k"] == w["realized_k"] == -w["cost_k"]
                                    and w["harmed"] == w["lost"] == w["helped"] == 0
                                    and w["nonpositive"] == w["uncovered"] == w["contacts"]
                                    for w in methods.values()), "Negative control")
        if scene=="future":
            primary = p
        if scene=="shock":
            need(np.array_equal(p[:,0], primary[:,0]) and np.all(p[:,1:] < primary[:,1:]),
                 "Shift in the wrong arms")
        cals = {m:calibration(log,f,p) for m,f in forecasts.items()}
        r,t = actions["R"],actions["T"]
        m = moments(x,log,p,nuisance,r,t,methods)
        reference = row["environments"][scene]
        eps = reference["moment_check"]["max_identity_error_k"]
        need(type(eps) is float and 0 <= eps < 1e-9, "Conditional expectation failure")
        ix = np.arange(x.n)
        cost = FEES[r]-FEES[t]
        direct = x.margin*(nuisance[ix,r]-nuisance[ix,t])-cost
        truth = x.margin*(p[ix,r]-p[ix,t])-cost
        avg = np.zeros(x.n)
        for arm in range(3):
            h = ((r==arm)*1. - (t==arm)*1.)*x.margin/log.e[:,arm]
            for obs, likelihood in ((0,1-p[:,arm]),(1,p[:,arm])):
                avg += (log.e[:,arm]*likelihood)*(direct+h*(obs-nuisance[:,arm]))
        checked = float(np.max(abs(avg-truth)))
        need(checked < 1e-9 and abs(checked-eps)<1e-12, "Mean identity")
        m["max_identity_error_k"] = checked
        actual = dict(log=log_report(x,log),truth_bound_k=ideal,methods=methods,
                      calibration=cals,moment_check=m)
        same(actual,reference,f"seed {seed} {scene}")
        diagnostics[scene] = dict(ipw=variance(x.margin,log.e,p,np.zeros_like(p),r,t),
                                  aipw=m["variance_k2"])
    return residual,diagnostics

