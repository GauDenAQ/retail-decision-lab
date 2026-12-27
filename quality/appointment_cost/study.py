"""Replay public development schedules, with a strict boundary between choice and outcome."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import io
import json
from time import perf_counter, process_time
import zipfile

from quality.shift_review import DEV, SCENES, digest, encode, identical, require
from quality.shift_review.check import LOCK
from quality.shift_review.ledger import Shift
from quality.shift_review.panel import CASES, load, read, record, sha
from quality.shift_review.source import create

from . import DELAYS, FEES, HERE, LAWS, NOTICE, ORDER, PROTOCOL_SHA256, RULES, UNIT
from .choice import locate
from .details import export, observed, prepare, verify_curves
from .oracle import validate as verify_expectations

SAMPLE = tuple((seed, scene) for seed in DEV for scene in SCENES)


def inputs():
    require(sha(read(HERE/"PROTOCOL.md")) == PROTOCOL_SHA256, "exploration protocol changed")
    files, key = load()
    require(key == LOCK, "different development panel")
    bundle = zipfile.ZipFile(io.BytesIO(files["records.zip"]))
    expected = [f"{p}-{s}-{k}.json" for p, s, k in CASES]
    if bundle.namelist() != expected:
        bundle.close()
        raise ValueError("archive inventory")
    return bundle


def select_fields(obj):
    """The planner gets only an independently validated schema, never pair identifiers."""
    return obj["problem"], {name: obj["decisions"][name]["routes"] for name in ORDER}


def freeze(bundle):
    prepared = {}
    elapsed = 0.
    for seed, scene in SAMPLE:
        raw = bundle.read(f"small-{seed}-{scene}.json")
        visible = select_fields(json.loads(raw))
        started = perf_counter()
        choice = prepare(*visible)
        elapsed += perf_counter() - started
        if scene == "cluster":
            require(choice == prepared[seed,"slowdown"], "different choices from identical signals")
        prepared[seed,scene] = choice
    require(len({p.visible_hash for p in prepared.values()}) == 3 * len(DEV), "pair count")
    return prepared, elapsed


def inspect(bundle, seed, scene, plan):
    """Score only after all decisions have been made. Verify against the independent ledger."""
    obj = record(bundle.read(f"small-{seed}-{scene}.json"))
    identical([obj["seed"], obj["profile"], obj["scenario"]], [seed,"small",scene], "wrong id")
    problem, routes = select_fields(obj)
    require(plan.visible_hash == digest(dict(problem=problem, routes=routes)), "different visible input")
    require(digest(problem) == obj["input_hash"] and digest(obj["decisions"]) == obj["decisions_hash"],
            "public fingerprint")
    public, durations = create(seed, scene, "small")
    identical(problem, public, "appointment list, skills and locks")
    verify_curves(plan)
    verify_expectations(problem, routes, plan.cohort, plan.prefix, plan.estimates)
    b = Shift(public)
    outcomes = {}
    slots = set(b.original) - set(b.frozen)
    for name in ORDER:
        receipt = b.settle(routes[name], durations)
        identical(receipt, obj["methods"][name], "actual ledger")
        value = plan.estimates[name]["I"].score - plan.prefix
        identical(round(value), obj["decisions"][name]["expected"], "original forecast")
        tab = observed(receipt["items"])
        require(tab["score"] == receipt["score"] and tab["cancelled"] == receipt["cancelled"],
                "cash or cancellations")
        served = {q["id"]:q["start"] for q in receipt["items"] if q["worker"] is not None}
        for i, h in enumerate(DELAYS):
            hits = sum(served[x] - b.original[x][1] <= h for x in slots.intersection(served))
            identical(tab["bad"][i], plan.cohort - hits, "strict deadline")
        outcomes[name] = tab
    return outcomes


def metrics(plan, realized, scene, h, fee):
    """Paired changes relative to reference. The realized oracle sees the path after execution."""
    law = "C" if scene == "cluster" else "I"
    index = DELAYS.index(h)
    observed_gain = {k:v["score"] - fee*v["bad"][index] for k,v in realized.items()}
    expected = {k:plan.estimates[k][law] for k in ORDER}
    modeled = {k:v.score - fee*v.bad(h) for k,v in expected.items()}
    actual_top, model_top = max(observed_gain.values()), max(modeled.values())
    best = next(k for k in ORDER if modeled[k] == model_top)
    raw = realized["reference"]
    ref = expected["reference"]
    for rule in (*RULES, *ORDER):
        if rule in RULES:
            key = locate(plan.boundaries[h, rule], fee).selected
            if fee in FEES:
                require(key == plan.choices[h, fee, rule], "changed choice after scoring")
        else:
            key = rule
        adverse = realized[key]["bad"][index]
        score_delta = realized[key]["score"] - raw["score"]
        bad_delta = adverse - raw["bad"][index]
        model_delta = modeled[key] - modeled["reference"]
        gain_delta = observed_gain[key] - observed_gain["reference"]
        gaps = []
        for m in LAWS:
            new, old = plan.estimates[key][m], plan.estimates["reference"][m]
            gaps.append(new.score - old.score - fee*(new.bad(h) - old.bad(h)))
        require(gain_delta == score_delta - fee*bad_delta, "cash adjustment")
        require(model_top >= modeled[key] and actual_top >= observed_gain[key], "clairvoyant upper bound")
        if rule == "R":
            require(min(gaps) >= 0, "negative robust expectation")
        if rule == law:
            require(key == best, "known model tie break")
        yield rule, dict(
            name=key, expected_score=expected[key].score, expected_bad=expected[key].bad(h),
            expected_utility=modeled[key], expected_gain=model_delta, expected_worst_gain=min(gaps),
            expected_score_change=expected[key].score-ref.score,
            expected_bad_change=expected[key].bad(h)-ref.bad(h),
            score=realized[key]["score"], bad=adverse, utility=observed_gain[key],
            gain=gain_delta, score_change=score_delta, bad_change=bad_delta,
            model_gap=model_top-modeled[key], path_gap=actual_top-observed_gain[key],
            model_upper=model_top, path_upper=actual_top)


def average(values):
    return round(float(Fraction(sum(values), len(values))), 6)


def summary(rows):
    output = []
    for (scene, h, fee, rule), series in rows.items():
        require(tuple(series) == DEV, "incomplete public pairs")
        selection = Counter(row["name"] for row in series.values())
        averages = {key:average([row[key] for row in series.values()])
                    for key in series[DEV[0]] if key != "name"}
        gains = {seed:r["gain"] for seed,r in series.items()}
        worse = min(gains, key=gains.get)
        output.append(dict(
            scenario=scene, delay=h, fee=fee, policy=rule, n=len(series),
            **averages, **{"pick_"+k:selection[k] for k in ORDER},
            wins=sum(v > 0 for v in gains.values()), losses=sum(v < 0 for v in gains.values()),
            ties=sum(v == 0 for v in gains.values()), worst_seed=worse, low=gains[worse],
            high=max(gains.values()), expected_negative=sum(r["expected_gain"] < 0 for r in series.values()),
            negative_in_some_model=sum(r["expected_worst_gain"] < 0 for r in series.values()),
            money_wins_more_bad=sum(r["score_change"] > 0 and r["bad_change"] > 0 for r in series.values()),
            unit=UNIT, notice=NOTICE))
    require(len(output) == len(SCENES)*len(DELAYS)*len(FEES)*(len(RULES)+len(ORDER)), "summary length")
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, output[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(output)
    return buf.getvalue().encode("utf8")



def build():
    started, cpu = perf_counter(), process_time()
    with inputs() as bundle:
        frozen, choice_seconds = freeze(bundle)
        choices_time = perf_counter() - started
        detail = dict(version="appointment-cost/1", notice=NOTICE, unit=UNIT, manifest_sha256=LOCK,
                      protocol_sha256=PROTOCOL_SHA256, delays=list(DELAYS), fees=list(FEES),
                      methods=list(ORDER), laws=list(LAWS), rules=list(RULES), cases=[])
        results = defaultdict(dict)
        for (seed, scene), choice in frozen.items():
            realized = inspect(bundle, seed, scene, choice)
            detail["cases"].append(export(choice, realized, seed, scene))
            for delay in DELAYS:
                for fee in FEES:
                    for rule, values in metrics(choice, realized, scene, delay, fee):
                        results[scene, delay, fee, rule][seed] = values
    tables = {"cases.json":encode(detail)+b"\n", "summary.csv":summary(results)}
    timing = dict(notice=NOTICE, cases=len(SAMPLE), decisions_s=choice_seconds,
                  input_and_decisions_s=choices_time, all_s=perf_counter()-started,
                  cpu_s=process_time()-cpu, threads=1)
    return tables, timing


def verify(tables):
    for name, computed in tables.items():
        require(read(HERE/name) == computed, "modified review evidence "+name)


def show(seed, scene, h, fee):
    require((seed, scene) in SAMPLE and h in DELAYS and type(fee) is int and fee >= 0, "case")
    with inputs() as bundle:
        visible = select_fields(json.loads(bundle.read(f"small-{seed}-{scene}.json")))
        frozen = prepare(*visible)
        committed = {r:locate(frozen.boundaries[h,r], fee).selected for r in RULES}
        after = inspect(bundle, seed, scene, frozen)
    view = {}
    for rule, row in metrics(frozen, after, scene, h, fee):
        if rule in RULES:
            require(row["name"] == committed[rule], "choice changed after outcome")
        view[rule] = {k:round(float(v), 6) if isinstance(v, Fraction) else v for k,v in row.items()}
    return dict(notice=NOTICE, unit=UNIT, seed=seed, scenario=scene, delay=h, fee=fee,
                cohort=frozen.cohort, visible_hash=frozen.visible_hash, policies=view)

