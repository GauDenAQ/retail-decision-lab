"""Post-hoc second opinion on open claims. Integer-only and solver-free."""

from __future__ import annotations

from research.scheduling.certificate import verify as workforce_relaxed

from ..reduction import need
from ..verify import _plan, normalize, stamp, verify


def finish(problem, schedule, certificate):
    """Inspect another upper bound without changing a schedule or the first certificate."""
    summary = verify(problem, schedule, certificate)
    best = summary["best_score"]
    before = upper = summary["upper"]
    reason, states = "already_closed", 0
    if before > best:
        holder = certificate["proposal"] or normalize(problem, schedule)
        priced = _plan(problem, holder["rows"], certificate["proof"]["prices"])
        need(priced["score"] == best, "Supplement has a different incumbent")
        info = workforce_relaxed(problem, priced, limit=16_384)
        upper = min(upper, info["secondary_ceiling"])
        reason = info["leaves"][0]["reason"]
        states = info["states"]
        need(best <= upper <= before, "Contradictory supplemental interval")
    status = "beaten" if summary["gain"] else "optimal" if upper == best else "open"
    return dict(certificate_sha256=stamp(certificate), score=best, primary_upper=before,
                second_upper=upper, open_gap=upper - best, original_status=status,
                reason=reason, states=states)
