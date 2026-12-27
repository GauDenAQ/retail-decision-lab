"""Check every submitted action, without invoking run(), solve(), or worker audit()."""

from copy import deepcopy
from math import isclose
from statistics import fmean

from quality.adaptive.reference import paired, holm
from .finance import pricing, reserves
from .operations import shifts, refill
from .renewal import deposits, Renewal
from .storage import (
    CASES,
    INITIAL,
    PLAN_ID,
    NEW_PLAN_ID,
    ROOT,
    NOTICE,
    METHODS,
    DIMENSIONS,
    canonical,
    load_plan,
    replacement,
    open_source,
    capsule,
    sha,
    parse,
    sources,
    require,
)

CHECK = {
    "pricing": pricing,
    "deposits": deposits,
    "reserves": reserves,
    "shifts": shifts,
    "refill": refill,
}
DETAILS = {
    "pricing": ("fees_k", "benefits_k", "overhead_k", "watch_high_fee_pct", "watch_uptake_pct"),
    "deposits": ("cost_k", "organic_interest_k", "negative_paths", "surplus_paths", "bank_k"),
    "reserves": ("capital_k", "over_count", "regions_over_count", "outside_count", "shortfall_k"),
    "shifts": ("on_time", "backlog", "long_wait_count", "repeat_pending", "moved_staff"),
    "refill": ("transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k", "fill_rate"),
}


def reason_for_exclusion():
    """A fixed challenger from the rejected record. No attempt to find an optimum."""
    error = parse((ROOT / "pilots/round1/invalid.json").read_bytes())["record"]
    book = Renewal(error["seed"])
    values = {}
    for key in ("reference", "candidate"):
        rows = error["decisions"][key]["rows"]
        keys = [(v["group"], v["months"], v["bp"]) for v in rows]
        values[key] = book.objective(keys, False)
    require(values["candidate"] > values["reference"] + 1e-5, "old failure not reproduced")
    try:
        book.plan_checks(error["decisions"])
    except ValueError as exc:
        require("candidate dominates reference" in str(exc), "unexpected failure on old record")
        return dict(
            rejected=True,
            objective="nominal",
            reference=values["reference"],
            challenger=values["candidate"],
            difference=values["candidate"] - values["reference"],
        )
    raise ValueError("old P03 failure no longer detected")


def compare_scores(name, record, values):
    require(set(values) == set(METHODS[name]), "computed method set")
    error = 0.0
    for k, value in values.items():
        given = record["methods"][k]["score"]
        require(isclose(given, value, abs_tol=1e-7, rel_tol=0), f"score: {k}")
        error = max(error, abs(given - value))
    return error


def mutate(name, seed, bundle):
    def reject(sample):
        if name == "reserves":
            for obj in sample.values():
                obj["checksum"] = sha(canonical({k: v for k, v in obj.items() if k != "checksum"}))
        try:
            CHECK[name](seed, sample)
        except (AssertionError, ValueError) as exc:
            return type(exc).__name__
        raise ValueError(f"undetected {name} corruption")

    bad = deepcopy(bundle)
    bad["shift"]["methods"]["candidate"]["score"] += 0.25
    reject(bad)
    bad = deepcopy(bundle)
    for record in bad.values():
        choice = record["decisions"]["candidate"]
        if name == "pricing":
            record["certificate"]["ceilings"][0] += 10
        elif name == "reserves":
            choice.append(choice[-1])
        elif name == "deposits":
            choice["rows"].append(choice["rows"][-1].copy())
            record["decisions_hash"] = sha(canonical(record["decisions"]))
        elif name == "shifts":
            choice["starts"][0] = 15
        elif name == "refill":
            update = record["updates"]["candidate"][1]
            update["factor"] += 0.05 if update["factor"] < 1.8 else -0.05
    reject(bad)
    return 2


def evaluate(name, seeds, fetch, source, versions):
    observed = {c: [] for c in CASES}
    extras = {c: [] for c in CASES}
    signatures = []
    gains = []
    worst = []
    attacks = 0
    error = 0.0
    for i, seed in enumerate(seeds, 1):
        try:
            bundle = {}
            for case in CASES:
                b, m = fetch(name, seed, case)
                if not versions:
                    versions.update(parse(m)["versions"])
                r, sig = capsule(name, seed, case, b, m, versions, source)
                bundle[case] = r
                signatures.append([name, seed, case, sig])
            scores = CHECK[name](seed, bundle)
            for case in CASES:
                error = max(error, compare_scores(name, bundle[case], scores[case]))
                observed[case].append(scores[case])
                extras[case].append(
                    {
                        k: {j: card[j] for j in DETAILS[name]}
                        for k, card in bundle[case]["methods"].items()
                    }
                )
            gains.append(fmean(scores[c]["candidate"] - scores[c]["reference"] for c in CASES))
            worst.append(
                min(scores[c]["candidate"] for c in CASES)
                - min(scores[c]["reference"] for c in CASES)
            )
            if i == 1:
                attacks = mutate(name, seed, bundle)
        except Exception as exc:
            raise ValueError(f"{name} cluster {i} ({seed}): {exc}") from exc
    scenarios = {}
    for case, items in observed.items():
        comparisons = {}
        means = {}
        detail = {}
        negative = {}
        for k in METHODS[name]:
            means[k] = fmean(s[k] for s in items)
            negative[k] = sum(s[k] < 0 for s in items)
            detail[k] = {j: fmean(s[k][j] for s in extras[case]) for j in DETAILS[name]}
            if k != "candidate":
                deltas = [s["candidate"] - s[k] for s in items]
                comparisons[k] = {
                    key: value
                    for key, value in paired(deltas).items()
                    if key in ("mean", "wins", "ties", "losses", "ci95")
                }
        scenarios[case] = dict(
            paired=comparisons, means=means, negative_scores=negative, indicators=detail
        )
    return dict(
        clusters=len(gains),
        records=len(signatures),
        scores=len(signatures) * len(METHODS[name]),
        content_hash=sha(canonical(signatures)),
        unit=DIMENSIONS[name][1],
        n=DIMENSIONS[name][0],
        max_abs_score_error=error,
        tamper_cases_rejected=attacks,
        source=source,
        primary=paired(gains),
        worst=paired(worst),
        scenarios=scenarios,
    )


def inspect(path, plan_file, amended=None, initial=False):
    hashes, qa = sources(not initial)
    if initial:
        require(plan_file == INITIAL and amended is None, "only the four original studies")
        plan = load_plan(INITIAL)
    else:
        plan = replacement(plan_file)
    versions = {}
    studies = {}
    with open_source(path, plan, hashes, amended) as fetch:
        for name in METHODS:
            if name in hashes:
                studies[name] = evaluate(name, plan[name], fetch, hashes[name], versions)
    if not initial:
        adjusted = holm({k: v["primary"]["p_two_sided"] for k, v in studies.items()})
        for name, value in adjusted.items():
            studies[name]["holm_p"] = value
    require(sources(not initial) == (hashes, qa), "source drift during replay")
    return dict(
        disclaimer=NOTICE,
        complete=not initial,
        software=versions,
        qa=qa,
        excluded_initial_deposits=reason_for_exclusion(),
        plan_sha256=PLAN_ID if initial else NEW_PLAN_ID,
        clusters=sum(s["clusters"] for s in studies.values()),
        records=sum(s["records"] for s in studies.values()),
        scores=sum(s["scores"] for s in studies.values()),
        max_abs_score_error=max(s["max_abs_score_error"] for s in studies.values()),
        studies=studies,
    )
