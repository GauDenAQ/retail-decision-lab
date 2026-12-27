"""Challenge the phase internals and the real v3 entry point on held-out fixtures."""

from copy import deepcopy

from dispatch import optimizer
from research.portfolio_components import frontier, limits, review, solver
from research.portfolio_solver import solver as archive

from . import oracle, fixtures
from .certificate import stamp
from .oracle import need


def tiny(count=1500):
    stats = dict(
        problems=count, trials=0, improved=0, proved=0, negative=0, joins=0, full=0, clipped=0
    )
    for index in range(count):
        p = fixtures.random_case(index)
        raw = stamp(p)
        rows, best = oracle.exact(p)
        stats["negative"] += best < 0
        for proof in (oracle.zero(p), fixtures.prices(p, index)):
            for candidate in (rows, rows[::2], []):
                b = oracle.result(p, candidate, proof)
                stats["trials"] += 1
                claim = review.proves(p, b)
                stats["proved"] += claim
                need(claim == (best == b["score"]), f"Separation rejected at {index}")
                for fn in (frontier.improve, frontier.recover):
                    meter = limits.Budget(clock=False)
                    ans = fn(p, b, meter)
                    stats["joins"] += meter.stats.get("joins", 0)
                    clipped = bool(meter.stats.get("discarded") or meter.stats.get("thinned"))
                    stats["clipped" if clipped else "full"] += 1
                    if ans is None:
                        need(clipped or best == b["score"], f"Missed improvement at {index}")
                    else:
                        stats["improved"] += 1
                        actual = oracle.ledger(p, ans[0])
                        need(best >= actual == ans[1] > b["score"], f"Wrong improvement at {index}")
                        need(clipped or actual == best, f"Suboptimal full search at {index}")
        need(raw == stamp(p), "Input was modified")
    return stats


def joins():
    stats = dict(problems=0, joins=0)
    for i in range(36):
        p = fixtures.cash_case(i)
        opt = oracle.digital_exact(p)
        b = oracle.result(p, proof=fixtures.prices(p, i))
        meter = limits.Budget(clock=False)
        ans = frontier.recover(p, b, meter)
        need(not meter.stats.get("thinned") and not meter.stats.get("discarded"), "Clipped join")
        stats["problems"] += 1
        stats["joins"] += meter.stats.get("joins", 0)
        need(ans is not None and oracle.ledger(p, ans[0]) == ans[1] == opt, "Half-join error")
        need(review.proves(p, oracle.result(p, ans[0], b["proof"])), "Cash proof")
    return stats


def stresses():
    p = fixtures.powers()
    exact = oracle.ledger(p, [[3, None], [25, None]])
    need(exact == p["budget"] and all(o["reserve"] == o["gain"] for o in p["offers"]), "Powers")
    b = oracle.result(p)
    try:
        frontier.improve(p, b, limits.Budget(clock=False))
    except limits.Interrupted as e:
        need(str(e) == "states", "Unexpected interruption")
    else:
        raise ValueError("Expected state exhaustion was not reached")
    meter = limits.Budget(clock=False)
    rows, score = frontier.recover(p, b, meter)
    need(
        oracle.ledger(p, rows) == score and score < exact and meter.stats["thinned"] > 0,
        "Expected a lossy half-join",
    )
    need(not review.proves(p, oracle.result(p, rows)), "False supplemental proof")
    out = dict(powers=dict(optimum=exact, score=score, rows=rows, trimmed=meter.stats["thinned"]))
    for make in (fixtures.overlap, fixtures.bridge, fixtures.disjoint):
        p = make()
        best = oracle.exact(p)[1]
        b = oracle.result(p)
        stats = {}
        for fn in (frontier.improve, frontier.recover):
            meter = limits.Budget(clock=False)
            ans = fn(p, b, meter)
            need(ans is not None and oracle.ledger(p, ans[0]) == ans[1] <= best, "Wrong assignment")
            if fn == frontier.improve:
                need(ans[1] == best, "Full DP did not reach a known optimum")
            stats[fn.__name__] = dict(
                score=ans[1],
                discarded=meter.stats.get("discarded", 0),
                components=meter.stats["components"],
            )
        out[make.__name__] = dict(optimum=best, **stats)
    return out


def end_to_end():
    batch = [fixtures.overlap(), fixtures.bridge(), fixtures.disjoint()]
    batch.extend(fixtures.random_case(i) for i in range(1500, 1530))
    stats = dict(trials=len(batch), proved=0, matches=0)
    for p in batch:
        start = stamp(p)
        truth = oracle.exact(p)[1]
        reference = optimizer.solve(deepcopy(p))
        prior = archive.run(deepcopy(p), mode="guard", strict=True)
        x, e = solver.run(p, strict=True)
        need(stamp(p) == start, "Supplier mutated the input")
        v0, v2, v3 = [oracle.inspect(p, d) for d in (reference, prior[0], x)]
        check = review.verify(p, x, e, reference=reference, prior=prior)
        need(
            v0
            <= v2
            <= v3
            <= truth
            <= min(reference["ceiling"], prior[1]["summary"]["upper"], check["upper"]),
            "Invalid chain of bounds",
        )
        stats["proved"] += check["upper"] == v3
        stats["matches"] += v3 == truth
    return stats
