"""Commit all route selections before running any settlement. No solver in replay."""

from fractions import Fraction
from time import perf_counter_ns, process_time_ns

from research.shift_assignment import api, market
from quality.appointment_cost import choice

from . import NOTICE, METHODS, POLICIES, solver
from .registry import digest, need, peak_bytes, same


PLAN_TIMES = ("prepare_ns", "solve_ns", "choose_ns", "plan_cpu_ns", "plan_peak_bytes")
GRADE_TIMES = ("rebuild_ns", "score_ns", "audit_ns", "grade_cpu_ns", "grade_peak_bytes")


def _index(i, seed):
    return dict(index=i, seed=seed)


def _routes(decisions):
    need(set(decisions) == set(METHODS), "Thiếu phương án")
    return {k: decisions[k]["routes"] for k in METHODS}


def _settings(info):
    same([info["seconds"], info["passes"]], [2.0, 4], "Khác giới hạn xếp lịch")
    need("error" not in (info["p07"], info["nominal"]["lp"], info["nominal"]["mip"]),
         "Lỗi bộ giải, dừng lô")


def visible(problem, routes):
    return digest(dict(problem=problem, routes=routes))


def select(problem, routes):
    """Only this function selects a policy. No hidden draws or evidence enter."""
    options = {}
    for key, (delay, fee) in POLICIES.items():
        if key == "candidate":
            continue
        pick = choice.decide(problem, routes, delay=delay, fee=fee, rule="R")
        gain = pick.line.at(fee)
        need(gain >= 0, "Thấp hơn đối chứng dưới luật dự báo")
        options[key] = dict(selected=pick.selected, tied=list(pick.tied), law=pick.law, gain=str(gain))
    return options


def decision(i, seed):
    now, cpu = perf_counter_ns(), process_time_ns()
    # Never retain the hidden vector in this phase.
    problem = market.prepare(seed, "absence", "small")[0]
    input_hash = digest(problem)
    start = perf_counter_ns()
    decisions, proof, diagnostics, receipt = solver.decide(problem)
    solved = perf_counter_ns()
    _settings(diagnostics)
    routes = _routes(decisions)
    exposed = visible(problem, routes)
    choices = select(problem, routes)
    need(digest(problem) == input_hash and visible(problem, routes) == exposed, "Thay đổi đầu vào")
    frozen = dict(**_index(i, seed), input_hash=input_hash, decisions=decisions, proof=proof,
                  diagnostics=diagnostics, choices=choices, visible_sha256=exposed, solver=receipt)
    end = perf_counter_ns()
    times = dict(prepare_ns=start - now, solve_ns=solved - start, choose_ns=end - solved,
                 plan_cpu_ns=process_time_ns() - cpu, plan_peak_bytes=peak_bytes())
    return dict(frozen=frozen, commitment=digest(frozen), timing=times)


def _correct_choice(problem, routes, selections, decisions):
    """Arithmetic replay, not a call to choose/decide. Never substitutes a new action."""
    _, prefix, estimates = choice.forecast(problem, routes)
    for k in METHODS:
        same(round(estimates[k]["I"].score - prefix), decisions[k]["expected"],
             "Kỳ vọng lịch không khớp")
    expected = {}
    for key, (delay, fee) in POLICIES.items():
        if key == "candidate":
            continue
        merits = {}
        for method in METHODS:
            effects = []
            for law in ("I", "C"):
                left = estimates[method][law]
                right = estimates["reference"][law]
                effects.append(left.score - right.score - fee * (left.bad(delay) - right.bad(delay)))
            merits[method] = min(effects), ("I" if effects[0] <= effects[1] else "C")
        high = max(v for v, _ in merits.values())
        tied = [m for m in METHODS if merits[m][0] == high]
        need(high >= 0, "Bảo đảm kỳ vọng")
        expected[key] = dict(selected=tied[0], tied=tied, law=merits[tied[0]][1],
                             gain=str(Fraction(high)))
    same(selections, expected, "Lựa chọn, mức tăng kỳ vọng hoặc cách phá hòa sai")


def _timing(values, keys):
    need(type(values) is dict and set(values) == set(keys)
         and all(type(v) is int and v >= (1 if k.endswith("_bytes") else 0)
                 for k, v in values.items()), "Dấu thời gian, CPU hoặc RAM không hợp lệ")


def check_plan(saved, i, seed):
    need(type(saved) is dict and set(saved) == {"frozen", "commitment", "timing"}, "Phiếu chốt")
    a = saved["frozen"]
    need(set(a) == {"index", "seed", "input_hash", "decisions", "proof", "diagnostics",
                    "choices", "visible_sha256", "solver"}, "Cấu trúc cam kết")
    same([a["index"], a["seed"]], [i, seed], "Lượt hoặc hạt không khớp")
    _settings(a["diagnostics"])
    _timing(saved["timing"], PLAN_TIMES)
    need(saved["commitment"] == digest(a), "Dấu quyết định không khớp")
    return saved["commitment"]


def _audit(r, frozen):
    errors = api.audit(r)
    need(not errors, "Kiểm toán lịch thất bại · " + str(errors[:1]))
    same([r["profile"], r["scenario"], r["n"]], ["small", "absence", 144], "Sai bài")
    routes = _routes(r["decisions"])
    need(visible(r["problem"], routes) == frozen["visible_sha256"], "Dấu đầu vào chọn lịch")
    solver.replay(r["problem"], r["decisions"], r["proof"], r["diagnostics"], frozen["solver"])
    _correct_choice(r["problem"], routes, frozen["choices"], r["decisions"])


def grade(saved, i, seed):
    """Rebuild the simulation once the full set of commitments has been sealed."""
    start, cpu = perf_counter_ns(), process_time_ns()
    key = check_plan(saved, i, seed)
    a = saved["frozen"]
    p, durations = market.prepare(seed, "absence", "small")
    need(digest(p) == a["input_hash"], "Dữ liệu đã thay đổi")
    rebuilt = perf_counter_ns()
    data = a["decisions"], a["proof"], a["diagnostics"]
    record = api.assemble(seed, "absence", "small", p, durations, data)
    scored = perf_counter_ns()
    _audit(record, a)
    need(key == digest(a), "Thay đổi quyết định sau chấm")
    now = perf_counter_ns()
    timing = dict(**saved["timing"], rebuild_ns=rebuilt - start, score_ns=scored - rebuilt,
                  audit_ns=now - scored, grade_cpu_ns=process_time_ns() - cpu, grade_peak_bytes=peak_bytes())
    return dict(index=i, record=record, choices=a["choices"], visible_sha256=a["visible_sha256"],
                commitment=key, timing=timing, notice=NOTICE, solver=a["solver"])


def readback(w, i, seed, *, audit=True):
    """Restore a sealed object from the public artifact and check the whole shift."""
    need(set(w) == {"index", "record", "choices", "visible_sha256", "commitment", "timing", "notice", "solver"}
         and w["notice"] == NOTICE, "Cấu trúc bản ghi")
    r = w["record"]
    f = dict(index=w["index"], seed=r["seed"], input_hash=r["input_hash"], decisions=r["decisions"],
             proof=r["proof"], diagnostics=r["diagnostics"], choices=w["choices"],
             visible_sha256=w["visible_sha256"], solver=w["solver"])
    _timing(w["timing"], (*PLAN_TIMES, *GRADE_TIMES))
    saved = dict(frozen=f, timing={k: w["timing"][k] for k in PLAN_TIMES}, commitment=w["commitment"])
    key = check_plan(saved, i, seed)
    if audit:
        _audit(r, f)
    return key
