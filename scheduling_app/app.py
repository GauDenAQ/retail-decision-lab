"""Generate one planning snapshot. No future outcomes or settlement functions."""

from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import os

from dispatch import audit
from research.certificate_engine.api import Limits
from research.certificate_engine.followup import quick

from .check import freeze
from .rules import InvalidReport, Unavailable, config, encode, exchange, fingerprint, need, reconstruct


@contextmanager
def _threads():
    keys = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
    before = {key: os.environ.get(key) for key in keys}
    try:
        os.environ.update({k: "1" for k in keys})
        yield
    finally:
        for key, value in before.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _libraries():
    from dispatch import market, optimizer
    from research.portfolio_components import solver
    return market, optimizer, solver


def _safe_call(p, fn, *args, **kwargs):
    """Keep a solver, even on failure, from editing another planner's inputs."""
    clone = deepcopy(p)
    result = fn(clone, *deepcopy(args), **kwargs)
    need(encode(clone) == encode(p), "Một bộ giải đã sửa đề.")
    return result


def _base(p, optimizer):
    x = _safe_call(p, optimizer.solve)
    audit.audit(p, x)
    return x


def _portfolio(p, solver):
    info = {}
    plan, evidence = _safe_call(p, solver.run, strict=True, stats=info)
    if not evidence:
        raise InvalidReport("Thiếu chứng thư v3.")
    audit.audit(p, plan)
    status = {info.get(k) for k in ("search", "repair", "check")}
    signal = ("timeout" if "clock" in status else
              "degraded" if status & {"error", "disagreed"} else "complete")
    return plan, evidence, signal


def _refinement(p, baseline, seconds):
    from research.certificate_engine import api
    stats = {}
    try:
        outcome = _safe_call(p, quick.prove, baseline, limits=Limits(seconds=seconds), stats=stats)
    except TimeoutError:
        # Redo the validated zero-search bound. Never consume an unfinished proof.
        fallback = api.prove(p, baseline, limits=Limits(seconds=0))
        return fallback, "timeout"
    if not outcome:
        raise InvalidReport("Thiếu chứng thư kiểm giá.")
    if outcome["proof"]["method"] == "screen":
        return outcome, "screened"
    if seconds == 0:
        return outcome, "disabled"
    if "time" in stats.get("engine", {}).get("events", []):
        return outcome, "timeout"
    return outcome, "searched"


def _generate(recipe):
    market, optimizer, solver = _libraries()
    if recipe["scenario"] == "exchange":
        full, private = exchange(recipe), None
    else:
        full, private = market.eligible(recipe["seed"], recipe["profile"])
    audit.validate(full)
    previous = None
    if recipe["scenario"] not in ("initial", "exchange"):
        previous = _base(full, optimizer)
        market.source_check(full, private, previous["rows"])
    p, _ = reconstruct(recipe, full, previous)
    args = (market.change_set(recipe["scenario"], full["n"], recipe["seed"])
            if recipe["scenario"] in market.SCENARIO else {})
    args["pct"] = recipe["budget_pct"]
    expected = market.revise(full, previous["rows"] if previous else [], **args)
    expected["capacity"] = [h * recipe["capacity_pct"] // 100 for h in full["capacity"]]
    need(encode(p) == encode(expected), "Hai đường dựng biến động không khớp.")
    baseline = _base(p, optimizer)
    v3, evidence, signal = _portfolio(p, solver)
    return full, previous, p, baseline, v3, evidence, signal, private


def _crosscheck(p, upstream, baseline, v3, screened):
    from dispatch import market
    for plan in (baseline, v3, screened["proposal"] or baseline):
        if upstream is not None:
            market.source_check(p, upstream, plan["rows"])
        view = market.overview(p, plan["rows"])
        need(view["score"] == plan["score"], "Chênh lệch sổ phí khi đối chiếu nguồn.")


@_threads()
def rebuild_source(payload):
    """Numerical replay is additional support for the labels, not a proof by itself."""
    try:
        full, old, p, base, v3, evidence, _, private = _generate(payload["recipe"])
        for field, got in (("source", full), ("initial", old), ("v0", base),
                           ("v3", v3), ("v3_evidence", evidence)):
            need(encode(got) == encode(payload[field]), "Lần dựng mới khác ở " + field + ".")
        _crosscheck(p, private, base, v3, payload["screen_evidence"])
    except (ImportError, RuntimeError, MemoryError, TimeoutError) as exc:
        raise Unavailable("Không chạy được lần dựng mới.") from exc


@_threads()
def run(seed=13601, profile="smoke", scenario="combined", budget_pct=None,
        capacity_pct=100, seconds=5):
    """Return a checked JSON object. No reports written and no contact actions executed."""
    recipe = config(seed, profile, scenario, budget_pct, capacity_pct, seconds)
    try:
        full, old, p, baseline, v3, evidence, signal, private = _generate(recipe)
        search, stop = _refinement(p, baseline, seconds)
        payload = dict(recipe=recipe, source=full, initial=old, problem_sha256=fingerprint(p),
                       v0=baseline, v3=v3, v3_evidence=evidence, screen_evidence=search,
                       signals=dict(screen=stop, v3=signal))
        record = freeze(payload)
        _crosscheck(p, private, baseline, v3, search)
        return record
    except InvalidReport:
        raise
    except (ImportError, RuntimeError, MemoryError, TimeoutError) as exc:
        raise Unavailable("Không dựng được đề hoặc thiếu kết quả bộ giải bắt buộc.") from exc
    except (ValueError, TypeError, LookupError, AttributeError, ArithmeticError) as exc:
        raise InvalidReport("Từ chối xuất vì kiểm tra lịch hoặc cận không đạt.") from exc
