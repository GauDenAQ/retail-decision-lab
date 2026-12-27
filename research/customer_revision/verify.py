"""Independent controls for a revised merchant record, including the perfect-information bound."""
from dataclasses import replace
from hashlib import sha256

import numpy as np

from research.merchant import audit as legacy
from research.merchant import world, trial, METHODS, SCENES, UNIT
from . import VERSION, NOTICE

COST = np.array([0,1,2,3,2,4,6])
DECISION_EPS = 1e-9
DISCRETE = {"sales","internal","returns","withdrawals","credits","debits","sale_days","sale_days_post"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def certificate(values, eligible, cap, choice):
    """Compare the witness to the preferred option for every relevant prefix capacity.
    Include unused budget in every prefix. Prefix t has capacity cap minus later spend.
    """
    spent = legacy.feasible(choice,eligible,cap)
    require(values.shape==(len(eligible),7) and np.isfinite(values).all()
            and (values[:,0]==0).all(),"package matrix")
    remaining = cap-spent
    offsets = np.arange(cap+1)[None,:]-COST[:,None]
    frontier = np.zeros(cap+1)
    for i in np.flatnonzero(eligible):
        proposals = frontier[np.maximum(offsets,0)] + values[i,:,None]
        proposals[offsets<0] = -np.inf
        # Reproduce the declared strict pairwise comparison, not a cost-total tolerance.
        selected = np.zeros(cap+1,dtype=np.uint8)
        best = proposals[0].copy()
        for j in range(1,7):
            if values[i,j] > DECISION_EPS:
                mask = proposals[j] > best+DECISION_EPS
                selected[mask] = j
                best[mask] = proposals[j,mask]
        remaining += int(COST[choice[i]])
        require(selected[remaining]==choice[i],"package or tie mismatch")
        frontier = best
    require(remaining==cap,"capacity")
    return float(frontier[-1])


def exact_days(given, expected):
    legacy.same(given,expected)
    for k in DISCRETE:
        require(np.array_equal(given[k],expected[k]),"nonintegral or changed daily count/flow "+k)


def validate_plan(x,picks):
    # Rebuild usable debits from an index of active origins. No use of the planning adapter.
    allowed = x.consent & (x.recent<2)
    debit = np.zeros_like(x.debit)
    i,t = np.nonzero(x.on[:,:90] & x.covered)
    debit[i,t] = x.debit[i,t]
    valid = replace(x,debit=debit)
    require(type(picks) is dict and set(picks)==set(METHODS),"methods")
    for v in picks.values():
        legacy.feasible(v,allowed,192)
    require(not any(picks["none"]),"natural")
    require(list(picks["uniform"])==(allowed & (allowed.cumsum()<=192)).astype(int).tolist(),"uniform")
    prices = legacy.valuations(valid)
    for k,values in prices.items():
        certificate(values,allowed,192,picks[k])
    ranked = sorted((-prices["candidate"][i,j]/COST[j],i,j)
                    for i in np.flatnonzero(allowed) for j in range(1,7))
    greedy = [0]*len(allowed)
    spare = 192
    for neg,i,j in ranked:
        if neg < -DECISION_EPS and greedy[i]==0 and COST[j]<=spare:
            greedy[i] = j
            spare -= COST[j]
    require(greedy==list(picks["greedy"]),"greedy")


def inspect(record):
    try:
        require(type(record) is dict and set(record)=={
            "revision","notice","seed","phase","n","unit","budget_k","tariff",
            "input_hash","actions_hash","choices","worlds"},"record fields")
        seed = record["seed"]
        require(record["revision"]==VERSION and record["notice"]==NOTICE and record["unit"]==UNIT
                and type(record["n"]) is int and record["n"]==320
                and type(record["budget_k"]) is int and record["budget_k"]==2880
                and trial.canonical(record["tariff"])==trial.canonical(trial.TARIFF)
                and record["phase"]==trial.identify(seed),"metadata")
        x,h = world.prepare(seed)
        picks = record["choices"]
        require(record["input_hash"]==x.digest() and record["actions_hash"]==
                sha256(trial.canonical(picks)).hexdigest(),"input or actions")
        validate_plan(x,picks)
        tape = world.reveal(x,h)
        require(set(record["worlds"])==set(SCENES),"worlds")
        allowed = x.consent & (x.recent<2)
        for sc in SCENES:
            r = record["worlds"][sc]
            require(set(r)=={"methods","daily","perfect"} and
                    set(r["methods"])==set(r["daily"])=={*METHODS,"perfect"},"branch")
            raw = legacy._independent_tapes(tape,sc)
            active, balance, prices = legacy._levels(x,raw,tape,sc)
            best = certificate(prices,allowed,192,r["perfect"])
            for name,choice in {**picks,"perfect":r["perfect"]}.items():
                metrics,daily = legacy._independent_score(raw,active,balance,choice,best)
                legacy.same(r["methods"][name],metrics)
                exact_days(r["daily"][name],daily)
        return []
    except (ValueError,TypeError,ArithmeticError,KeyError,IndexError,AttributeError) as exc:
        return [str(exc)]

