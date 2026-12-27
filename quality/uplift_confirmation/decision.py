"""Check convex stationarity and a budget-indexed envelope, not source replay."""
import numpy as np
from scipy.special import expit
from scipy.optimize import root

from .inputs import GRID, need, same
from .panel import FEES, signature


def envelope(values, budget, trace=True):
    """Last nonzero action recursion over capacities. Columns are ordered client prefixes."""
    n = len(values)
    limit = min(budget//4, n*3)
    dtype = np.int64 if values.dtype.kind == "i" else np.float64
    # For the latent ceiling keep only the three preceding capacity rows.
    f = np.zeros((limit+1 if trace else 4, n+1), dtype=dtype)
    for b in range(1, limit+1):
        new = f[b % len(f)]
        np.add(f[(b-1) % len(f),:-1], values[:,0], out=new[1:])
        if b >= 3:
            np.maximum(new[1:], f[(b-3) % len(f),:-1] + values[:,1], out=new[1:])
        np.maximum.accumulate(new, out=new)
    if not trace:
        return float(f[limit % 4,-1])
    need(dtype == np.int64, "Trace uses integer gains")
    b = limit
    a = np.zeros(n, dtype=int)
    for i in reversed(range(n)):
        v = f[b,i+1]
        if v == f[b,i]:
            continue
        if b and v == f[b-1,i] + values[i,0]:
            a[i], b = 1, b-1
        else:
            need(b >= 3 and v == f[b-3,i] + values[i,1], "Impossible traceback")
            a[i], b = 2, b-3
    return a, int(f[-1,-1])


def penalty(lam):
    v = np.full(8, float(lam))
    v[0] = .01
    return v


def gradient(z, y, w, lam):
    return z.T @ (expit(z @ w)-y) + penalty(lam)*w


def check_fit(x, log, record):
    """A unique convex logistic solution is certified by its gradient."""
    weights = record["weights"]
    for name in GRID:
        need(set(weights[name]) == set(map(str, GRID[name])), "Penalty grid")
    errors = []
    constant = []
    for j in range(3):
        mask = log.a == j
        y = log.y[mask]
        z = x.z[mask]
        constant.append(float(np.average(y, weights=1/log.e[mask,j])))
        for lam in GRID["T"]:
            w = np.array(weights["T"][str(lam)][j])
            errors.append(float(np.max(np.abs(gradient(z,y,w,lam)))))
    same(constant, record["constant"], "Constant", 1e-12)
    # Refit the five auxiliary models from scratch with a generic nonlinear root finder.
    residual = np.empty(x.n)
    for j in range(5):
        valid = x.ids % 5 == j
        z, y = x.z[~valid], log.y[~valid]
        fit = root(lambda w: gradient(z,y,w,8), np.zeros(8), tol=1e-12)
        need(np.linalg.norm(fit.fun, ord=np.inf) < 1e-8, "Auxiliary gradient")
        residual[valid] = log.y[valid] - expit(x.z[valid] @ fit.x)
    randomized = np.eye(3)[log.a,1:] - log.e[:,1:]
    for lam in GRID["R"]:
        coef = np.array(weights["R"][str(lam)])
        prediction = (randomized*(x.z @ coef.T)).sum(axis=1)
        deriv = ((prediction-residual)[:,None]*randomized).T @ x.z + coef*penalty(lam)
        errors.append(float(np.max(np.abs(deriv))))
    need(np.all(np.isfinite(errors)) and max(errors)<1e-7, "Stationarity")
    return max(errors)


def predictions(x, weights, method, lam):
    if method == "T":
        return expit(x.z @ np.asarray(weights["T"][str(lam)]).T)
    baseline = expit(x.z @ np.asarray(weights["T"]["8"][0]))
    tau = x.z @ np.asarray(weights["R"][str(lam)]).T
    return np.column_stack([baseline, np.clip(tau + baseline[:,None], 0, 1)])


def gains(x, p):
    return np.diff(p[:,[0,1,0,2]], axis=1)[:,::2]*x.margin[:,None] - [4,12]


def money(x, p):
    return np.rint(1000*gains(x,p)).astype(np.int64)


def off_policy(log, nuisance):
    """Matrices of IPW and AIPW pseudo-outcomes for each possible choice."""
    row = np.arange(len(log.y))
    ipw = np.zeros_like(nuisance)
    aipw = nuisance.copy()
    ipw[row,log.a] = log.y/log.e[row,log.a]
    aipw[row,log.a] += (log.y-nuisance[row,log.a])/log.e[row,log.a]
    return ipw, aipw


def difference(x, signal, a):
    rows = np.arange(x.n)
    return signal[rows,a]-signal[:,0]


def select(x, log, fit):
    weights = fit["weights"]
    q = predictions(x,weights,"T",8)
    _, scores = off_policy(log,q)
    choices, values = {}, {}
    for model, grid in GRID.items():
        vals = {}
        for lam in grid:
            f = predictions(x, weights, model, lam)
            act, _ = envelope(money(x,f), x.budget)
            vals[str(lam)] = float(x.margin @ difference(x,scores,act) - FEES[act].sum())
        values[model] = vals
        choices[model] = max(grid, key=lambda k: (vals[str(k)], -k))
    same(values, fit["validation"], "Validation values")
    same(choices, fit["selected"], "Hyperparameter selection")
    return choices


def ratios(values, budget):
    offers = [(int(vals[j])*(3 if j == 0 else 1), i, j+1)
              for i, vals in enumerate(values) for j in range(2) if vals[j] > 0]
    a = np.zeros(len(values), dtype=int)
    for _, i, k in sorted(offers, key=lambda x: (-x[0],x[1],x[2])):
        if not a[i] and FEES[k] <= budget:
            a[i] = k
            budget -= int(FEES[k])
    return a


def decide(x, fit, selected, record):
    need(np.all(np.diff(x.ids)>0), "ID order")
    weights = fit["weights"]
    nuisance = predictions(x,weights,"T",8)
    forecasts = {"constant": np.broadcast_to(fit["constant"],(x.n,3))}
    actions = {"none": np.zeros(x.n,dtype=int)}
    opt = {}
    for model in GRID:
        p = predictions(x,weights,model,selected[model])
        forecasts[model] = p
        scores = money(x,p)
        actions[model], opt[model] = envelope(scores,x.budget)
        if model == "T":
            actions["risk"] = np.zeros(x.n,dtype=int)
            actions["risk"][np.argsort(p[:,0],kind="stable")[:x.budget//4]] = 1
            actions["ratio"] = ratios(scores,x.budget)
    same(opt, record["opt_vnd"], "Target integer optimum")
    same({m:"".join(str(v) for v in a) for m,a in actions.items()},record["actions"],"Policies")
    need(signature(dict(forecasts, nuisance=nuisance)) == record["forecasts_sha256"], "Forecasts")
    return actions, forecasts, nuisance

