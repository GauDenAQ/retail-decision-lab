"""Training-only rules for the balanced 3 by 2 by 4 synthetic portfolio."""

import numpy as np
from scipy.optimize import minimize
from scipy.special import ndtr, ndtri

from projects.P08 import model


def proposals(data):
    """Fixed structural rules before imposing the sample loss cap."""
    b = data["old"]
    idx = {tuple(k): j for j, k in enumerate(data["keys"])}
    c = data["settings"]
    u = b[idx[0, 0, 3]]
    room = c["cell_max"] - u
    size = sum(b[j] for (p, t, g), j in idx.items() if t == 0) - c["min_short"]
    if len(idx) != 24 or not np.allclose(b, 1/24) or not u <= room <= size <= 2*u:
        raise ValueError("Only the standard balanced P08 design is supported")

    def moved(debits, credits):
        w = b.copy()
        for p, g, q in debits:
            w[idx[p, 0, g]] -= q
        for p, g, q in credits:
            w[idx[p, 1, g]] += q
        return w

    debits = [(0, 3, u), (0, 2, size-u)]
    credit = [(2, 0, room)]
    return {
        "term": b + size * (2*np.asarray(data["keys"])[:, 1]-1) / 12,
        "spread": moved([(0, j, size/4) for j in range(4)], [(2, j, size/4) for j in range(4)]),
        "paired": moved(debits, [(2, 0, u), (2, 1, size-u)]),
        "short_move": moved([(0, 3, u), (0, 2, room-u)], credit),
        "middle": moved([(0, 3, u), (1, 3, room-u)], credit),
        "fill": moved(debits, credit + [(2, 1, size-room)]),
    }


def clip_to_history(data, target):
    b, loss = data["old"], data["loss"]
    slack = data["settings"]["loss_limit"] - loss @ b
    if min(slack) < 0:
        raise ValueError("Fixed comparator infeasible")
    changes = loss @ (target-b)
    rising = changes > 0
    scale = min(1., np.min(slack[rising] / changes[rising], initial=1.))
    return b + scale * (target-b)


def moments(keys, loss, stress):
    """Main effects for expected losses and exchangeable log-loss covariances."""
    design = np.column_stack((np.ones(len(keys)), keys))
    mean = design @ np.linalg.lstsq(design, loss.mean(axis=0), rcond=None)[0]
    raw = np.cov(np.log(loss).T)
    same = (keys[:, None, :] == keys[None, :, :]) @ np.array([1, 2, 4])
    cov = np.zeros_like(raw)
    for i in range(8):
        cov[same == i] = raw[same == i].mean()
    common = (1-stress)*cov + stress*np.diag(cov).mean()
    return mean, np.expm1(common) * np.outer(mean, mean)


def smooth(data, stress):
    """Fit lognormal portfolio tail by two moments, imposing all training constraints."""
    keys, b, loss = np.array(data["keys"]), data["old"], data["loss"]
    c, m = data["settings"], len(b)
    mu, cov = moments(keys, loss, stress)
    tail, penalty, fee = 1-c["alpha"], c["penalty"], .005*c["fee"]
    q = ndtri(tail)

    def objective(x):
        w = x[:m]
        mean, var = w@mu, w@cov@w
        sigma = np.sqrt(np.log1p(var/mean**2))
        z = q + sigma
        ratio = ndtr(z)/tail
        density = np.exp(-z*z/2)/np.sqrt(2*np.pi)
        grad = mu*ratio + density*(mean*(cov@w)-var*mu)/(tail*sigma*(mean**2+var))
        net = (mu-data["pre"])@w + penalty*mean*ratio + fee*x[m:].sum()
        return 100*net, 100*np.r_[mu-data["pre"] + penalty*grad, np.full(m, fee)]

    p, t, g = keys.T
    # If all assets in a scenario are below the cap, every convex combination is too.
    active = loss[loss.max(axis=1) > c["loss_limit"]]
    a = np.vstack([*(p == j for j in range(3)), *(g == j for j in range(4)), t == 1, active])
    limits = np.r_[[c["product_max"]]*3, [c["region_max"]]*4, 1-c["min_short"],
                   np.full(len(active), c["loss_limit"])]
    eye = np.eye(m)
    lhs = np.block([[a, np.zeros_like(a)], [eye, -eye], [-eye, -eye]])
    rhs, one = np.r_[limits, b, -b], np.r_[np.ones(m), np.zeros(m)]
    fit = minimize(
        objective, np.r_[b, np.zeros(m)], bounds=[(0, c["cell_max"])]*m + [(0, 1)]*m,
        jac=True, method="SLSQP",
        constraints=[dict(type="eq", fun=lambda x: one@x-1, jac=lambda x: one),
                     dict(type="ineq", fun=lambda x: rhs-lhs@x, jac=lambda x: -lhs)],
        options={"maxiter": 200, "ftol": 1e-9},
    )
    if not fit.success:
        raise RuntimeError(fit.message)
    return fit.x[:m]


def decisions(data):
    """No random seed, scoring parameters, truth, or calibration sample enters here."""
    def lp(d, solver):
        r = solver(d, {})
        if r["method"] not in ("mean_lp", "cvar_lp"):
            raise ValueError("Unsolved historical LP")
        return np.array([a["weight"] for a in r["rows"]])

    b = data["old"]
    empirical = lp(data, model.solve)
    free = {**data, "settings": {**data["settings"], "fee": 0.}}
    result = dict(fixed=b, profit=lp(data, model.mean_only), empirical=empirical,
                  free_fit=lp(free, model.solve), smooth=smooth(data, 0), cautious=smooth(data, .5))
    for percent in (10, 25, 50):
        result[f"shrink{percent}"] = b + (percent/100)*(empirical-b)
    for name, w in proposals(data).items():
        result[name] = clip_to_history(data, w)
    return result
