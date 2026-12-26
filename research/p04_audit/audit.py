"""Replay one P04 run independently. No imports from the solver, grader or data generator."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import floor, fsum, isclose, isfinite
import os
from pathlib import Path
from typing import NamedTuple

if __name__ == "__main__":
    for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[_k] = "1"

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "nghìn đồng / 12 tháng"
METHODS = ("baseline", "density", "solve")
ORIGINAL = 55.0
TOLERANCE = 1e-7
# The audit pins the policy assumptions rather than trusting the current config file.
POLICY = dict(
    max_pd=0.066, min_surplus=2200, review_pct=2, max_ratio=2.6,
    low=0.20, high=0.55, capital_rate=0.12, margin=0.083, cost_equity=0.10,
    processing=9, review_cost=12, lgd=0.46, conversion=0.31, seconds=4,
    exact_limit=350, pd_bias=1, funding_shock=0, capital_each=ORIGINAL,
    loss_each=5, pd_shock=1, util_shock=1, region_share=31,
)


def require(valid, message):
    if not valid:
        raise ValueError(message)


def numeric(x):
    return type(x) in (int, float) and isfinite(x)


def same(got, expected, label):
    if type(expected) is bool:
        ok = got is expected
    else:
        ok = numeric(got) and isclose(got, expected, abs_tol=TOLERANCE, rel_tol=1e-11)
    require(ok, f"{label} mismatch: stored={got!r}, computed={expected!r}")


def _object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def _number(text):
    value = float(text)
    require(isfinite(value), "non-finite JSON value")
    return value


def parse(buf):
    return json.loads(buf, object_pairs_hook=_object, parse_float=_number, parse_constant=_number)


def _revision():
    paths = [ROOT / "lab.py", ROOT / "requirements.lock"]
    for subdir, pattern in (("configs", "*.json"), ("src/retail_lab", "*.py"), ("projects/P04", "*.py")):
        paths.extend(sorted((ROOT / subdir).glob(pattern)))
    h = sha256()
    for path in paths:
        h.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def _load(path):
    raw = (path / "run_manifest.json").read_bytes()
    log = (path / "command.log").read_bytes()
    stamp = (path / "integrity.sha256").read_text("ascii").strip()
    require(sha256(raw + b"\n" + log).hexdigest() == stamp, "manifest/log checksum")
    meta = parse(raw)
    require(meta["project"] == "P04" and meta["state"] == "VERIFIED" and meta["exit_code"] == 0,
            "expected successful P04 run")
    require(meta["code_hash"] == _revision(), "source revision changed")
    require(meta["methods"] == list(METHODS) and set(meta["decisions"]) == set(METHODS),
            "missing or unexpected policy")
    require(meta["disclaimer"] == NOTICE, "incorrect scope")

    def read(name, digest):
        blob = (path / f"{name}.json").read_bytes()
        require(sha256(blob).hexdigest() == digest, f"{name}.json checksum")
        return parse(blob)

    cfg = read("config", meta["config_hash"])
    seed, profile = meta["seed"], meta["profile"]
    sizes = parse((ROOT / "configs/profiles.json").read_bytes())
    require(type(seed) is int and seed >= 0, "invalid seed")
    require(type(cfg["n"]) is int and cfg["n"] == meta["n"] == sizes[profile]
            and cfg["profile"] == profile, "population mismatch")
    cmd = meta["command"]
    require(cmd[:8] == ["python", "lab.py", "run", "P04", "--profile", profile, "--seed", str(seed)]
            and len(cmd) % 2 == 0, "manifest command")
    require(log.decode().splitlines() == [" ".join(cmd), "exit=0"], "command mismatch")
    policy = POLICY.copy()
    for i in range(8, len(cmd), 2):
        key, x = cmd[i + 1].split("=", 1)
        require(cmd[i] == "--set" and key in POLICY, "unexpected parameter")
        policy[key] = _number(x)
    require(set(cfg) == {*policy, "n", "profile"}, "config keys")
    for key, value in policy.items():
        require(numeric(cfg[key]) and cfg[key] == value and value >= 0, f"config {key}")
    require(0 < cfg["low"] < cfg["high"] and cfg["capital_each"] <= 800, "invalid policy")
    check = read("validator", meta["validator_hash"])
    report = read("test_report", meta["test_report_hash"])
    require(check == dict(violations=0, issues={m: [] for m in METHODS})
            and report["passed"] is True, "run rejected by original validator")
    metrics = read("metrics", meta["metrics_hash"])
    require(metrics["project"] == "P04" and metrics["violations"] == 0
            and metrics["unit"] == UNIT and metrics["disclaimer"] == NOTICE
            and set(metrics["methods"]) == set(METHODS), "invalid recorded metrics")
    decisions = {m: read(m, meta["decisions"][m]) for m in METHODS}
    return meta, cfg, read("input", meta["data_hash"]), decisions, metrics


def _profiles(seed, n):
    # Reconstruct the first RNG stream up to the limit draw to check seed/input binding.
    r = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0,)))
    region = r.integers(4, size=n)
    income = np.round(r.lognormal(np.log(16000), .59, n).clip(2500, 220000), 2)
    digital = r.beta(2.1, 1.5, n)
    activity = (.55 * r.beta(2, 2, n) + .45 * digital + r.normal(0, .09, n)).clip(0, 1)
    spend = np.round(income * (.12 + .55 * activity + r.normal(0, .12, n)).clip(.01, .95), 2)
    balance = np.round(income * r.lognormal(-.04 + .4 * activity, .84, n), 2)
    segment = np.searchsorted([25000, 65000], income + balance, side="right")
    risk = (.046 - .026 * activity - .009 * np.log(income / 16000)
            + r.normal(0, .017, n)).clip(.002, .15)
    r.random(n)  # deposit availability
    r.random(n)  # deposit size
    old = np.where(r.random(n) < .32 + .36 * activity,
                   np.round(income * r.uniform(.45, 2.4, n), -2), 0)
    return dict(region=region, income=income, activity=activity, spend=spend,
                segment=segment, risk=risk, old=old)


def _hidden(seed, n):
    # Third independent stream. Each method faces the same vector of shocks.
    h = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(2,)))
    drift = h.normal(0, .095)

    def draw(sd, shift):
        return np.exp(h.normal(shift - sd**2 / 2, sd, n)).clip(.3, 2)

    return draw(.27, drift), draw(.31, -drift), draw(.35, drift / 2)


class Cash(NamedTuple):
    capital: float
    loss: float
    net: float


def _flows(profile, action, limit_increase, shocks, c):
    """Separate forecast from simulation. Only raw profile fields enter the arithmetic."""
    demand, sensitivity, default = shocks
    risk, activity = profile["risk"], profile["activity"]
    if action == "review":
        info = 11 + 270 * risk - 5 * activity
        plan = Cash(0, 0, info - c["review_cost"])
        realized = Cash(0, 0, info * sensitivity - c["review_cost"])
        return plan, realized, dict(info=info)

    fraction = c[action]
    u = min(.96, .17 + .59 * activity + .10 * fraction)
    q = .27 + .37 * profile["spend"] / profile["income"]
    pd0 = risk * (1 + .9 * fraction)
    lgd = min(1., c["lgd"] + .07 * fraction)
    pd = min(1., pd0 * c["pd_bias"])
    actual_pd = min(1., pd0 * default * c["pd_shock"])
    planned_draw = limit_increase * q * u
    actual_draw = limit_increase * q * min(1., u * demand * c["util_shock"])

    def cash(drawn, default_prob, margin):
        ead = c["conversion"] * limit_increase + (1 - c["conversion"]) * drawn
        capital = ead * c["capital_rate"]
        loss = default_prob * lgd * ead
        net = drawn * margin - capital * c["cost_equity"] - c["processing"] - loss
        return Cash(capital, loss, net), ead

    forecast, ead = cash(planned_draw, pd, c["margin"])
    realized, _ = cash(actual_draw, actual_pd, c["margin"] - c["funding_shock"])
    return forecast, realized, dict(pd=pd, lgd=lgd, u=u, q=q, drawn=planned_draw, ead=ead)


def _ledger(seed, data, c):
    n = c["n"]
    require(len(data["profiles"]) == n, "profile count")
    raw = _profiles(seed, n)
    shocks = _hidden(seed, n)
    ledger = []
    for i, profile in enumerate(data["profiles"]):
        for field, vector in raw.items():
            same(profile[field], vector[i], f"profile {i} {field}")
        surplus = profile["income"] - profile["spend"]
        old = profile["old"]
        allowed = old > 0 and surplus >= c["min_surplus"] and profile["risk"] <= c["max_pd"]
        same(profile["eligible"], allowed, f"profile {i} eligibility")
        if not allowed:
            continue
        noise = tuple(float(v[i]) for v in shocks)
        headroom = min(1.5 * surplus, c["max_ratio"] * profile["income"] - old)
        for action in ("low", "high", "review"):
            change = 0 if action == "review" else 100 * floor(old * c[action] / 100)
            if action != "review" and not 0 < change <= headroom:
                continue
            j = len(ledger)
            offer = data["offers"][j]
            require(type(offer["id"]) is int and offer["id"] == i and offer["action"] == action,
                    f"offer {j} identity")
            plan, realized, details = _flows(profile, action, change, noise, c)
            fields = dict(limit=old + change, region=profile["region"], **plan._asdict(), **details)
            for field, amount in fields.items():
                same(offer[field], amount, f"offer {j} {field}")
            ledger.append((i, action, plan, realized))
    require(len(ledger) == len(data["offers"]), "offer count")
    return ledger


def _score(name, decision, recorded, data, ledger, limits, original):
    require(decision["status"] in ("FEASIBLE", "OPTIMAL", "TIME_LIMIT_FEASIBLE")
            and decision["status"] == recorded["status"], f"{name} status")
    seen = set()
    plans, outcomes = [], []
    requests = 0
    regions, by_segment = Counter(), Counter()
    eligible = Counter(p["segment"] for p in data["profiles"] if p["eligible"])
    require(isinstance(decision["rows"], list), f"{name} rows")
    for row in decision["rows"]:
        i, j = row["id"], row["offer"]
        require(type(i) is int and type(j) is int and 0 <= j < len(ledger) and i not in seen,
                f"{name} duplicate or invalid row")
        customer, action, plan, outcome = ledger[j]
        require(i == customer, f"{name} offer/customer mismatch")
        seen.add(i)
        plans.append(plan)
        outcomes.append(outcome)
        if action == "review":
            requests += 1
        else:
            by_segment[str(data["profiles"][i]["segment"])] += 1
            regions[data["profiles"][i]["region"]] += plan.capital

    def total(cash):
        return Cash(*(fsum(x[k] for x in cash) for k in range(3)))

    expected, actual = total(plans), total(outcomes)
    cap = limits["capital_cap"]
    require(expected.capital <= cap + TOLERANCE
            and expected.loss <= limits["loss_cap"] + TOLERANCE
            and max(regions.values(), default=0.) <= limits["region_cap"] + TOLERANCE
            and requests <= limits["reviews"], f"{name} infeasible at planning time")
    same(decision["objective"], expected.net, f"{name} decision objective")
    for key in ("bound", "gap"):
        require(decision.get(key) == recorded.get(key), f"{name} {key}")
    difference = actual.capital - cap
    vs_original = actual.capital - original
    values = dict(
        kpi=actual.net, objective=expected.net, reviews=requests, increases=len(seen) - requests,
        realized_capital=actual.capital, realized_loss=actual.loss,
        excess_loss=max(actual.loss - limits["loss_cap"], 0.),
        excess_capital=max(difference, 0.),
    )
    for field, amount in values.items():
        same(recorded[field], amount, f"{name} {field}")
    shares = {str(k): by_segment[str(k)] / v for k, v in eligible.items()}
    require(recorded["rate_by_segment"] == shares, f"{name} segment rate")
    return dict(
        **values, planned_capital=expected.capital, planned_loss=expected.loss,
        planned_headroom=cap - expected.capital, utilization_impact=actual.capital - expected.capital,
        delta_capital=difference, delta_original=vs_original, excess_original=max(vs_original, 0.),
        over_cap=difference > TOLERANCE, over_original=vs_original > TOLERANCE,
        feasible_at_plan=True,
    )


def audit(folder: str | Path) -> dict:
    """Return an independent P04 ledger or raise ValueError for incomplete/changed evidence."""
    try:
        meta, cfg, data, decisions, metrics = _load(Path(folder))
        n, seed = cfg["n"], meta["seed"]
        cap, original = n * cfg["capital_each"], n * ORIGINAL
        limits = dict(capital_cap=cap, region_cap=cap * cfg["region_share"] / 100,
                      loss_cap=n * cfg["loss_each"], reviews=int(n * cfg["review_pct"] / 100))
        for key, amount in limits.items():
            same(data[key], amount, key)
        ledger = _ledger(seed, data, cfg)
        methods = {m: _score(m, decisions[m], metrics["methods"][m], data, ledger, limits, original)
                   for m in METHODS}
        baseline = methods["baseline"]["kpi"]
        delta = methods["solve"]["kpi"] - baseline
        same(metrics["delta"], delta, "paired delta")
        if baseline > 0:
            same(metrics["delta_pct"], 100 * delta / baseline, "paired percent")
        else:
            require(metrics["delta_pct"] is None, "unexpected percentage")
        return dict(
            disclaimer=NOTICE, project="P04", profile=cfg["profile"], seed=seed, n=n,
            capital_each=cfg["capital_each"], capital_cap=cap, original_cap=original,
            unit=UNIT, methods=methods, delta=delta, code_hash=meta["code_hash"],
            input_hash=meta["data_hash"], decision_hashes=meta["decisions"], verified=True,
        )
    except (OSError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
        raise ValueError(f"Invalid P04 evidence: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="directory containing one P04 run_manifest.json")
    args = parser.parse_args()
    try:
        result = audit(args.folder)
    except ValueError as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, error=str(exc))))
        return 1
    print(json.dumps(result, allow_nan=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
