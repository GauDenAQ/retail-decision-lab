"""Aggregate in the declared order. Each cohort contributes one difference per regime."""
from math import atan, cos, pi, sin, sqrt
from statistics import mean, stdev, median, quantiles
from .inputs import NOTICE, UNIT, PLAN, SOURCE, GRID, REGIMES, METHODS, same, need


def critical_99():
    """Find t(99,0.975) by integrating cos(theta)^98, avoiding the study's scipy.stats."""
    def integral(a):
        value = a
        for m in range(2,99,2):
            value = (sin(a)*cos(a)**(m-1)+(m-1)*value)/m
        return value
    lo,hi = 0.,6.
    for _ in range(60):
        mid = (lo+hi)/2
        if integral(atan(mid/sqrt(99))) < .95*integral(pi/2):
            lo = mid
        else:
            hi = mid
    return (hi+lo)/2


T99 = critical_99()


def describe(values):
    v = [float(x) for x in values]
    need(len(v)==100, "Incorrect statistical unit")
    center, spread = mean(v), stdev(v)
    half = T99*spread/10
    return dict(n=100, mean=center, sd=spread, low=center-half, high=center+half,
                p10=quantiles(v,n=10,method="inclusive")[0], median=median(v),
                minimum=min(v), maximum=max(v), wins=sum(x>1e-8 for x in v),
                ties=sum(abs(x)<=1e-8 for x in v), losses=sum(x< -1e-8 for x in v))


def averages(rows):
    return {k:sum(row[k] for row in rows)/len(rows) for k in rows[0]
            if all(type(row[k]) in (float,int) for row in rows)}


def rmse(values):
    return sqrt(mean(x*x for x in values))


def errors(values):
    return dict(bias=float(mean(values)),rmse=rmse(values),
                average_abs=float(mean(map(abs,values))))


def group(block):
    result = dict(mean=averages(block),score=describe(w["score_k"] for w in block),
                  strata=[averages([w["strata"][i] for w in block]) for i in range(3)])
    for k in ("forecast_k","realized_k","direct_k","ipw_k","aipw_k"):
        result[k+"_error"] = errors([w[k]-w["score_k"] for w in block])
    return result


def differences(a,b,k):
    return [p[k]-q[k] for p,q in zip(a,b,strict=True)]


def compare(a,b):
    keys = ("score_k","forecast_k","aipw_k","ipw_k","realized_k","cost_k",
            "contacts","harmed","expected_durable")
    result = {k:describe(differences(a,b,k)) for k in keys}
    norm = mean(row["score_k"] for row in b)
    result["relative_to_positive_mean"] = result["score_k"]["mean"]/norm if norm>1e-8 else None
    for k in ("aipw_k","ipw_k"):
        diff = differences(a,b,k)
        result[k+"_rmse_vs_latent"] = rmse(
            [x-y for x,y in zip(diff,differences(a,b,"score_k"))])
    return result


def scene_block(rows):
    v = [r["moment_check"] for r in rows]
    sd = sqrt(sum(e["variance_k2"] for e in v))/len(rows)
    bias = mean(e["aipw_error_k"] for e in v)
    moment_check = dict(mean_active_rows=float(mean(e["active_rows"] for e in v)),
                        max_identity_error_k=max(e["max_identity_error_k"] for e in v),
                        mean_aipw_error_k=bias, conditional_sd_of_mean_k=sd,
                        standardized_error=bias/sd if sd else None)
    g = {k:[r["methods"][k] for r in rows] for k in METHODS}
    return dict(ideal=describe(r["truth_bound_k"] for r in rows), moment_check=moment_check,
                methods={k:group(g[k]) for k in METHODS},
                contrasts={a+"_minus_"+b:compare(g[a],g[b]) for a,b in
                           (("R","T"),("T","ratio"),("T","risk"),("R","risk"))},
                calibration={m:averages([r["calibration"][m] for r in rows])
                             for m in ("R","T","constant")})


def overlap(rows):
    return dict(mean_n=float(mean(r["n"] for r in rows)),
                mean_fee_k=float(mean(r["fee_k"] for r in rows)),
                smallest_cell=min(min(line) for r in rows for line in r["counts"]),
                min_probability=min(r["min_probability"] for r in rows),
                min_ess=[min(r["ess"][j] for r in rows) for j in range(3)])


def summarize(rows, expected, hashes):
    data = {k:scene_block([r["environments"][k] for r in rows]) for k in REGIMES}
    primary = data["future"]["contrasts"]["R_minus_T"]["score_k"]
    outcome = "positive" if primary["low"]>0 else "negative" if primary["high"]<0 else "uncertain"
    overlap_stats = {k:overlap([r["inputs"][k] for r in rows])
                     for k in ("train_log","validation_log")}
    overlap_stats["test_log"] = overlap([r["environments"]["future"]["log"] for r in rows])
    chosen = {k:{str(g):sum(r["fit"]["selected"][k]==g for r in rows) for g in GRID[k]}
              for k in GRID}
    check = dict(contrast="future R minus T, score_k",notice=NOTICE,unit=UNIT,phase="confirmation",
                 n=100, source_sha256=SOURCE,plan_sha256=PLAN,primary=primary,outcome=outcome,
                 overlap=overlap_stats,choices=chosen,environments=data,
                 outputs={k:hashes[k] for k in (".csv",".jsonl")})
    # Independent 0.975 quantile differs from the study's approximation by < 8e-11.
    # Bound the propagated discrepancy at each endpoint, without changing other fields.
    def verify_intervals(a,b):
        if isinstance(a,dict):
            if {"low","high","sd","n"} <= a.keys():
                for edge in ("low","high"):
                    need(abs(a[edge]-b[edge]) <= 1e-9 + 1e-10*a["sd"]/10,
                         "Confidence endpoint outside numerical allowance")
            for k in a:
                verify_intervals(a[k], b[k])
    verify_intervals(check,expected)
    same(check,expected,"Summary",1e-7)
    return check

