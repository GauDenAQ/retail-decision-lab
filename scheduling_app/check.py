"""Solver-free schedule replay. Upstream regeneration is available separately."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy

from dispatch import audit
from research.certificate_engine.followup import quick
from research.portfolio_components import review as portfolio_review

from .rules import (DISCLAIMER, METHODS, UNIT, VERSION, InvalidReport, config, encode,
                    exchange_value, fingerprint, need, reconstruct, require_json)


def customers(p, rows):
    return {p["offers"][j]["client"]: (j, a) for j, a in rows}


def account(p, plan, own_bound, baseline):
    """Reprice from raw assigned offers. The old book and v0 have distinct roles."""
    audit.audit(p, plan)
    old = customers(p, p["prior"])
    current = customers(p, plan["rows"])
    blocked = set(p["blocked"])
    counts = Counter({k: 0 for k in ("kept", "dropped", "added", "changed", "moved", "withdrawn")})
    for i in old.keys() | current.keys():
        if i in blocked:
            counts["withdrawn"] += 1
        elif i not in old:
            counts["added"] += 1
        elif i not in current:
            counts["dropped"] += 1
        elif current[i][0] != old[i][0]:
            counts["changed"] += 1
        elif current[i][1] != old[i][1]:
            counts["moved"] += 1
        else:
            counts["kept"] += 1
    penalty = sum(counts[k] * v for k, v in zip(("dropped", "changed", "moved"),
                                               p["penalties"], strict=True))
    gross, reserved = 0, 0
    usage, minutes = [0] * 3, [0] * len(p["staff"])
    for j, a in plan["rows"]:
        o = p["offers"][j]
        gross += o["gain"]
        reserved += o["reserve"]
        usage[o["channel"]] += 1
        if a is not None:
            minutes[a] += o["minutes"]
    score = gross - penalty
    need(score == plan["score"] and type(own_bound) is int and score <= own_bound <= plan["ceiling"],
         "Sổ phí hoặc cận mâu thuẫn với lịch khả thi.")
    need(reserved <= p["budget"] and all(y <= h for y, h in zip(usage, p["capacity"], strict=True))
         and all(t <= w["minutes"] for t, w in zip(minutes, p["staff"], strict=True)))
    ref = customers(p, baseline["rows"])
    different = sum(ref.get(i) != current.get(i) for i in current.keys() | ref.keys())
    return dict(score=score, gross=gross, penalty=penalty, price_upper=plan["ceiling"],
                upper=own_bound, gap=own_bound - score, reserve=reserved, contacts=len(current),
                usage=usage, minutes=sum(minutes), worker_minutes=minutes, changes=dict(counts),
                delta_vs_v0=score - baseline["score"], changed_vs_v0=different)


def changes(p, base, choice):
    """List actions relative to the comparator, not to the historical book."""
    old, new = customers(p, base["rows"]), customers(p, choice["rows"])

    def action(entry):
        if entry is None:
            return None
        j, worker = entry
        offer = p["offers"][j]
        return dict(offer=j, worker=worker, product=("P02", "P03", "P04")[offer["product"]],
                    channel=("call", "sms", "app")[offer["channel"]])

    return [dict(client=i, before=action(old.get(i)), after=action(new.get(i)))
            for i in sorted(old.keys() | new.keys()) if old.get(i) != new.get(i)]


def freeze(payload):
    require_json(payload)
    need(type(payload) is dict and set(payload) == {"recipe", "source", "initial", "problem_sha256",
          "v0", "v3", "v3_evidence", "screen_evidence", "signals"}, "Thiếu lịch hoặc chứng thư.")
    recipe = config(**payload["recipe"])
    need(encode(recipe) == encode(payload["recipe"]))
    p, context = reconstruct(recipe, payload["source"], payload["initial"])
    need(fingerprint(p) == payload["problem_sha256"], "Đề sau biến động không khớp.")
    v0, v3 = payload["v0"], payload["v3"]
    audit.audit(p, v0)
    audit.audit(p, v3)
    v3_checked = portfolio_review.verify(p, v3, payload["v3_evidence"], reference=v0)
    history = payload["v3_evidence"]["portfolio"]
    need(history["mode"] == "guard" and history["summary"]["basis"] in ("compared", "optimal")
         and v3["score"] >= v0["score"], "Hồ sơ v3 trái với chế độ so sánh bắt buộc.")
    record = payload["screen_evidence"]
    signals = payload["signals"]
    need(type(signals) is dict and set(signals) == {"screen", "v3"}
         and signals["screen"] in ("screened", "searched", "disabled", "timeout")
         and signals["v3"] in ("complete", "timeout", "degraded"), "Sai tín hiệu dừng.")
    reason = signals["screen"]
    need((record["proof"]["method"] == "screen") == (reason == "screened"))
    if reason == "disabled":
        need(recipe["seconds"] == 0 and record["proposal"] is None)
    if not recipe["seconds"]:
        # The quick obstruction can succeed without search. Otherwise the engine
        # stops at the original v0 prices, including a timeout before the screen.
        need(reason in ("screened", "disabled", "timeout") and record["proposal"] is None)
        if reason != "screened":
            expected = dict(method="price", floor=v0["score"], prices=v0["proof"])
            need(encode(record["proof"]) == encode(expected),
                 "Mốc 0 giây chỉ cho phép kiểm giá hoặc giữ nguyên chứng thư giá v0.")
    screened = quick.verify(p, v0, record)
    plans = dict(v0=v0, v3=v3, screen=record["proposal"] or v0)
    bounds = dict(v0=v0["ceiling"], v3=v3_checked["upper"], screen=screened["upper"])
    metrics = {k: account(p, plans[k], bounds[k], v0) for k in METHODS}
    lower = max(item["score"] for item in metrics.values())
    upper = min(bounds.values())
    need(lower <= upper, "Một lịch vượt cận của lịch khác trên cùng đề.")
    if recipe["scenario"] == "exchange":
        need(lower <= exchange_value(recipe, p) <= upper, "Sai khoảng trong bài tập có đáp án.")
    ties = [k for k in METHODS if metrics[k]["score"] == lower]
    winner = ties[0]
    for item in metrics.values():
        item["gap_to_shared_upper"] = upper - item["score"]
    interrupted = "timeout" in signals.values()
    degraded = signals["v3"] == "degraded" or bool(payload["v3_evidence"]["portfolio"]["errors"])
    exit_code = 7 if interrupted else 3 if upper > lower or degraded else 0
    decision = dict(method=winner, tied=ties, score=lower, upper=upper, gap=upper - lower,
                    bound_sources=[k for k in METHODS if bounds[k] == upper],
                    improvement=lower - v0["score"], affected=metrics[winner]["changed_vs_v0"])
    decision["edits"] = changes(p, v0, plans[winner])
    need(len(decision["edits"]) == decision["affected"])
    summary = dict(version=VERSION, disclaimer=DISCLAIMER, unit=UNIT, recipe=recipe, context=context,
                   methods=metrics, decision=decision, exit_code=exit_code, signals=signals,
                   degraded=degraded, problem_sha256=payload["problem_sha256"])
    return deepcopy(dict(version=VERSION, disclaimer=DISCLAIMER, payload=payload,
                         payload_sha256=fingerprint(payload), summary=summary))


def verify(record, *, rebuild=False):
    """Return a checked summary. Clock labels are telemetry, not mathematical evidence."""
    try:
        require_json(record)
        need(type(record) is dict and type(rebuild) is bool)
        expected = freeze(record["payload"])
        need(encode(expected) == encode(record), "Hồ sơ, dấu dữ liệu hoặc tóm tắt đã thay đổi.")
        if rebuild:
            from .app import rebuild_source
            rebuild_source(expected["payload"])
        return expected["summary"]
    except InvalidReport:
        raise
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError,
            RecursionError) as exc:
        raise InvalidReport("Không xác minh được tất cả lịch, cận hoặc dữ liệu đầu vào.") from exc
