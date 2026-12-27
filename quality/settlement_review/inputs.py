"""Validate the fixed evidence format, then rebuild all candidate channels."""
from __future__ import annotations

import json
import math
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from retail_lab import DISCLAIMER
from retail_lab.engine import PROFILES, code_hash, config, dump, load
from retail_lab.world import make_world

SOURCES = ("P02", "P03", "P04")
CORE = {
    "P01": "ef93174f8c6c83ea9eae6f085f9c38e95a1db49d2331178f1d4445183ccb5957",
    "P02": "8fc43eed4f27f21e12ce675d04510bd162df78fe91773487cbf736c64efdcd22",
    "P03": "3e8419e1a9944036fd48afed0f721b1b553cbae47229ec15b7db67e6a76ebb44",
    "P04": "ce76bd26bae93980c3859445ae9c13070e321bb407f29f71a51020114c8ab9cd",
    "P07": "d4f0c7ce16ee4cb1062967aa01dc8e4edd303cc2b21a50b98df8a99f7a75a271",
}
DEFAULTS = dict(budget_each=1.65, staff_pct=4.0, call_pct=10.0, sms_pct=15.0,
                app_pct=17.0, rounds=3)


class Invalid(ValueError):
    """A static field path, never a user-provided value or absolute path."""


def need(condition, path):
    if not condition:
        raise Invalid(path)


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def keys(obj, fields, path):
    need(type(obj) is dict, path)
    for key in fields:
        need(key in obj, f"{path}.{key}: missing")
    need(len(obj) == len(fields), path + ": extra fields")


def same(saved, expected, path):
    """Compare native JSON recursively. Integers, booleans and reals are distinct."""
    need(type(saved) is type(expected), path + ": type")
    if isinstance(expected, dict):
        keys(saved, expected, path)
        for key, value in expected.items():
            same(saved[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        need(len(saved) == len(expected), path + ": length")
        for idx, value in enumerate(expected):
            same(saved[idx], value, f"{path}[{idx}]")
    else:
        need(saved == expected, path)


def raw(path):
    need(path.is_file() and not path.is_symlink(), path.name + ": missing/unsafe")
    need(path.stat().st_size <= 64 * 1024**2, path.name + ": size")
    return path.read_bytes()


def decode(blob, name):
    def unique(pairs):
        out = dict(pairs)
        need(len(out) == len(pairs), name + ": duplicate key")
        return out

    def finite(text):
        value = float(text)
        need(math.isfinite(value), name + ": nonfinite")
        return value

    try:
        return json.loads(blob.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=finite, parse_float=finite)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise Invalid(name + ": JSON") from exc


def verify_core():
    same({p: code_hash(p) for p in CORE}, CORE, "local.code_hash")


def settings(profile, seed, params):
    need(type(seed) is int and 0 <= seed < 2**64, "manifest.seed")
    need(type(profile) is str and profile in PROFILES
         and 0 < PROFILES[profile] <= 10000, "manifest.profile")
    need(type(params) is dict and params.keys() <= DEFAULTS.keys(), "manifest.params")
    cfg = {**DEFAULTS, **params}
    for key, value in cfg.items():
        need(number(value) and value >= 0, "manifest.params." + key)
        if key.endswith("_pct"):
            need(value <= 100, "manifest.params." + key)
    need(cfg["rounds"] in range(1, 7), "manifest.params.rounds")
    need(number(cfg["budget_each"] * PROFILES[profile]), "manifest.params.budget_each")
    return cfg


def proposals(pid, model, data, rows, cfg):
    """Shared pricing primitives, separate adapters. No optimization or hidden data."""
    if pid == "P02":
        market = model.Market(data, cfg)
        menu = [market.offer(row) for row in rows]
        for i, client in enumerate(market.id):
            best = 0.0
            for k, option in enumerate(menu):
                rate = option.weight[i] / (market.z0[i] + option.weight[i])
                gain = rate * (option.profit[i] - market.old[i]) / 12
                if gain > best:
                    best = gain
                    cost = rate * option.reward[i] / 12
                    label = f"{model.NAMES[k]} · phí dự kiến {option.fee[i] / 12:g} nghìn/tháng"
            if best > 0:
                yield int(client), float(best), float(cost), label, 30
    elif pid == "P03":
        from projects.P03.funding import quote

        terms = {term["months"]: term for term in data["terms"]}
        chosen = {row["group"]: row for row in rows}
        for q in data["clients"]:
            row = chosen.get(q["group"])
            if row is None or not q["consent"] or q["recent"] >= 2:
                continue
            months, bp = row["months"], row["bp"]
            amounts = quote(q, terms[months], bp, data["basis"])
            factor = min(30, amounts["days"]) / amounts["days"]
            yield (int(q["id"]), float(amounts["value"] * factor),
                   float(amounts["cost"] * factor),
                   f"Tái tục {months} tháng, cộng {bp} điểm cơ bản", int(q["day"]))
    else:
        for row in rows:
            action = data["offers"][row["offer"]]
            if action["action"] == "review":
                yield (int(action["id"]), float(action["net"]), cfg["review_cost"],
                       "Mời rà soát hồ sơ, không tự cấp tín dụng", 30)


def rebuild(saved, profile, seed, params):
    cfg = settings(profile, seed, params)
    n = PROFILES[profile]
    world, truth = make_world(n, seed)
    keys(saved, ("n", "offers", "excluded", "upstream", "staff", "capacities", "budget",
                 "rounds", "consent", "recent"), "input")
    keys(saved["upstream"], SOURCES, "upstream")
    staff = [dict(region=j % 4, skills=[0, 1] if j % 3 == 1 else [0, 1, 2], minutes=60)
             for j in range(int(n * cfg["staff_pct"] / 100))]
    limits = [int(n * cfg[key] / 100) for key in ("call_pct", "sms_pct", "app_pct")]
    fresh = dict(n=n, consent=world["consent"].tolist(), recent=world["recent"].tolist(),
                 capacities=limits, budget=n * cfg["budget_each"], staff=staff,
                 rounds=int(cfg["rounds"]), offers=[], excluded=[])
    for product, pid in enumerate(SOURCES):
        src = saved["upstream"][pid]
        keys(src, ("policy", "config", "proposed", "input_sha256"), pid)
        model, auditor = load(pid)
        spec = dict(config(model, profile), n=n)
        same(src["config"], json.loads(dump(spec)), pid + ".config")
        data = model.generate(world, spec)
        encoded = dump(data)
        same(src["input_sha256"], sha256(encoded).hexdigest(), pid + ".input_sha256")
        policy = src["policy"]
        need(type(policy) is dict and type(policy.get("rows")) is list
             and len(policy["rows"]) <= n and number(policy.get("objective")), pid + ".policy")
        need(not auditor.check(json.loads(encoded), policy, spec), pid + ".policy.audit")
        count = 0
        for i, value, cost, label, expiry in proposals(pid, model, data, policy["rows"], spec):
            count += 1
            reason = ("no_consent" if not fresh["consent"][i] else
                      "frequency" if fresh["recent"][i] >= 2 else
                      "nonpositive" if value <= 0 else "expired" if expiry < 1 else None)
            if reason:
                fresh["excluded"].append(dict(id=i, source=pid, reason=reason))
                continue
            digital = float(world["digital"][i])
            channels = [0] if pid == "P04" else ([0, 1, 2] if digital >= .35 else [0, 1])
            for ch in channels:
                weight = (1., .67, .45 + digital / 2)[ch]
                fee = (3., .7, .18)[ch]
                expected = cost * weight
                gross_net = value * weight
                maximum = expected if pid == "P04" else expected / .6
                fresh["offers"].append(dict(
                    id=i, source=pid, product=product, proposal=f"{pid}-{i}-{ch}",
                    label=label, group=f"client-{i}", region=int(world["region"][i]),
                    channel=ch, allowed=channels, day=min(2, expiry - 1), expires=expiry,
                    raw_net=gross_net, value=gross_net - fee, expected=expected,
                    cost=fee + maximum, fee=fee, minutes=(12, 16, 20)[product] if ch == 0 else 0,
                    risk=0.0, reason=None))
        same(src["proposed"], count, pid + ".proposed")
    for key, value in fresh.items():
        same(saved[key], value, "input." + key)
    return fresh, truth
