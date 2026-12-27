"""RDL-29. Batch one development seed with all four prespecified regimes."""

from __future__ import annotations

import numpy as np
from scipy.special import expit

from studies.retention.cohort import features
from studies.retention.learner import basis, by_value, estimate

from . import experiment
from .gates import design, stop_rules
from .population import CONTACT, LATER_CAP, NOTICE, PILOT_CAP, SCENARIOS, UNIT, generate


def run(seed: int) -> dict:
    data = generate(seed)
    fits = estimate(data.pre)
    p = data.pre.profiles
    initial = by_value(p, fits.candidate, CONTACT, PILOT_CAP)
    assignment = design(p, initial, fits.candidate, data.coins)
    trials = {}
    for regime in SCENARIOS:
        early = experiment.future(p, data.early_truth, regime, later=False)
        trial = experiment.observed_trial(assignment, early, data.early_truth.u, data.available)
        trials[regime] = dict(ledger=trial, gate=stop_rules(trial))
    # No information on the later cohort is consumed until the gates are frozen.
    w = np.array(fits.proof["projection"])
    predicted = expit(basis(features(data.later)) @ w.T)
    later = by_value(data.later, predicted, CONTACT, LATER_CAP)
    for regime, part in trials.items():
        part.update(experiment.score(data, initial, later, regime, part["ledger"], part["gate"]))
    return dict(
        notice=NOTICE,
        unit=UNIT,
        seed=seed,
        input_hash=data.digest(),
        proof=fits.proof,
        initial=initial,
        later=later,
        scenarios=trials,
    )


def audit(record: dict) -> list[str]:
    from .validator import verify

    return verify(record)
