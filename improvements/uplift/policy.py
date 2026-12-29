"""Learn from one observed action only. Never read potential outcomes at allocation."""
from dataclasses import dataclass
import numpy as np
from projects.P11.flows import economics
from .market import N, Observed, COST


@dataclass(frozen=True)
class Model:
    response: np.ndarray
    retention: np.ndarray


def randomize(seed, eligible):
    lottery = np.repeat(np.arange(3), [155, 75, 20])
    np.random.default_rng([seed, 810]).shuffle(lottery)
    lottery[~eligible] = 0
    return lottery


def basis(x):
    """Interactions with the digital share proxy and the size of the business."""
    d = x.digital
    sales = x.sales/2000000
    size = x.orders/30
    h = np.column_stack([np.ones(len(d)), d, d*d, d*d*d, (d-.70).clip(0),
                         (d-.80).clip(0), (d-.90).clip(0), x.active, x.active**2])
    return np.column_stack([h, h*sales[:, None], h*size[:, None],
                            x.balance/20000000, x.returning/50000,
                            (x.balance-x.internal)/1e7, x.region/3])


def ridge(x, y):
    eye = np.eye(x.shape[1])
    eye[0, 0] = 0
    return np.linalg.solve(x.T@x + 3*eye, x.T@y)


def train(trials):
    """Four folds by market. Regression-adjusted inverse propensity targets."""
    a, v, status, x, fold = [], [], [], [], []
    for idx, (hist, offers, observed, active) in enumerate(trials):
        elig = hist.eligible
        x.append(basis(hist)[elig])
        a.extend(offers[elig])
        v.extend(observed[elig])
        status.extend(active[elig])
        fold.extend([idx % 4]*int(elig.sum()))
    a, v, status, x, fold = map(np.asarray, (a, v, status, np.vstack(x), fold))
    score = np.zeros((len(v), 3))
    for j in range(4):
        outside = fold != j
        for k, p in enumerate((.62, .30, .08)):
            mask = outside & (a == k)
            inv = ~outside
            raw = x[inv]@ridge(x[mask], v[mask])
            score[inv, k] = raw+(a[inv] == k)*(v[inv]-raw)/p
    outcome = ridge(x, score[:, 1:]-score[:, :1])
    return Model(outcome, ridge(x[a == 0], status[a == 0]))


def optimal(gain, eligible, budget=200, sessions=20):
    """Maximize positive value in integer dong. A budget unit costs 10,000."""
    if (eligible.ndim != 1 or eligible.dtype != bool or len(eligible) > N or
            type(budget) is not int or type(sessions) is not int or budget > 200 or sessions > 20 or
            gain.shape != (len(eligible), 2) or not np.isfinite(gain).all() or budget < 0 or
            sessions < 0 or np.max(np.abs(gain), initial=0) > 1e12):
        raise ValueError("invalid offer data")
    gain = np.rint(gain).astype(np.int64)
    picks = np.zeros(len(eligible), dtype=np.int8)
    dp = np.zeros((sessions+1, budget+1), dtype=np.int64)
    labels = []
    for i in np.flatnonzero(eligible & (gain.max(axis=1) > 0)):
        row = dp.copy()
        actions = np.zeros(dp.shape, dtype=np.int8)
        for a, s, b in ((1, 0, 1), (2, 1, 5)):
            if gain[i, a-1] <= 0 or b > budget or s > sessions:
                continue
            take = dp[:sessions+1-s, :budget+1-b]+gain[i, a-1]
            view = row[s:, b:]
            actions[s:, b:][take > view] = a
            np.maximum(view, take, out=view)
        labels.append((i, actions))
        dp = row
    for i, acts in reversed(labels):
        a = acts[sessions, budget]
        picks[i] = a
        sessions -= int(a == 2)
        budget -= int(COST[a]//10000)
    return picks


def priority(score, eligible):
    order = np.argsort(-score, kind="stable")
    queue = order[eligible[order]]
    out = np.zeros(len(eligible), dtype=np.int8)
    out[queue[:20]] = 2
    out[queue[20:120]] = 1
    return out


def p11(x, rate=.02):
    """Use P11's two 30-day kernels, repriced for the capped actions."""
    gross = x.sales+x.internal/2
    data = dict(household=np.arange(N), digital=x.digital, activity=x.active,
                turnover=gross/1000, internal=(x.internal/2)/np.maximum(gross, 1),
                region=x.region, segment=np.minimum(2, (x.orders/25).astype(int)))
    out = economics(data, dict(season=1, persistence=1, internal_scale=1,
                              take_rate=15, funding_rate=100*rate, unit_k=0))
    return out["profit"][:, [1, 4]]*1000-COST[1:]


def allocate(x: Observed, model):
    f = basis(x)
    prediction = f@model.response
    p = optimal(prediction, x.eligible)
    keep = np.clip(f@model.retention, 0, 1)
    # Supplementary, deliberately strong rule. Rank by external sales after
    # excluding accounts that already have very high digital activity.
    simple = priority(x.sales, x.eligible & (x.digital < .75))
    return dict(simple=simple, none=np.zeros(N, dtype=np.int8),
                sales=priority(x.sales, x.eligible),
                retain=priority(keep, x.eligible),
                p11=optimal(p11(x), x.eligible),
                learned=p)
