"""Independent reconstruction of the /2 nominal solver trace, without SciPy optimization."""
from math import isfinite

from scipy import __version__ as scipy_version

from . import REF, identical, require

NODE_MESSAGE = ("The HiGHS status code was not recognized. "
                "(HiGHS Status 16: Solution limit reached)")
FLAG = {"status", "message", "nodes", "kind"}
VERSION = "1.15.3"


def columns(board):
    """Return global columns in job, worker, timely-before-late order.

    Quote each credit from the alternative of leaving that job unserved.
    A column is (job, worker, priority, credit) with credit in whole dong.
    """
    values = []
    for i in board.pending:
        for j in board.can[i]:
            if board.minutes[i] > board.room[j]:
                continue
            due = board.jobs[i]["due"]
            start = board.ready[j]
            for priority, possible in [(True, start + board.minutes[i] <= due),
                                       (False, start + board.room[j] > due)]:
                finish = due if priority else due + 1
                value = board.net(i, j, finish) - board.unscheduled[i]
                if possible and value > 0:
                    values.append((i, j, priority, value))
    return values


def flags(row, has_columns, lp=False):
    code, text, nodes, kind = (row[k] for k in ("status", "message", "nodes", "kind"))
    if not has_columns or kind == "skipped":
        expect = "empty" if not has_columns else "skipped"
        require(kind == expect and (not lp or kind == "empty"), "inactive solver")
        require(code is None and text is None and nodes is None, "phantom solver result")
        return
    require(type(code) is int and type(text) is str and text, "raw solver status")
    require(nodes is None or (type(nodes) is int and 0 <= nodes <= 160), "solver nodes")
    if code == 4:
        require(not lp and text == NODE_MESSAGE and nodes == 160 and kind == "limit"
                and row["x"] is not None, "unrecognized result is not a proven node cutoff")
    elif code == 0:
        require(kind == "finished" and text ==
                "Optimization terminated successfully. (HiGHS Status 7: Optimal)", "solver success")
    elif code == 1:
        require(kind == "limit" and text.startswith(("Time limit reached. (HiGHS Status 13: ",
                                                     "Iteration limit reached. (HiGHS Status 14: "))
                and text.endswith(")"), "solver limit")
    else:
        raise ValueError("unaccepted solver status")


def pricing(board, edges, lp, proof):
    require(type(lp) is dict and set(lp) == FLAG | {"prices"}, "LP fields")
    flags(lp, bool(edges), lp=True)
    require(lp["nodes"] in (None, 0), "unexpected LP nodes")
    prices = lp["prices"]
    require(type(prices) is list and len(prices) == len(board.jobs) and
            all(type(x) is int and x >= 0 for x in prices), "raw LP prices")
    if lp["kind"] != "finished":
        require(not any(prices), "prices without finished LP")
    ceiling = [0] * len(prices)
    for i, _, _, amount in edges:
        ceiling[i] = max(ceiling[i], 1000 * amount)
    clipped = [min(a, b) for a, b in zip(ceiling, prices)]
    identical(proof["prices"], clipped, "LP prices after clipping")


def incumbent(board, edges, indices, row):
    """Check even an incumbent that lost. Enforce constraints on rounded columns."""
    vector = row["x"]
    if vector is None:
        require(row["kind"] != "finished", "missing optimal vector")
        identical(row["chosen"], [], "columns without incumbent")
        return None
    require(row["kind"] in ("limit", "finished") and indices and
            type(vector) is list and len(vector) == len(indices), "regional vector dimensions")
    chosen, used = [], set()
    jobs = [[] for _ in board.people]
    for rank, x in zip(indices, vector, strict=True):
        require(type(x) is float and isfinite(x) and min(abs(x), abs(1 - x)) <= 1e-6,
                "non-integral incumbent")
        if x > .5:
            i, j, priority, _ = edges[rank]
            require(i not in used, "repeated incumbent job")
            used.add(i)
            chosen.append(rank)
            jobs[j].append((not priority, board.jobs[i]["due"], i))
    identical(row["chosen"], chosen, "global chosen column indices")
    lines = [[] for _ in board.people]
    for j in board.people:
        clock = board.ready[j]
        for late, due, i in sorted(jobs[j]):
            clock += board.minutes[i]
            require(late or clock <= due, "incumbent deadline prefix")
            lines[j].append(i)
    board.valid(lines)
    return lines


def contribution(board, people, lines):
    value = 0
    for j in people:
        t = board.ready[j]
        for i in lines[j]:
            t += board.minutes[i]
            value += board.net(i, j, t) - board.unscheduled[i]
    return value


def validate(board, plans, proof, nominal, solver):
    require(type(solver) is dict and set(solver) == {"scipy", "lp", "regions"} and
            solver["scipy"] == VERSION == scipy_version, "solver schema")
    edges = columns(board)
    pricing(board, edges, solver["lp"], proof)
    areas = sorted({p["region"] for p in board.staff})
    rows = solver["regions"]
    require(type(rows) is list and len(rows) == len(areas), "regional solver count")
    labels, nodes, skipped, limited = [], 0, False, False
    for area, row in zip(areas, rows, strict=True):
        require(type(row) is dict and set(row) == FLAG | {"region", "x", "chosen", "source"},
                "regional fields")
        identical(row["region"], area, "region order")
        people = [j for j in board.people if board.staff[j]["region"] == area]
        indices = [rank for rank, (_, j, _, _) in enumerate(edges) if j in people]
        flags(row, bool(indices))
        kind = row["kind"]
        require(not skipped or kind in ("empty", "skipped"), "solver restarted after timeout")
        skipped |= kind == "skipped"
        limited |= kind in ("limit", "skipped")
        nodes += row["nodes"] or 0
        mip = incumbent(board, edges, indices, row)
        pool = {"baseline": plans["baseline"]["routes"], "p07": plans["p07"]["routes"],
                "empty": [[] for _ in board.people]}
        if mip is not None:
            pool["mip"] = mip
        gains = {k: contribution(board, people, routes) for k, routes in pool.items()}
        winner = max(gains, key=gains.get)
        if kind == "finished":
            # Any feasible fallback is also a lower bound for the exact nominal problem.
            credited = sum(edges[k][3] for k in row["chosen"])
            floor = gains[winner]
            if "candidate" in plans:
                # A later feasible route can refute a finished label. It never
                # participates in the earlier choice of the reference.
                floor = max(floor, contribution(board, people, plans["candidate"]["routes"]))
            require(credited == floor, "finished MIP below a feasible nominal value")
        identical(row["source"], winner, "regional source or tie")
        labels.append(winner)
        for j in people:
            identical(plans[REF]["routes"][j], pool[winner][j], "reconstructed reference route")
    overall = "empty" if not edges else ("limit" if limited else "finished")
    identical(nominal, dict(edges=len(edges), nodes=nodes, lp=solver["lp"]["kind"],
                            mip=overall, region_sources=labels), "nominal solver diagnostics")
