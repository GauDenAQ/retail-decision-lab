"""Recreate all three trial cohorts. Share only the generic population generator."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import expit
from src.retail_lab import world

from .inputs import ROOT, need

FEES = np.array([0, 4, 12], dtype=np.int64)
DAYS = (-240, -120, 0)
N = (32768, 8192, 4096)
DESIGN = np.array([[.35, .15, .50], [.35, .50, .15], [.40, .30, .30]])
need(Path(world.__file__).resolve() == ROOT / "src/retail_lab/world.py", "Wrong project root")


def signature(fields):
    digest = sha256()
    for name in sorted(fields):
        ary = np.asarray(fields[name])
        enc = {"b": "u1", "i": "<i8", "f": "<f8", "u": "<u8"}[ary.dtype.kind]
        digest.update(f"{name}:{enc}:{ary.shape};".encode())
        digest.update(ary.astype(enc).tobytes())
    return digest.hexdigest()


def build(seed, period):
    n, day = N[period], DAYS[period]
    streams = np.random.SeedSequence([seed, 88, period]).spawn(3)
    person = int.from_bytes(streams[0].generate_state(4, dtype="<u4").tobytes(), "little")
    population, unobserved = world.make_world(n, person)
    current = population["activity"]
    previous = np.clip(current + population["rng"].normal(.16, .19, n), 0., 1.)
    selected = np.flatnonzero(np.logical_and.reduce(
        [population["consent"], current <= .65, previous-current >= .08, population["recent"] < 2]))
    unknown = population["rng"].random(n)[selected] < (.08, .15, .24)[period]
    digital = population["digital"][selected]
    raw = dict(day=day, level=current[selected], decline=(previous-current)[selected],
               uid=selected+sum(N[:period]), digital=np.where(unknown, np.nan, digital))
    raw.update({k: population[k][selected] for k in ("consent", "segment", "recent", "spend")})
    stratum = np.select([unknown, digital >= .5], [2, 1], 0)
    e = DESIGN[stratum]
    count = len(selected)
    draw = np.random.default_rng(streams[1]).random(n)[selected]
    arm = np.select([draw < e[:,0], draw < e[:,0]+e[:,1]], [0, 1], 2)
    last = day+90+np.random.default_rng(streams[2]).integers(6, size=n)[selected]
    need(int(last.max()) <= (-120, 0, 95)[period] and last.min() >= day+90, "Maturity")
    miss = np.where(unknown, .5, digital)
    diff = raw["level"]-.4
    z = np.column_stack([np.ones(count), 3*diff, 2*(miss-.5), 4*(raw["decline"]-.25),
                         raw["recent"], raw["segment"]-1., 4*(miss-.5)*diff, unknown])
    margin = 70.0 + np.minimum(.009 * raw["spend"], 200)
    # Do not attach simulator outcomes to the policy input.
    x = SimpleNamespace(z=z, ids=raw["uid"], group=stratum, budget=n*3//4, n=count,
                        margin=margin, digest=signature(raw), raw=raw)
    u = SimpleNamespace(action=arm, prop=e, date=day, arrive=last, coin=unobserved["u"][selected],
                        digital=2*(digital-.5), product=4*(digital-.5)*diff,
                        demand=unobserved["demand"][selected])
    return x, u


def reveal(x, u, regime):
    need(u.date == 0 or regime == "future", "Altered past")
    _, a, _, fall, repeat, group, _, _ = x.z.T
    # Calculate on unmasked features for simulation, never for training or prediction.
    b = -.45 + 1.22*a + .30*u.digital - .64*fall - .18*repeat + .12*group + .00028*u.date
    d1 = .34 + .97*u.digital + .22*a - .43*repeat - .15*fall + .12*u.product
    d2 = .19 - .70*u.digital + .24*fall - .36*repeat + .17*group
    offset = np.column_stack([d1, d2])*u.demand[:,None]
    if regime == "null":
        offset.fill(0)
    elif regime == "shock":
        offset -= .8
    else:
        need(regime == "future", "Unknown regime")
    p = expit(np.column_stack([b, b[:,None]+offset]))
    y = (u.coin < p[np.arange(x.n), u.action]).astype(np.int64)
    return SimpleNamespace(y=y, a=u.action, e=u.prop, observed=u.arrive, day=u.date), p


def ess(w):
    return float(w.sum()**2 / np.square(w).sum()) if w.size else None


def log_report(x, log):
    counts = [[int(((x.group == g) & (log.a == a)).sum()) for a in range(3)] for g in range(3)]
    need(np.min(counts) >= 1, "Empty randomization cell")
    fields = dict(observed=log.observed, arm=log.a, probability=log.e, y=log.y)
    return dict(n=x.n, day=log.day, last=int(log.observed.max()), digest=signature(fields),
                counts=counts, max_weight=1/.15, min_probability=.15,
                fee_k=int(FEES[log.a].sum()), ess=[ess(1/log.e[log.a == i,i]) for i in range(3)])

