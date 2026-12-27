"""P06 inputs, menu, experiment design and common exogenous draws."""

from hashlib import sha256
import json
from typing import NamedTuple
from itertools import product

import numpy as np

from projects.P06 import model
from retail_lab import DISCLAIMER
from retail_lab.world import make_world

N = 1000
H = 4
UNIT = "VND / 4 kỳ và quyết toán"
CASES = ("base", "shift", "reversal", "iid")
METHODS = ("none", "baseline", "reference", "v1", "threshold", "simple",
           "static", "flat_dp", "candidate")
PRIOR = np.array([.5, .3, .2])
TRANS = .7*np.eye(3) + .3*PRIOR
EMIT = .75*np.eye(3) + .25*PRIOR
# spend multiplier / 1000, response multiplier / 1000, early and late cancellations / 10000
MARKETS = ((1000, 1300, 150, 100), (1100, 250, 200, 300), (1200, 500, 400, 3000))
HISTORIES = tuple("".join(str(x) for x in h)
                  for length in range(H) for h in product(range(3), repeat=length))


class Rule(NamedTuple):
    threshold: int
    rate_bp: int
    cap: int


OFF = Rule(0, 0, 0)
FIXED = Rule(3_000_000, 50, 25_000)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                             allow_nan=False).encode()).hexdigest()


def check_request(seed, scenario):
    if (type(seed) is not int or not 0 <= seed < 2**31 or type(scenario) is not str
            or scenario not in CASES):
        raise ValueError("Expected 31-bit seed and supported scenario")


def instance(seed):
    world, truth = make_world(N, seed)
    d = model.generate(world, {})
    return d, truth


def observed(d):
    return {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in d.items()}


def menu(anchors):
    rules = {OFF, FIXED, *anchors.values()}
    rules.update(Rule(0, 25, cap * 1000) for cap in (15, 25, 35, 60))
    rules.update(Rule(0, 50, cap * 1000) for cap in (25, 35))
    rules.update(Rule(t * 1_000_000, r, c * 1000)
                 for t, r, c in product((1, 3, 5, 8), (25, 50), (15, 35)))
    return sorted(rules, key=lambda a: (a.cap, a.threshold, a.rate_bp))


def from_rows(rows):
    return Rule(**rows[0]) if rows else OFF


class Noise(NamedTuple):
    demand: np.ndarray
    interest: np.ndarray
    round_bp: np.ndarray
    cancellations: np.ndarray


class Path(NamedTuple):
    states: list
    signals: list
    noise: list


def _draw(cdf, u):
    return int(np.searchsorted(np.cumsum(cdf)[:-1], u, side="right"))


def path(truth, scenario):
    """The decision tree has already been fixed. All actions share this exogenous path."""
    rng = truth["rng"]
    state_u, signal_u = rng.random((2, H))
    states, signals, noise = [], [], []
    permanent = np.rint(1000 * truth["demand"]).astype(np.int64)
    sensitivity = np.rint(1000 * truth["sensitivity"]).astype(np.int64)
    for t in range(H):
        if t == 0 or scenario == "iid":
            z = _draw(PRIOR, state_u[t])
        elif scenario == "shift":
            z = 2
        elif scenario == "reversal":
            z = 1 if states[-1] == 0 else 0
        elif scenario == "base":
            z = _draw(TRANS[states[-1]], state_u[t])
        else:
            raise ValueError("Unknown scenario")
        states.append(z)
        signals.append(_draw(EMIT[z], signal_u[t]))
        specific = rng.integers(800, 1201, len(permanent))
        noise.append(Noise(permanent*specific//1000, sensitivity,
                           rng.integers(0, 10000, len(permanent)),
                           rng.integers(0, 10000, (10, len(permanent)))))
    return Path(states, signals, noise)

