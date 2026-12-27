"""Descriptive diagnostics written after the protocol. No planning or tuning of its own."""

from argparse import ArgumentParser
import json

import numpy as np

from . import NOTICE, SCENES, UNIT
from . import allocator, books, trial, world
from .experiment import freeze


def case(seed):
    freeze()
    record = trial.run(seed)
    x, hidden = world.prepare(seed)
    before, after = (np.array(record["choices"][k]) for k in ("reference","candidate"))
    masks = {
        "bỏ hỗ trợ": (before != 0) & (after == 0),
        "thêm hỗ trợ": (before == 0) & (after != 0),
        "đổi gói": (before * after != 0) & (before != after),
        "giữ nguyên": (before == after),
    }
    ix = np.arange(len(before))
    tape = world.reveal(x, hidden)
    changes = np.empty((len(before), 3))
    for j,name in enumerate(SCENES):
        value = books.counterfactuals(x, world.scene(tape,name), name).profit
        changes[:,j] = value[ix,after]-value[ix,before]
        metric = record["worlds"][name]["methods"]
        difference = metric["candidate"]["score"] - metric["reference"]["score"]
        if abs(changes[:,j].sum()-difference) > 1e-6:
            raise ValueError("Missing contribution")
    detail = {k: dict(households=int(mask.sum()),
                      score_difference=dict(zip(SCENES,changes[mask].sum(axis=0).tolist())))
              for k,mask in masks.items()}
    # One deliberately selected illustration. It does not determine the population estimate.
    i = int(np.argmin(changes[:,2]))
    total, matched = allocator.receipts(x.credit,x.debit)
    example = dict(index=i, reference=int(before[i]), candidate=int(after[i]),
                   coverage=float(x.coverage[i]), receipts_k=int(total[i].sum()),
                   matched_k=int(matched[i].sum()),
                   clipped_k=min(float(total[i].sum()), float(matched[i].sum()/x.coverage[i])),
                   score_difference=dict(zip(SCENES,changes[i].tolist())))
    return dict(notice=NOTICE, unit=UNIT, phase=record["phase"], seed=seed,
                difference="candidate - reference", changes=detail, lowest_switch=example)


def threshold():
    """Algebraic sensitivity of the registered mean. No probability estimate."""
    d = json.loads((trial.ROOT/"evaluation.json").read_text(encoding="utf-8"))
    means = [d["descriptive_candidate_minus"][s]["reference"]["mean"] for s in SCENES]
    constant = (means[0]+means[1])/2
    slope = means[2]-constant
    p = None if not slope or not 0 <= (-constant/slope) <= 1 else -constant/slope
    return dict(intercept_k=constant, slope_k=slope, switch_weight_zero=p)


if __name__ == "__main__":
    parser = ArgumentParser(description=NOTICE)
    parser.add_argument("--seed", required=True, type=int)
    opt = parser.parse_args()
    print(json.dumps(dict(**case(opt.seed), posthoc_evaluation_sensitivity=threshold()),
                     ensure_ascii=False, allow_nan=False, indent=2))
