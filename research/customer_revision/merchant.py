"""One public planning cut, shared by both versions. Reveal potential outcomes only afterwards."""
from dataclasses import replace
from hashlib import sha256
import numpy as np

from research.merchant import allocator, books, trial, world
from research.merchant import BUDGET, UNIT, N, SCENES
from . import NOTICE, VERSION


def planning_view(x):
    """A debit cannot initiate a loop on an inactive origin day. Preserve receipt and coverage."""
    return replace(x, debit=np.where(x.on[:, :-1, None], x.debit, 0))


def decide(x):
    return allocator.plan(planning_view(x))


def compare(seed):
    phase = trial.identify(seed)
    x,hidden = world.prepare(seed)
    tag = x.digest()
    before = allocator.plan(x)
    after = decide(x)
    if x.digest()!=tag or any(before[k]!=after[k] for k in ("none","uniform","gross","bank")):
        raise ValueError("unexpected population or control change")
    actions = [before,after]
    commitments = [sha256(trial.canonical(a)).hexdigest() for a in actions]
    tape = world.reveal(x,hidden)
    records = []
    for choices,seal in zip(actions,commitments):
        worlds = {}
        for scene in SCENES:
            outcomes = world.scene(tape,scene)
            metrics, ledger, upper = books.score_options(x,outcomes,scene,choices,BUDGET)
            worlds[scene] = dict(methods=metrics,perfect=list(upper),
                                  daily={k:{j:v.tolist() for j,v in d.items()} for k,d in ledger.items()})
        if sha256(trial.canonical(choices)).hexdigest()!=seal:
            raise ValueError("changed after reveal")
        records.append(dict(notice=NOTICE, seed=seed,phase=phase,n=N,unit=UNIT,
                            tariff=[dict(t) for t in trial.TARIFF], budget_k=2880,input_hash=tag,
                            actions_hash=seal,choices={k:list(v) for k,v in choices.items()},worlds=worlds))
    records[1]["revision"] = VERSION
    old_link = allocator.receipts(x.credit,x.debit)[1]
    new_link = allocator.receipts(x.credit,planning_view(x).debit)[1]
    removed = old_link-new_link
    if (removed<0).any() or removed[x.on[:,:-1]].any():
        raise ValueError("origin filtering")
    info = dict(filtered_cells=int(np.count_nonzero(removed)),filtered_k=int(removed.sum()))
    return records[0],records[1],info


def audit(record):
    from .verify import inspect
    return inspect(record)


def run(seed):
    record = compare(seed)[1]
    errors = audit(record)
    if errors:
        raise ValueError(errors)
    return record

