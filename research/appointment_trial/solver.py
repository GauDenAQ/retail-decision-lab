"""P07 trial v2. Preserve the old model and tie order, retain every regional proposal."""

from __future__ import annotations

from copy import deepcopy
from math import isfinite
from time import perf_counter
import warnings

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from research.shift_assignment import nominal as model, search
from research.shift_assignment.plan import Board, keep_and_fill, ordered, original

from .registry import encode, need, same, sha

SECONDS = 2.0
NODE_CAP = 160
VERSION = "1.15.3"
LIMIT = "The HiGHS status code was not recognized. (HiGHS Status 16: Solution limit reached)"
FINISHED = "Optimization terminated successfully. (HiGHS Status 7: Optimal)"
ORDINARY = ("Time limit reached. (HiGHS Status 13: ",
            "Iteration limit reached. (HiGHS Status 14: ")


class SolverFailure(ValueError):
    """Capture technical diagnostics without solver objectives, scores or paths."""

    def __init__(self, reason, *, part, region=None, raw=None):
        row = raw or {}
        status, nodes, message = (row.get(k) for k in ("status", "nodes", "message"))
        x = row.get("x")
        info = dict(part=part, region=region, scipy=scipy.__version__, reason=reason,
                    status=status if type(status) is int else None,
                    nodes=nodes if type(nodes) is int else None,
                    width=len(x) if type(x) is list else None,
                    message=message if message in (LIMIT, FINISHED) else None,
                    message_sha256=sha(message.encode("utf-8")) if type(message) is str else None)
        self.detail = info
        super().__init__("P07 · " + encode(info).decode("utf-8"))


def _test(condition, reason, row=None, region=None):
    if not condition:
        raise SolverFailure(reason, part="LP" if region is None else "MIP",
                            region=region, raw=row)


def _status(row, region):
    """Classify metadata only. A status-4 receipt is provisional pending integer checks."""
    code, message, nodes = row["status"], row["message"], row["nodes"]
    _test(type(code) is int and type(message) is str and
          (nodes is None or (type(nodes) is int and nodes >= 0)),
          "Kiểu mã, thông báo hoặc số nút", row, region)
    if code == 0 and message == FINISHED:
        return "finished"
    if code == 1 and message.startswith(ORDINARY) and message.endswith(")"):
        return "limit"
    if (region is not None and code == 4 and message == LIMIT and nodes == NODE_CAP
            and scipy.__version__ == VERSION and row["x"] is not None):
        return "pending"
    raise SolverFailure("Trạng thái ngoài quy tắc đã khóa",
                        part="LP" if region is None else "MIP", region=region, raw=row)


def _raw(answer):
    return dict(status=answer.status, message=answer.message,
                nodes=getattr(answer, "mip_node_count", None))


def _group(b, edges):
    return [(r, [k for k, (_, j, _) in enumerate(edges) if b.staff[j]["region"] == r])
            for r in sorted({s["region"] for s in b.staff})]


def _integer_rows(A, rhs, chosen, raw, region):
    """Evaluate A[:,chosen] @ 1 <= rhs with Python integers, even for losing regions."""
    used = [0] * len(rhs)
    for k in chosen:
        for i in range(A.indptr[k], A.indptr[k + 1]):
            row, value = int(A.indices[i]), A.data[i]
            _test(int(value) == value, "Hệ số hàng không nguyên", raw, region)
            used[row] += int(value)
    _test(all(int(v) == v and total <= int(v) for total, v in zip(used, rhs, strict=True)),
          "Vi phạm ràng buộc nguyên sau làm tròn", raw, region)


def _proposal(b, edges, A, rhs, region, cols, raw):
    """Reconstruct a checked incumbent. No incumbent for a skipped or empty region."""
    status, message, nodes, x = (raw[k] for k in ("status", "message", "nodes", "x"))
    if status is None or not cols:
        _test(status is message is nodes is x is None, "Bằng chứng khi chưa gọi", raw, region)
        return ("skipped" if cols else "empty"), [], ordered([[] for _ in b.staff])
    kind = _status(raw, region)
    _test(nodes is None or nodes <= NODE_CAP, "Vượt trần nút", raw, region)
    if x is None:
        _test(status == 1, "Thiếu nghiệm nguyên", raw, region)
        return kind, [], ordered([[] for _ in b.staff])
    _test(type(x) is list and len(x) == len(cols) and
          all(type(v) is float and isfinite(v) and min(abs(v), abs(v - 1)) <= 1e-6 for v in x),
          "Sai chiều hoặc biến không nhị phân", raw, region)
    chosen = [k for k, v in zip(cols, x, strict=True) if round(v) == 1]
    _integer_rows(A, rhs, chosen, raw, region)
    tmp = [[] for _ in b.staff]
    for k in chosen:
        i, j, early = edges[k]
        tmp[j].append((not early, b.jobs[i]["due"], i))
    routes = ordered([[i for _, _, i in sorted(line)] for line in tmp])
    try:
        b.check(routes)
    except ValueError as exc:
        raise SolverFailure("Lịch vùng không khả thi", part="MIP", region=region, raw=raw) from exc
    return ("limit" if kind == "pending" else kind), chosen, routes


def _combine(b, matrix, incumbents, lp, regions):
    """Validate all returns and keep each region's first nominal maximizer."""
    edges, _, A, rhs = matrix
    groups = _group(b, edges)
    need(type(regions) is list and len(regions) == len(groups), "Số vùng")
    prices = lp["prices"]
    _test(type(prices) is list and len(prices) == b.n and
          all(type(x) is int and x >= 0 for x in prices), "Giá LP", lp)
    lp_kind = _status(lp, None) if edges else "empty"
    if not edges:
        _test(all(lp[k] is None for k in ("status", "message", "nodes")), "LP rỗng", lp)
    _test(lp_kind == "finished" or not any(prices), "Giá thiếu căn cứ", lp)
    _test(lp["nodes"] in (0, None), "Số nút của LP", lp)
    lp_receipt = dict(status=lp["status"], message=lp["message"], nodes=lp["nodes"],
                      kind=lp_kind, prices=prices)
    fallback = [*incumbents, ("empty", ordered([() for _ in b.staff]))]
    complete, proposals, evidence = [()] * b.m, [()] * b.m, []
    nodes, mip_kind, expired = 0, "empty", False
    for (region, cols), raw in zip(groups, regions, strict=True):
        kind, chosen, routes = _proposal(b, edges, A, rhs, region, cols, raw)
        _test(not expired or kind in ("skipped", "empty"), "Gọi lại khi đã hết giờ", raw, region)
        expired = expired or kind == "skipped"
        if kind in ("skipped", "limit"):
            mip_kind = "limit"
        elif kind == "finished" and mip_kind == "empty":
            mip_kind = "finished"
        nodes += raw["nodes"] or 0
        staff = [j for j, member in enumerate(b.staff) if member["region"] == region]
        # Empty local MIP is redundant with the earlier empty fallback.
        choices = fallback + ([("mip", routes)] if chosen else [])
        source, best = max(choices, key=lambda pair: sum(
            b.nominal_gain(j, pair[1][j]) for j in staff))
        for j in staff:
            complete[j], proposals[j] = best[j], routes[j]
        evidence.append(dict(region=region, status=raw["status"], message=raw["message"],
                             nodes=raw["nodes"], kind=kind, x=raw["x"], chosen=chosen, source=source))
    result = ordered(complete)
    b.check(ordered(proposals))
    b.check(result)
    proof = model.certificate(b, prices)
    need(b.nominal(result) <= proof["ceiling"], "Cận lịch danh nghĩa")
    diag = dict(edges=len(edges), lp=lp_kind, mip=mip_kind, nodes=nodes,
                region_sources=[q["source"] for q in evidence])
    return result, proof, diag, dict(scipy=scipy.__version__, lp=lp_receipt, regions=evidence)


def nominal(b, incumbents):
    """Same LP and regional MIPs, time and node limits as shift_assignment.nominal.solve."""
    matrix = model._matrix(b)
    edges, c, A, rhs = matrix
    start = perf_counter()
    lp = dict(status=None, message=None, nodes=None, prices=[0] * b.n)
    regions = []
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
        if edges:
            try:
                answer = linprog(c, A_ub=A, b_ub=rhs, method="highs",
                                 options={"time_limit": SECONDS / 4, "threads": 1})
                lp.update(_raw(answer))
                if _status(lp, None) == "finished":
                    lp["prices"] = [max(0, round(-float(x) * model.SCALE))
                                    for x in answer.ineqlin.marginals[:b.n]]
            except SolverFailure:
                raise
            except Exception as exc:
                raise SolverFailure(type(exc).__name__, part="LP", raw=lp) from exc
        groups = _group(b, edges)
        for index, (region, cols) in enumerate(groups):
            raw = dict(status=None, message=None, nodes=None, x=None)
            remaining = (SECONDS - (perf_counter() - start)) / (len(groups) - index)
            if cols and remaining > 0:
                try:
                    answer = milp(c[cols], integrality=1, bounds=Bounds(0, 1),
                                  constraints=LinearConstraint(A[:, cols], -np.inf, rhs),
                                  options={"threads": 1, "mip_rel_gap": 0.0, "presolve": True,
                                           "time_limit": remaining, "node_limit": NODE_CAP})
                    raw.update(_raw(answer))
                    raw["x"] = answer.x.tolist() if answer.x is not None else None
                    # A response with status=None must never masquerade as an uncalled region.
                    _status(raw, region)
                except SolverFailure:
                    raise
                except Exception as exc:
                    raise SolverFailure(type(exc).__name__, part="MIP", region=region, raw=raw) from exc
            regions.append(raw)
    # Post-check all regional returns outside the fixed solver budget.
    return _combine(b, matrix, incumbents, lp, regions)


def decide(problem):
    """Use exactly the original P07 routines outside the return-code handling."""
    need(scipy.__version__ == VERSION and model.NODE_CAP == NODE_CAP and search.PASSES == 4,
         "Phiên bản hoặc giới hạn bộ giải")
    b = Board(deepcopy(problem))
    try:
        base = keep_and_fill(b)
        try:
            legacy, legacy_status = original(b, SECONDS)
        except Exception as exc:
            raise SolverFailure(type(exc).__name__, part="P07") from exc
        ref, proof, diag, evidence = nominal(b, [("baseline", base), ("p07", legacy)])
        plans = dict(baseline=base, p07=legacy, reference=ref)
        best, warm, local = search.choose(b, list(reversed(tuple(plans.items()))), search.PASSES)
        plans["candidate"] = best
        decisions = {k: b.emit(routes, proof["ceiling"]) for k, routes in plans.items()}
        info = dict(p07=legacy_status, nominal=diag, search=local,
                    screen=b.emit(warm, proof["ceiling"]), seconds=SECONDS, passes=search.PASSES)
        return decisions, proof, info, evidence
    finally:
        b.prefix.cache_clear()


def replay(problem, decisions, proof, diagnostics, evidence):
    """Check the raw incumbent and original regional winners without either optimizer."""
    same(evidence["scipy"], VERSION, "Phiên bản SciPy trên phiếu")
    need(scipy.__version__ == VERSION, "Phiên bản SciPy")
    b = Board(problem)
    try:
        incumbents = [(k, ordered(decisions[k]["routes"])) for k in ("baseline", "p07")]
        for _, plan in incumbents:
            b.check(plan)
        ref, bound, meta, rebuilt = _combine(
            b, model._matrix(b), incumbents, evidence["lp"], evidence["regions"])
        same(rebuilt, evidence, "Phiếu bộ giải, cột hoặc nguồn vùng sai")
        same(bound, proof, "Chứng thư danh nghĩa")
        same(meta, diagnostics["nominal"], "Trạng thái tổng hợp danh nghĩa")
        same(ref, decisions["reference"]["routes"], "Lịch danh nghĩa không khớp vùng")
    finally:
        b.prefix.cache_clear()
