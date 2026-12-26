"""One synthetic 30-day campaign. Upstream policy eligibility never implies contact permission."""

from __future__ import annotations

import time
from collections import Counter
from math import fsum, isclose, isfinite

from projects.P01 import audit as allocate_audit
from projects.P01 import model as allocator
from projects.P07 import audit as staff_audit
from projects.P07 import model as staffing

from .engine import (
    DISCLAIMER,
    PROFILES,
    ROOT,
    code_hash,
    config,
    digest,
    dump,
    load,
    make_world,
    new_run,
    read,
    write,
)

SOURCES = ("P02", "P03", "P04")
PRICES = (3.0, 0.7, 0.18)
DEFAULTS = dict(
    budget_each=1.65, staff_pct=4.0, call_pct=10.0, sms_pct=15.0, app_pct=17.0, rounds=3
)


def build(profile: str, seed: int, params: dict) -> dict:
    if set(params) - DEFAULTS.keys() or any(v < 0 or not isfinite(v) for v in params.values()):
        raise ValueError("Invalid integrated options")
    c = {**DEFAULTS, **params}
    if c["rounds"] not in range(1, 7) or any(c[k] > 100 for k in DEFAULTS if k.endswith("pct")):
        raise ValueError("rounds must be 1..6 and rates 0..100")
    n = PROFILES[profile]
    if n > 10000:
        raise ValueError("Use individual stress tests before scaling connected portfolios")
    world, truth = make_world(n, seed)
    offers = []
    excluded = []
    upstream = {}
    for product, pid in enumerate(SOURCES):
        m, audit = load(pid)
        cfg = dict(config(m, profile), n=n)
        data = m.generate(world, cfg)
        policy = m.solve(data, cfg)
        issues = audit.check(read_bytes(data), read_bytes(policy), cfg)
        if issues:
            raise ValueError((pid, issues))
        proposed = list(m.candidates(data, policy, cfg))
        upstream[pid] = dict(
            policy=policy, config=cfg, proposed=len(proposed), input_sha256=digest(dump(data))
        )
        for a in proposed:
            i = int(a["id"])
            reason = (
                "no_consent"
                if not world["consent"][i]
                else "frequency"
                if world["recent"][i] >= 2
                else "nonpositive"
                if a["value"] <= 0
                else "expired"
                if a["expires"] < 1
                else None
            )
            if reason:
                excluded.append(dict(id=i, source=pid, reason=reason))
                continue
            # Reviews require live assistance. Others can use messaging with reduced effect.
            channels = [0]
            if pid != "P04":
                channels += [1] + ([2] if world["digital"][i] >= 0.35 else [])
            for ch in channels:
                fee = PRICES[ch]
                factor = (1.0, 0.67, 0.45 + 0.5 * float(world["digital"][i]))[ch]
                benefit = float(a["value"]) * factor
                expected = float(a["cost"]) * factor
                # A bounded, two-point reimbursement proxy. Reviews incur fixed operating cost.
                reserve = expected if pid == "P04" else expected / 0.6
                offers.append(
                    dict(
                        id=i,
                        proposal=f"{pid}-{i}-{ch}",
                        source=pid,
                        product=product,
                        label=a["label"],
                        region=int(world["region"][i]),
                        channel=ch,
                        allowed=channels,
                        day=min(2, int(a["expires"]) - 1),
                        expires=int(a["expires"]),
                        group=f"client-{i}",
                        raw_net=benefit,
                        fee=fee,
                        value=benefit - fee,
                        risk=a["risk"],
                        cost=reserve + fee,
                        expected=expected,
                        minutes=(12 + 4 * product) if ch == 0 else 0,
                        reason=None,
                    )
                )
    staff = [
        dict(region=j % 4, skills=[0, 1, 2] if j % 3 != 1 else [0, 1], minutes=60)
        for j in range(int(n * c["staff_pct"] / 100))
    ]
    capacities = [int(n * c[k] / 100) for k in ("call_pct", "sms_pct", "app_pct")]
    return dict(
        n=n,
        offers=offers,
        excluded=excluded,
        upstream=upstream,
        staff=staff,
        capacities=capacities,
        budget=n * c["budget_each"],
        rounds=int(c["rounds"]),
        consent=world["consent"].tolist(),
        recent=world["recent"].tolist(),
    )


def read_bytes(obj):
    import orjson

    return orjson.loads(dump(obj))


def _allocate(d, indices):
    data = allocator.from_offers([d["offers"][j] for j in indices], d["capacities"], d["budget"])
    plan = allocator.solve(data, dict(seconds=1.0, milp_edges=1000, dual_steps=40))
    errors = allocate_audit.check(data, plan, {})
    if errors:
        raise ValueError(errors)
    return [indices[row["offer"]] for row in plan["rows"]], plan["status"]


def _schedule(d, indices):
    jobs = [
        dict(
            id=o["id"],
            region=o["region"],
            skill=o["product"],
            minutes=o["minutes"],
            value=o["value"],
        )
        for j in indices
        if (o := d["offers"][j])["minutes"]
    ]
    sd = staffing.from_jobs(jobs, d["staff"])
    plan = staffing.solve(sd, dict(seconds=1.0, integer_edges=150))
    errors = staff_audit.check(sd, plan, {})
    if errors:
        raise ValueError(errors)
    assigned = {r["id"]: r["staff"] for r in plan["rows"]}
    pending = set(plan["queue"])
    rows = []
    blocked = []
    for j in indices:
        o = d["offers"][j]
        if o["id"] in pending:
            blocked.append(j)
        else:
            rows.append(
                dict(
                    id=o["id"],
                    offer=int(j),
                    staff=assigned.get(o["id"]),
                    value=o["value"],
                    fee=o["fee"],
                )
            )
    return rows, blocked


def _summary(d, rows):
    selected = [d["offers"][r["offer"]] for r in rows]
    minutes = [0] * len(d["staff"])
    for r, o in zip(rows, selected):
        if r["staff"] is not None:
            minutes[r["staff"]] += o["minutes"]
    return dict(
        rows=rows,
        contacts=len(rows),
        net=fsum(o["value"] for o in selected),
        reserve=fsum(o["cost"] for o in selected),
        expected_cost=fsum(o["expected"] + o["fee"] for o in selected),
        channel_load=[sum(o["channel"] == j for o in selected) for j in range(3)],
        minutes=minutes,
        peak_load=max(minutes, default=0) / 60,
        remaining_conflicts=0,
    )


def check(data, plan):
    """Reconstruct the ledger, capacity and staff feasibility independently."""
    errors = []
    ids = set()
    spend = []
    net = []
    expected = []
    channels = [0, 0, 0]
    minutes = [0] * len(data["staff"])
    try:
        for r in plan["rows"]:
            i, j, staff = r["id"], r["offer"], r["staff"]
            if type(i) != int or type(j) != int or min(i, j) < 0:
                return ["id"]
            o = data["offers"][j]
            ch = o["channel"]
            if i in ids:
                errors.append("duplicate client")
            ids.add(i)
            if (
                i != o["id"]
                or not data["consent"][i]
                or data["recent"][i] >= 2
                or o["reason"]
                or ch not in o["allowed"]
                or not 0 <= o["day"] < o["expires"] <= 30
            ):
                errors.append("policy")
            if o["source"] == "P04" and (ch != 0 or "rà soát" not in o["label"]):
                errors.append("unauthorized credit contact")
            fee = PRICES[ch]
            if (
                r["fee"] != fee
                or o["fee"] != fee
                or not isclose(r["value"], o["raw_net"] - fee, abs_tol=1e-10)
                or not isclose(r["value"], o["value"], abs_tol=1e-10)
            ):
                errors.append("contact fee")
            if not isclose(
                o["cost"],
                fee + o["expected"] / (1.0 if o["source"] == "P04" else 0.6),
                abs_tol=1e-10,
            ):
                errors.append("commitment")
            net.append(o["raw_net"] - fee)
            spend.append(o["cost"])
            expected.append(o["expected"] + fee)
            channels[ch] += 1
            if ch == 0:
                if type(staff) != int or staff < 0:
                    return ["missing staff"]
                s = data["staff"][staff]
                if (
                    o["region"] != s["region"]
                    or o["product"] not in s["skills"]
                    or o["minutes"] != 12 + 4 * o["product"]
                ):
                    errors.append("staff skill or region")
                minutes[staff] += o["minutes"]
            elif staff is not None or o["minutes"]:
                errors.append("unneeded staff")
        if any(a > b for a, b in zip(channels, data["capacities"])):
            errors.append("channel")
        if any(v > s["minutes"] for v, s in zip(minutes, data["staff"])):
            errors.append("staff overload")
        if fsum(spend) > data["budget"] + 1e-8:
            errors.append("budget")
        if any(
            not isclose(plan[k], fsum(items), abs_tol=1e-8, rel_tol=1e-10)
            for k, items in (("reserve", spend), ("net", net), ("expected_cost", expected))
        ):
            errors.append("ledger")
        if (
            plan["channel_load"] != channels
            or plan["contacts"] != len(ids)
            or plan["minutes"] != minutes
        ):
            errors.append("load")
    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError):
        errors.append("invalid evidence")
    return errors


def coordinate(data: dict) -> dict:
    offers = data["offers"]
    start = time.perf_counter()
    alone = []
    statuses = {}
    for pid in SOURCES:
        selection, status = _allocate(data, [j for j, o in enumerate(offers) if o["source"] == pid])
        alone.extend(selection)
        statuses[pid] = status
    counts = Counter(offers[j]["id"] for j in alone)
    conflicts = sum(v > 1 for v in counts.values())
    raw = dict(
        proposals=len(alone),
        distinct=len(counts),
        duplicates=conflicts,
        conflict_rate=conflicts / max(1, len(counts)),
        indices=alone,
        status=statuses,
        wall_s=time.perf_counter() - start,
        feasible_comparator=False,
    )
    unique = []
    used = set()
    slots = list(data["capacities"])
    cash = data["budget"]
    for j in sorted(alone, key=lambda j: (-offers[j]["value"], j)):
        o = offers[j]
        ch = o["channel"]
        if o["id"] in used or slots[ch] <= 0 or o["cost"] > cash:
            continue
        used.add(o["id"])
        unique.append(j)
        slots[ch] -= 1
        cash -= o["cost"]
    rows, blocked = _schedule(data, unique)
    repaired = dict(_summary(data, rows), unscheduled=blocked, wall_s=time.perf_counter() - start)
    start = time.perf_counter()
    blocked = set()
    attempts = []
    best = None
    for turn in range(data["rounds"]):
        current = [j for j in range(len(offers)) if j not in blocked]
        selection, status = _allocate(data, current)
        rows, pending = _schedule(data, selection)
        trial = _summary(data, rows)
        attempts.append(
            dict(
                iteration=turn + 1,
                status=status,
                selected=len(selection),
                unassigned=pending,
                net=trial["net"],
                reason="staff capacity or skill" if pending else "scheduled",
            )
        )
        if best is None or trial["net"] > best["net"]:
            best = dict(trial, iteration=turn + 1, unscheduled=pending)
        if not pending:
            break
        blocked.update(pending)
    best.update(attempts=attempts, wall_s=time.perf_counter() - start)
    for plan in (best, repaired):
        issues = check(data, plan)
        if issues:
            raise ValueError(issues)
        plan["violations"] = 0
    # Deploy only the feasible plan with the higher ex ante value. The raw gap stays visible.
    chosen = "joint" if best["net"] >= repaired["net"] else "repaired"
    return dict(independent=raw, repaired=repaired, joint=best, preferred=chosen)


def settle(data, plan, truth):
    """Apply the same random reimbursement draw to a client under either policy."""
    actual = []
    gross = []
    for row in plan["rows"]:
        o = data["offers"][row["offer"]]
        i = row["id"]
        actual.append(o["cost"] if o["source"] == "P04" or truth["u"][i] < 0.6 else o["fee"])
        gross.append((o["raw_net"] + o["expected"]) * truth["demand"][i])
    return dict(simulated_spend=fsum(actual), simulated_net=fsum(gross) - fsum(actual))


def run(profile, seed, params):
    folder = new_run("integrated") / "integrated"
    folder.mkdir()
    t = time.perf_counter()
    meta = dict(
        seed=seed,
        profile=profile,
        params=params,
        run_id=folder.parent.name,
        disclaimer=DISCLAIMER,
        code_hash={pid: code_hash(pid) for pid in ["P01", *SOURCES, "P07"]},
        state="RUNNING",
    )
    write(folder / "run_manifest.json", meta)
    data = build(profile, seed, params)
    write(folder / "input.json", data)
    out = coordinate(data)
    _, truth = make_world(data["n"], seed)
    results = {}
    for k in ("repaired", "joint"):
        plan = out[k]
        plan.update(settle(data, plan, truth))
        results[k] = {
            key: v
            for key, v in plan.items()
            if key not in ("rows", "minutes", "unscheduled", "attempts")
        }
    write(folder / "decisions.json", out)
    checks = {
        k: check(read(folder / "input.json"), read(folder / "decisions.json")[k]) for k in results
    }
    write(folder / "validator.json", checks)
    if any(checks.values()):
        raise ValueError(checks)
    results["independent"] = {k: v for k, v in out["independent"].items() if k != "indices"}
    results.update(
        delta=results["joint"]["net"] - results["repaired"]["net"],
        disclaimer=DISCLAIMER,
        preferred=out["preferred"],
        preferred_net=results[out["preferred"]]["net"],
    )
    write(folder / "metrics.json", results)
    meta.update(
        state="VERIFIED", exit_code=0, wall_s=time.perf_counter() - t, data_hash=digest(dump(data))
    )
    write(folder / "run_manifest.json", meta)
    print(folder.relative_to(ROOT), results)
    return 0
