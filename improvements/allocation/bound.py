"""Scoring-only upper bound on a fixed portfolio's remaining empirical upside."""
from warnings import catch_warnings, filterwarnings

import numpy as np
from scipy.optimize import linprog
from scipy.stats import t

from . import PLAN, DISCLAIMER
from .experiment import seeds, historical
from .policy import proposals
from projects.P08 import model


def tangent(loss, net, anchor):
    # P08 test rows give integer tail mass. Any ties define a valid supporting plane.
    count = round(len(loss)*(1-PLAN["alpha"]))
    index = np.argpartition(loss@anchor, -count)[-count:]
    return net - loss.mean(axis=0) - PLAN["penalty"] * loss[index].mean(axis=0)


def upper(data, anchor, slope, uncertainty=0., offset=0.):
    """Relax only the training loss constraints. Use an absolute-deviation epigraph."""
    b, c = data["old"], data["settings"]
    p, term, region = np.asarray(data["keys"]).T
    a = np.vstack([*(p == j for j in range(3)), *(region == j for j in range(4)), term == 1])
    identity = np.eye(len(b))
    fee = c["fee"]*.005
    if np.max(uncertainty) > fee:
        raise ValueError("Insufficient precision for deviation bound")
    with catch_warnings():
        filterwarnings("ignore", message="Unrecognized options detected.*threads")
        res = linprog(
            np.r_[-slope, np.full(len(b), fee)-uncertainty],
            A_ub=np.block([[a, np.zeros_like(a)], [identity, -identity], [-identity, -identity]]),
            b_ub=np.r_[[c["product_max"]]*3, [c["region_max"]]*4, 1-c["min_short"], b, -b],
            A_eq=[np.r_[np.ones(len(b)), np.zeros(len(b))]], b_eq=[1.],
            bounds=[(0, c["cell_max"])]*len(b) + [(0, None)]*len(b),
            method="highs", options={"threads": 1},
        )
    if not res.success:
        raise RuntimeError(res.message)
    return c["fund"]*(-res.fun - slope@anchor + fee*np.abs(anchor-b).sum() + offset)


def diagnostic():
    # No training or original scoring seeds here. Only deterministic contract terms are reused.
    data, _ = historical(seeds("development")[0])
    b = data["old"]
    anchor = proposals(data)["fill"]
    sample = seeds("diagnostic")
    n = len(sample)
    family = len(PLAN["common"])*(len(b)+1)
    crit = t.ppf(1 - (1-PLAN["confidence"])/(2*family), n-1) / np.sqrt(n)
    report = dict(notice=DISCLAIMER, blocks=n, groups={})
    for name, rho in PLAN["common"].items():
        gradients = []
        for seed in sample:
            loss = model.shocks(np.random.default_rng(seed), PLAN["test_n"], rho, data["keys"])
            gradients.append(tangent(loss, data["pre"], anchor))
        g = np.asarray(gradients)
        g -= (g@b)[:, None]
        mu = g.mean(axis=0)
        margin = crit*g.std(axis=0, ddof=1)
        shift = crit*(g@(anchor-b)).std(ddof=1)
        report["groups"][name] = dict(finite_panel=upper(data, anchor, mu),
                                      approximate_upper=upper(data, anchor, mu, margin, shift),
                                      slope=mu.tolist(), radius=margin.tolist(), shift=shift)
    return report
