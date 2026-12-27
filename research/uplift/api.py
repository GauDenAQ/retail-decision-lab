"""A paired study seed contains one set of plans and three scoring environments."""

from hashlib import sha256
import json

from threadpoolctl import threadpool_limits

from . import DEVELOPMENT, NOTICE, SCENES, UNIT
from .learn import decide, fit
from .schema import signature
from .score import assess, check_allocation
from .simulate import generate, history, reveal
from .verify import verify_value


def canonical(value):
    return json.dumps(
        value, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":")
    )


def fingerprint(value):
    return sha256(canonical(value).encode("utf-8")).hexdigest()


def parse_record(text):
    """Reject duplicate fields before JSON decoding can silently discard values."""

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Ambiguous duplicate record key")
            result[key] = value
        return result

    value = json.loads(text, object_pairs_hook=unique)
    canonical(value)
    return value


def _snapshot(train, valid, fitted, x, plan):
    decisions = {name: "".join(map(str, a.tolist())) for name, a in plan.actions.items()}
    inputs = dict(
        train=train.x.digest(),
        validation=valid.x.digest(),
        target=x.digest(),
        train_log=train.report(),
        validation_log=valid.report(),
        n=x.count,
        budget_k=x.budget,
    )
    return dict(
        inputs=inputs,
        fit=fitted.proof(),
        actions=decisions,
        opt_vnd=plan.opt_vnd,
        forecasts_sha256=signature(**plan.forecasts, nuisance=plan.nuisance),
    )


def _experiment(seed):
    """The command-line driver validates the confirmation commitment before this call."""
    train, valid = history(seed)
    fitted = fit(train, valid)
    x, future = generate(seed, 0)
    plan = decide(x, fitted)
    check_allocation(x, plan)
    frozen = _snapshot(train, valid, fitted, x, plan)
    commitment = fingerprint(frozen)

    environments = {}
    for scene in SCENES:
        log, truth = reveal(x, future, scene)
        entry = assess(plan, log, truth, future.shared_u)
        for name, actions in plan.actions.items():
            verify_value(
                log,
                actions,
                plan.nuisance,
                plan.forecasts["R" if name == "R" else "T"],
                truth,
                future.shared_u,
                entry["methods"][name],
            )
        environments[scene] = entry
    if fingerprint(_snapshot(train, valid, fitted, x, plan)) != commitment:
        raise ValueError("Decision record changed after scoring")
    record = dict(
        notice=NOTICE,
        unit=UNIT,
        seed=seed,
        frozen_sha256=commitment,
        **frozen,
        environments=environments,
    )
    canonical(record)
    return record


def run(seed: int):
    """Single-seed API for development only."""
    if type(seed) is not int or seed not in DEVELOPMENT:
        raise ValueError("Single-run API restricted to development seeds")
    with threadpool_limits(limits=1):
        return _experiment(seed)


def audit(record):
    """Strict regeneration in the same numerical environment, including all metrics."""
    if not isinstance(record, dict) or canonical(record) != canonical(run(record.get("seed"))):
        raise ValueError("Posted development record differs from fresh replay")
