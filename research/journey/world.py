"""Synthetic P05 population and paired potential outcomes. No selection routines here."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json

import numpy as np

from retail_lab.world import make_world
from projects.P05.model import generate

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
CONDITIONS = ("base", "fast", "late_harm", "null")
N = 180
CAP = (75, 75)
CHANNELS = ("chat", "call")
DURATION = ((3, 5, 4, 3), (7, 11, 8, 6))


@dataclass(frozen=True)
class Case:
    id: int
    stage: int
    age: int
    consent: bool
    recent: int
    digital: float
    p: tuple
    lift: tuple  # (period, channel), fractions of remaining probability


@dataclass(frozen=True)
class Latent:
    demand: float
    sensitivity: float
    u: tuple
    retained: bool


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf8")


def digest(value):
    return sha256(wire(value)).hexdigest()


def draw(seed, n=N):
    if type(seed) is not int or seed < 0 or type(n) is not int or not 1 <= n <= 500:
        raise ValueError("Expect nonnegative seed and 1..500 cases")
    original, truth = make_world(n, seed)
    raw = generate(original, {})
    draws = truth["rng"].random((n, 5))
    public, hidden = [], []
    for q, row in zip(raw["cases"], draws, strict=True):
        i, k = q["id"], q["stage"]
        if q["prefix"] != list(range(k)):
            raise ValueError("incomplete prefix")
        boost = [[0., 0.], [0., 0.]]
        for a in q["actions"]:
            boost[a["wait"]//24][CHANNELS.index(a["channel"])] = (
                (a["after"] - q["p"][k])/(1-q["p"][k]))
        public.append(Case(i, k, q["age"], q["consent"], q["recent"], q["digital"],
                           tuple(q["p"]), tuple(map(tuple, boost))))
        hidden.append(Latent(float(truth["demand"][i]), float(truth["sensitivity"][i]),
                             tuple(map(float, row[:4])), bool(row[4] >= .08)))
    return tuple(public), tuple(hidden)


def hashes(cases, hidden, scenario, caps):
    public = digest([[asdict(q) for q in cases], caps])
    world = digest([public, [asdict(h) for h in hidden]])
    return public, world, digest([world, scenario])


def probability(q, h, j):
    return min(.99, q.p[j]*h.demand) if q.stage == j else q.p[j]


def speed(q, scenario):
    return min(.96, .40 + .25*q.digital + .34*(scenario == "fast"))


def multiplier(q, h, scenario, period, channel):
    if scenario == "null":
        return 0.
    return h.sensitivity*q.lift[period][channel] - .38*(scenario == "late_harm" and period == 1)


def clamp(x):
    return min(1., max(0., x))


def morning(cases, hidden, scenario, now):
    """The observation at hour 24 exposes a prefix length and retained permission only."""
    states = []
    for q, h in zip(cases, hidden, strict=True):
        j = q.stage
        while j < 4:
            prob = probability(q, h, j)
            if j == q.stage and q.id in now:
                prob = clamp(prob + (1-prob)*multiplier(q, h, scenario, 0, now[q.id]))
            if h.u[j] >= speed(q, scenario)*prob:
                break
            j += 1
        states.append((j, q.consent and h.retained))
    return tuple(states)


def final(cases, hidden, scenario, observations, now, later):
    """Thresholds on the same per-step uniforms. A failed step stops the suffix."""
    result = []
    for q, h, (j, _) in zip(cases, hidden, observations, strict=True):
        while j < 4:
            p = probability(q, h, j)
            if j == q.stage and q.id in now:
                p = clamp(p + (1-p)*multiplier(q, h, scenario, 0, now[q.id]))
            elif q.id in later and j == observations[q.id][0]:
                # Conditional lift on survivors expressed as an unconditional threshold.
                p = max(speed(q, scenario)*p,
                        clamp(p + (1-p)*multiplier(q, h, scenario, 1, later[q.id])))
            if h.u[j] >= p:
                break
            j += 1
        result.append(j)
    return tuple(result)
