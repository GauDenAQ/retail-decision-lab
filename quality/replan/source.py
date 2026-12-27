"""Reconstruct the planning book without the integrated campaign or its adapters."""

from __future__ import annotations

from decimal import Decimal
from hashlib import sha256
from math import isclose, isfinite

import orjson

import lab  # noqa: F401 - register the source tree
from projects.P02 import audit as packages_check, model as packages
from projects.P03 import audit as renewals_check, model as renewals
from projects.P03.funding import quote
from projects.P04 import audit as reviews_check, model as reviews
from retail_lab.world import make_world

SIZES = {"smoke": (80, 4), "small": (1_000, 8), "standard": (10_000, 80)}
UPSTREAM = ("P02", "P03", "P04")


def same(actual, expected, label):
    """Reject bool/int substitutions, wrong containers and extra or missing keys."""
    if type(actual) is not type(expected):
        raise ValueError(f"{label}: type")
    if isinstance(expected, dict):
        fields(actual, expected, label)
        for key in expected:
            same(actual[key], expected[key], f"{label}.{key}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"{label}: length")
        for i, ref in enumerate(expected):
            same(actual[i], ref, f"{label}[{i}]")
    elif actual != expected:
        raise ValueError(label)


def fields(actual, keys, label):
    if type(actual) is not dict or actual.keys() != set(keys):
        raise ValueError(f"{label}: keys")


def dong(k, *, reserve=False):
    """Convert the decimal rendering of thousands via an exact ratio, one line at a time."""
    numerator, divisor = Decimal(str(k)).as_integer_ratio()
    lower, remainder = divmod(1000 * numerator, divisor)
    if reserve:
        return lower + int(remainder > 0)
    twice = 2 * remainder
    return lower + int(twice > divisor or (twice == divisor and lower % 2 == 1))


def _packages(data, policy, cfg):
    # Use the market primitives, compare single-tier offers to the outside option.
    market = packages.Market(data, cfg)
    tiers = [market.offer(row) for row in policy["rows"]]
    for i in range(market.n):
        best = 0
        for j, tier in enumerate(tiers):
            p = tier.weight[i] / (tier.weight[i] + market.z0[i])
            v = p * (tier.profit[i] - market.old[i]) / 12
            if v > best:
                best = v
                expected = p * tier.reward[i] / 12
                label = f"{packages.NAMES[j]} · phí dự kiến {tier.fee[i] / 12:g} nghìn/tháng"
        if best > 0:
            yield int(market.id[i]), float(best), float(expected), 30, label


def _renewals(data, policy, cfg):
    terms = {x["months"]: x for x in data["terms"]}
    elected = {x["group"]: x for x in policy["rows"]}
    for client in data["clients"]:
        choice = elected.get(client["group"])
        if not choice or not client["consent"] or client["recent"] >= 2:
            continue
        months, bp = choice["months"], choice["bp"]
        q = quote(client, terms[months], bp, data["basis"])
        share = min(1, 30 / q["days"])
        label = f"Tái tục {months} tháng, cộng {bp} điểm cơ bản"
        yield client["id"], q["value"] * share, q["cost"] * share, client["day"], label


def _reviews(data, policy, cfg):
    for selected in policy["rows"]:
        choice = data["offers"][selected["offer"]]
        if choice["action"] == "review":
            label = "Mời rà soát hồ sơ, không tự cấp tín dụng"
            yield choice["id"], choice["net"], cfg["review_cost"], 30, label


def _policy_numbers(policy, pid):
    score, upper, gap = (policy[k] for k in ("objective", "bound", "gap"))
    for x in (score, upper, gap):
        if x is not None and (type(x) not in (int, float) or not isfinite(x)):
            raise ValueError(f"{pid}: invalid policy number")
    if upper is None:
        if gap is not None or policy["status"] == "OPTIMAL":
            raise ValueError(f"{pid}: missing bound")
        return
    equal = isclose(score, upper, abs_tol=1e-7, rel_tol=1e-11)
    if not equal and (upper < score or policy["status"] == "OPTIMAL"):
        raise ValueError(f"{pid}: bound")
    if gap is None or gap != max(0.0, upper - score) / max(abs(score), 1e-9):
        raise ValueError(f"{pid}: gap")


def _policy_shape(policy, pid, data, cfg):
    keys = {"rows", "objective", "status", "bound", "gap"}
    if type(policy["rows"]) is not list:
        raise ValueError(f"{pid}: rows")
    row_fields = {
        "P02": ("tier", "fee", "waiver", "benefit"),
        "P03": ("group", "months", "bp"),
        "P04": ("id", "offer"),
    }
    for row in policy["rows"]:
        fields(row, row_fields[pid], pid + ".row")
        if pid != "P02" and any(type(v) is not int for v in row.values()):
            raise ValueError(f"{pid}: row identifiers")
    if pid == "P02":
        fields(policy, keys | {"examined"}, pid + ".policy")
        same(policy["status"], "OPTIMAL", pid + ".status")
        same(policy["examined"], 1872, pid + ".examined")
        return
    keys.add("method")
    mode = policy["method"]
    if mode == "empty":
        same(policy["rows"], [], pid + ".empty")
        same(policy["status"], "OPTIMAL", pid + ".status")
    elif pid == "P03":
        if mode == "highs":
            keys.update(("variables", "highs_status"))
            limits = {v["months"]: v["cap"] for v in data["terms"]}
            count = sum(
                1
                for v in data["choices"]
                if v["value"] > 0
                and v["reserve"] <= data["budget"]
                and v["principal"] <= limits[v["months"]]
            )
            same(policy["variables"], count, pid + ".variables")
            same(
                policy["highs_status"],
                {"OPTIMAL": 0, "TIME_LIMIT_FEASIBLE": 1}[policy["status"]],
                pid + ".highs_status",
            )
        else:
            same(
                policy["status"],
                {"precision_repair": "FEASIBLE", "marginal_timeout": "TIME_LIMIT_FEASIBLE"}[mode],
                pid + ".status",
            )
    elif mode == "fallback":
        keys.add("highs_status")
        same(policy["highs_status"], 1, pid + ".highs_status")
        same(policy["status"], "TIME_LIMIT_FEASIBLE", pid + ".status")
    else:
        keys.update(("limit_s", "relaxation", "highs_status"))
        relaxed = len({o["id"] for o in data["offers"]}) > cfg["exact_limit"]
        if mode not in ("tier", "density", "lp_repair" if relaxed else "integer"):
            raise ValueError("P04: method")
        if relaxed and policy["status"] == "OPTIMAL":
            raise ValueError("P04: relaxation")
        same(policy["limit_s"], cfg["seconds"], pid + ".limit_s")
        same(policy["relaxation"], relaxed, pid + ".relaxation")
        same(
            policy["highs_status"],
            int(policy["status"] == "TIME_LIMIT_FEASIBLE"),
            pid + ".highs_status",
        )
    fields(policy, keys, pid + ".policy")


def _proposals(world, entries, profile, n):
    fields(entries, UPSTREAM, "upstream")
    for product, (model, checker, adapter) in enumerate(
        (
            (packages, packages_check, _packages),
            (renewals, renewals_check, _renewals),
            (reviews, reviews_check, _reviews),
        )
    ):
        pid = UPSTREAM[product]
        log = entries[pid]
        fields(log, ("config", "policy", "proposed", "input_sha256"), pid)
        cfg = dict(getattr(model, "DEFAULTS", {}))
        cfg.update({k: spec[1] for k, spec in model.CONTROLS.items()}, n=n, profile=profile)
        same(log["config"], cfg, pid + ".config")
        data = model.generate(world, cfg)
        encoded = orjson.dumps(
            data,
            option=orjson.OPT_SERIALIZE_NUMPY | orjson.OPT_NON_STR_KEYS,
            default=lambda x: x.tolist(),
        )
        same(log["input_sha256"], sha256(encoded).hexdigest(), pid + ".input_sha256")
        policy = log["policy"]
        _policy_shape(policy, pid, data, cfg)
        _policy_numbers(policy, pid)
        problems = checker.check(orjson.loads(encoded), policy, cfg)
        if problems:
            raise ValueError(f"{pid}: rejected policy {problems[:2]}")
        count = 0
        for proposal in adapter(data, policy, cfg):
            yield pid, product, proposal
            count += 1
        same(log["proposed"], count, pid + ".proposed")


def _eligibility(i, net, expires, world):
    if not world["consent"][i]:
        return "no_consent"
    if world["recent"][i] >= 2:
        return "frequency"
    if net <= 0:
        return "nonpositive"
    if expires < 1:
        return "expired"
    return None


def _lines(world, src, p, profile, n):
    admitted = excluded = 0
    for pid, k, (i, net, cost, expiry, label) in _proposals(world, src["upstream"], profile, n):
        i, expiry = int(i), int(expiry)
        reason = _eligibility(i, net, expiry, world)
        if reason:
            same(src["excluded"][excluded], dict(id=i, source=pid, reason=reason), "excluded")
            excluded += 1
            continue
        digital = float(world["digital"][i])
        region = int(world["region"][i])
        allowed = [0] if k == 2 else list(range(2 + int(digital >= 0.35)))
        for channel in allowed:
            fee = (3.0, 0.7, 0.18)[channel]
            factor = (1.0, 0.67, 0.45 + digital / 2)[channel]
            benefit = float(net) * factor
            expected = float(cost) * factor
            maximum = fee + expected / (1 if k == 2 else 0.6)
            minutes = (12, 16, 20)[k] if channel == 0 else 0
            origin = dict(
                id=i,
                source=pid,
                product=k,
                label=label,
                group=f"client-{i}",
                proposal=f"{pid}-{i}-{channel}",
                allowed=allowed,
                channel=channel,
                day=min(expiry - 1, 2),
                expires=expiry,
                reason=None,
                raw_net=benefit,
                fee=fee,
                value=benefit - fee,
                cost=maximum,
                expected=expected,
                region=region,
                minutes=minutes,
                risk=0.0,
            )
            unit = dict(
                client=i,
                product=k,
                region=region,
                channel=channel,
                minutes=minutes,
                gain=dong(benefit - fee),
                reserve=dong(maximum, reserve=True),
            )
            same(src["offers"][admitted], origin, f"source.offers[{admitted}]")
            same(p["offers"][admitted], unit, f"original.offers[{admitted}]")
            admitted += 1
    for rows, total in (
        (src["offers"], admitted),
        (p["offers"], admitted),
        (src["excluded"], excluded),
    ):
        if type(rows) is not list or len(rows) != total:
            raise ValueError("Source or exclusion ledger length")


def check_source(book):
    """Check every offer, including those outside all six plans. Ignore outcome labels."""
    fields(book, ("profile", "seed", "source", "original", "proposed"), "book")
    profile, seed = book["profile"], book["seed"]
    if type(seed) is not int or not 0 <= seed < 2**31 or profile not in SIZES:
        raise ValueError("Campaign identifiers")
    n, workers = SIZES[profile]
    world = make_world(n, seed)[0]
    src, p = book["source"], book["original"]
    cap = [n * ratio // 100 for ratio in (10, 15, 17)]
    staff = [
        dict(region=k % 4, minutes=60, skills=list(range(3 - int(k % 3 == 1))))
        for k in range(workers)
    ]
    same(
        {k: v for k, v in src.items() if k not in {"upstream", "offers", "excluded"}},
        dict(
            n=n,
            staff=staff,
            capacities=cap,
            budget=1.65 * n,
            rounds=3,
            consent=world["consent"].tolist(),
            recent=world["recent"].tolist(),
        ),
        "source",
    )
    same(
        {k: v for k, v in p.items() if k != "offers"},
        dict(
            n=n,
            staff=staff,
            capacity=cap,
            budget=1650 * n,
            penalties=[600, 200, 50],
            prior=[],
            blocked=[],
        ),
        "original",
    )
    _lines(world, src, p, profile, n)
