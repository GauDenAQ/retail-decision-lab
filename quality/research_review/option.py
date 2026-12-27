"""Replay all 42 tables using the P02 review book and a binomial recurrence."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from statistics import fmean

import numpy as np

from pilots.pricing.design import digest as market_id, population
from quality.adaptive.reference import paired
from quality.menu.oracle import Book, CASES, BASE, make_future

from .common import MENU, NOTICE, need, same

SCENES = ("base", "shift", "reversal")
SIZES = (0, 16, 48, 144)
FOLDS = dict(split=range(4619, 4631), oof=range(4601, 4631))
DEFAULT = (250, 150, 5, 1, 0.0, 0.0, False)
SETTINGS = {
    "default": DEFAULT,
    "free": (0, 0, 0, 0, 0.0, 0.0, False),
    "hold0": (0, *DEFAULT[1:]),
    "hold1000": (1000, *DEFAULT[1:]),
    "delay0": (250, 150, 5, 0, 0.0, 0.0, False),
    "delay2": (250, 150, 5, 2, 0.0, 0.0, False),
    "unit15": (250, 150, 15, *DEFAULT[3:]),
    "known15": (250, 150, 5, 1, 0.15, 0.15, False),
    "known50": (250, 150, 5, 1, 0.5, 0.5, False),
    "unknown15": (250, 150, 5, 1, 0.0, 0.15, False),
    "unknown50": (250, 150, 5, 1, 0.0, 0.5, False),
    "swap": (*DEFAULT[:-1], True),
}


def sheet(file, fields):
    data = {}
    with (MENU / file).open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            need(row.pop("notice") == NOTICE, "notice")
            key = tuple(row.pop(s) for s in fields)
            need(key not in data, "duplicate row")
            number = {
                k: None
                if v == ""
                else v == "True"
                if v in ("True", "False")
                else int(v)
                if v.lstrip("-").isdigit()
                else float(v)
                for k, v in row.items()
            }
            data[key] = number
    return data


def universe():
    surfaces, keys = {}, {}
    for seed in FOLDS["oof"]:
        x, _ = population(seed)
        keys[seed] = market_id(x)
        for name in ("nominal", *SCENES):
            book = (
                Book(x, BASE)
                if name == "nominal"
                else Book(x, CASES[name], make_future(seed, 1000))
            )
            b = book.detail(676)
            p = float((b["new_customers"] - b["waived"]) / 1000)
            surfaces[seed, name] = (np.r_[0.0, book.surface()], p)
    need(len(set(keys.values())) == 30, "repeated input")
    return surfaces, keys


def law(p, m):
    p = np.asarray(p, dtype=float)
    need(np.all((p > 0) & (p < 1)), "interior prob")
    values = [(1.0 - p) ** m]
    for k in range(1, m + 1):
        values.append(values[-1] * ((m + 1 - k) / k) * p / (1.0 - p))
    arr = np.array(values)
    need(np.max(abs(arr.sum(axis=0) - 1)) < 1e-11, "probability mass")
    return arr


def training(target, history, markets):
    nominal, q = markets[target, "nominal"]
    observations, rates = [], []
    for old in history:
        need(old != target, "leakage")
        previous, w = markets[old, "nominal"]
        for scene in SCENES:
            values, p = markets[old, scene]
            odds = (p / (1 - p)) * (q / (1 - q)) * ((1 - w) / w)
            observations.append(values + (nominal - previous))
            rates.append(odds / (1 + odds))
    return np.array(observations), np.array(rates)


def choices(values, rates, error):
    tables, gross = {}, {}
    signal = np.where(error == 0, rates, rates * (1 - error) + (1 - rates) * error)
    for m in SIZES:
        masses = law(signal, m)
        totals = masses.sum(axis=1, keepdims=True)
        posterior = (masses / totals) @ values
        winner = np.argmax(posterior >= posterior.max(axis=1, keepdims=True) - 1e-9, axis=1)
        tables[m] = winner
        gross[m] = float(np.sum(totals.ravel() * posterior[np.arange(m + 1), winner]) / len(values))
        if m == 48:
            current = tables[0][0]
            tables["screen48"] = np.where(posterior[:, current] > 1e-9, current, 0)
    need(
        all(a <= b + 1e-7 for a, b in zip(list(gross.values())[:-1], list(gross.values())[1:])),
        "nonmonotone EVSI",
    )
    return tables, gross


def policy(known, alternatives, terms):
    hold, setup, unit, months, *_ = terms
    tables, gross = alternatives
    net = {
        m: (v * (12 - months) / 12 - hold - setup - unit * m if m else v) for m, v in gross.items()
    }
    m = min(n for n in SIZES if net[n] + 1e-9 >= max(net.values()))
    return dict(
        none=np.array([0]),
        nominal=np.array([1 + np.round(known[1:], 6).argmax()]),
        immediate=tables[0],
        option=tables[m],
        trial16=tables[16],
        trial48=tables[48],
        trial144=tables[144],
        screen48=tables["screen48"],
        blind48=np.repeat(tables[0], 49),
    )


def verify_table(table, keys, target, history, rules):
    need(
        table["target_hash"] == keys[target]
        and table["training_hashes"] == [keys[s] for s in history],
        "history",
    )
    same(table["terms"], dict(hold=250.0, setup=150.0, unit=5.0, months=1, error=0.0), "terms")
    raw = {k: v for k, v in table.items() if k != "table_hash"}
    need(
        sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest() == table["table_hash"],
        "policy hash",
    )
    need(set(table["menu_by_k"]) == set(rules), "policies")
    for name, action in rules.items():
        ids = []
        for a, b, code in table["menu_by_k"][name]:
            need(
                all(type(x) is int for x in (a, b, code))
                and a == len(ids)
                and a <= b < len(action)
                and -1 <= code < 1872,
                "count ranges",
            )
            ids.extend([code + 1] * (b + 1 - a))
        need(ids == action.tolist(), "unmatched count action")


def budget(annual, perfect, m, selected):
    v = annual[m]
    fee = (400 + 5 * m) if m else 0
    delay = v / 12 if m else 0.0
    net = v - fee - delay
    uplift = net - annual[0]
    return dict(
        selected=m == selected,
        immediate=annual[0],
        evpi=perfect - annual[0],
        gross=v,
        evsi=v - annual[0],
        delay=delay,
        fee=float(fee),
        net=net,
        gain=uplift,
        hold_break_even=uplift + 250 if m else None,
    )


def settle(action, values, prob, path, terms):
    m = len(action) - 1
    hold, setup, unit, months, *_ = terms
    mass = law(prob, m)
    gross = values[action]
    fee = hold + setup + unit * m if m else 0
    delay = gross * months / 12 if m else np.zeros(1)
    net = gross - delay - fee
    k = int(np.count_nonzero(path[:m] < prob))
    expected = float(mass @ net)
    peak = float(values.max())
    need(max(net) <= peak + 1e-7, "perfect bound")
    return dict(
        m=m,
        observed=k,
        menu=int(action[k] - 1),
        path=float(net[k]),
        gross=float(mass @ gross),
        p=float(prob),
        fee=float(fee),
        delay=float(mass @ delay),
        score=expected,
        open=float(mass @ (action != 0)),
        loss_open=float(mass @ (gross < 0)),
        loss_net=float(mass @ (net < 0)),
        missed=float(mass @ (action == 0)) if peak > 0 else 0.0,
        gap=peak - expected,
    )


def scenarios(target, markets, rules, path, terms):
    *_, actual, swap = terms
    for scene in SCENES:
        trial = {"shift": "reversal", "reversal": "shift"}.get(scene, scene) if swap else scene
        p = markets[target, trial][1]
        q = p * (1 - actual) + (1 - p) * actual
        values = markets[target, scene][0]
        for name, action in {**rules, "perfect": np.array([values.argmax()])}.items():
            yield scene, name, settle(action, values, q, path, terms)


def delta(data, seeds, scene, fst="option", snd="immediate"):
    worlds = SCENES if scene == "equal" else (scene,)
    ds = [fmean(data[i, s, fst]["score"] - data[i, s, snd]["score"] for s in worlds) for i in seeds]
    stat = paired(ds)
    return {k: stat[k] for k in ("mean", "median", "sd", "n", "wins", "ties", "losses", "ci95")} | {
        "worst": min(ds),
        "best": max(ds),
    }


def average(data, scene, name, key="score"):
    return fmean(row[key] for (_, s, n), row in data.items() if n == name and scene in ("equal", s))


def sensitivity(data, setting, source):
    group = FOLDS["split"]
    terms = SETTINGS[setting]
    for scene in (*SCENES, "equal"):
        observed = source[setting, scene]
        diff = delta(data, group, scene)
        spec = ("hold", "setup", "unit", "months", "error", "actual_error", "swap")
        expected = {
            k: (v if k in ("months", "swap") else float(v))
            for k, v in zip(spec, terms, strict=True)
        }
        counts = Counter(data[i, "base", "option"]["m"] for i in group)
        expected.update({f"n_{m}": counts[m] for m in SIZES})
        for name in ("option", "immediate", "trial48", "screen48", "blind48"):
            expected[name] = average(data, scene, name)
        for key in ("m", "fee", "open", "loss_open", "loss_net", "missed", "gap"):
            expected[key] = average(data, scene, "option", key)
        lo, hi = diff["ci95"] or [None, None]
        expected.update(gain=diff["mean"], lo95=lo, hi95=hi)
        for key in ("wins", "losses", "ties", "worst"):
            expected[key] = diff[key]
        need(set(expected) == set(observed), "sensitivity fields")
        same(observed, expected, f"{setting}/{scene}", tol=1e-6)
    return delta(data, group, "equal")["mean"]


def summary(data, fold, source):
    group = FOLDS[fold]
    need(source["seeds"] == list(group), "observed folds")
    need(
        source["choices"] == dict(Counter(str(data[i, "base", "option"]["m"]) for i in group)),
        "sizes",
    )
    stats = {}
    for scene in (*SCENES, "equal"):
        observed = source["scenes"][scene]
        for name, metrics in observed["methods"].items():
            for key, value in metrics.items():
                same(value, average(data, scene, name, key), f"{fold}/{scene}/{key}")
        for name, metrics in observed["paired"].items():
            fst, snd = name.split("_minus_")
            diff = delta(data, group, scene, fst, snd)
            if fold == "oof":
                diff["ci95"] = None
            same(metrics, diff, f"{fold}/{scene}/{name}", tol=1e-6)
        stats[scene] = delta(data, group, scene)["mean"]
    return stats


def check():
    raw_scores = sheet("scores.csv", ("fold", "seed", "scene", "method"))
    plans = sheet("planning.csv", ("fold", "seed", "m"))
    changes = sheet("sensitivity.csv", ("setting", "scene"))
    info = json.loads((MENU / "summary.json").read_bytes())
    tables = json.loads((MENU / "tables.json").read_bytes())
    need(
        info["notice"] == tables["notice"] == NOTICE
        and info["unit"] == "nghìn đồng / 12 tháng / 1.000 hồ sơ",
        "unit",
    )
    policies = {(e["fold"], e["seed"]): e for e in tables["records"]}
    need(
        len(policies) == len(tables["records"]) == 42
        and len(raw_scores) == 1260
        and len(plans) == 168
        and len(changes) == 48,
        "coverage",
    )
    markets, keys = universe()
    num = 0
    results = {}
    err = 0.0
    for fold, group in FOLDS.items():
        series = defaultdict(dict)
        for target in group:
            history = (
                list(range(4601, 4619))
                if fold == "split"
                else [i for i in FOLDS["oof"] if (i - 4601) // 6 != (target - 4601) // 6]
            )
            values, rates = training(target, history, markets)
            perfect = fmean(map(float, values.max(axis=1)))
            nominal = markets[target, "nominal"][0]
            fits = {
                e: choices(values, rates, e)
                for e in ((0.0, 0.15, 0.5) if fold == "split" else (0.0,))
            }
            settings = SETTINGS if fold == "split" else {"default": DEFAULT}
            decisions = {k: policy(nominal, fits[t[4]], t) for k, t in settings.items()}
            selected = len(decisions["default"]["option"]) - 1
            verify_table(policies[fold, target], keys, target, history, decisions["default"])
            for m in SIZES:
                proposal = budget(fits[0.0][1], perfect, m, selected)
                need(proposal["evsi"] <= proposal["evpi"] + 1e-7, "information")
                same(plans[fold, str(target), str(m)], proposal, "planning", 1e-6)
            path = np.random.default_rng(np.random.SeedSequence(target, spawn_key=(4,))).random(144)
            for setting, terms in settings.items():
                for scene, name, row in scenarios(target, markets, decisions[setting], path, terms):
                    series[setting][target, scene, name] = row
                    num += 1
                    if setting == "default":
                        observed = raw_scores[fold, str(target), scene, name]
                        err = max(err, abs(observed["score"] - row["score"]))
                        same(observed, row, f"{fold}/{target}/{name}", 1e-6)
        primary = series["default"]
        results[fold] = summary(primary, fold, info[fold])
        if fold == "split":
            intercept = fmean(results[fold][k] for k in ("base", "reversal"))
            slope = results[fold]["shift"] - intercept
            zero = -intercept / slope
            diag = json.loads((MENU / "diagnostics.json").read_bytes())
            same(
                diag["fixed_policy_weights"],
                dict(shift_break_even=zero, intercept=intercept, slope=slope),
                "scenario weight",
            )
            results["min_shift_weight"] = zero
            results["sensitivity"] = {
                k: sensitivity(rows, k, changes) for k, rows in series.items()
            }
    from .appendix import diagnostics

    return dict(**results, count=num, max_error=err, appendix=diagnostics(markets, policies))
