"""Vector settlement. Amounts and ticket counts are integers. Later credits belong to origin."""

from typing import NamedTuple

import numpy as np

from .spec import H, MARKETS, OFF, Rule

# Per-card values before aggregation. A moved bill cannot be cancelled.
class Tape(NamedTuple):
    ordinary: np.ndarray
    ordinary0: np.ndarray
    ordinary1: np.ndarray
    ordinary_count: np.ndarray
    extras: np.ndarray
    bill: np.ndarray
    response: np.ndarray
    rounding: np.ndarray
    early: np.ndarray
    late: np.ndarray
    ordinary_late_count: np.ndarray


def prepare(d, z, noise):
    mult, factor, early, late = MARKETS[z]
    base = np.asarray(d["base"], dtype=np.int64)
    bill = np.minimum(150000, base//10)
    ordinary = (base-bill)*noise.demand*mult//1_000_000
    piece = np.asarray(d["wallet"], dtype=np.int64)*noise.demand*mult//8_000_000
    interest = np.asarray(d["interest"], dtype=np.int64)*noise.interest*factor//1_000_000
    x = ordinary*2//5
    sizes = np.stack((x, ordinary-x))
    paid = noise.cancellations >= early
    valid = noise.cancellations >= early+late
    return Tape(ordinary, (sizes*paid[:2]).sum(0), (sizes*valid[:2]).sum(0),
                (valid[:2] & (sizes > 0)).sum(0), piece, bill, interest, noise.round_bp,
                (~paid[2:]).cumsum(0), (paid[2:] & ~valid[2:]).cumsum(0),
                ((sizes > 0) & paid[:2] & ~valid[:2]).sum(0))


def reward(net, rule):
    return np.where(net >= rule.threshold, np.minimum(rule.cap, net*rule.rate_bp//10000), 0)


def transact(tape, rule: Rule, incoming, allow_pull, *, detailed=False):
    """Ticket choice uses only gross spending. Cancellation masks affect settlement afterwards."""
    n = len(tape.bill)
    bill = tape.bill
    start = tape.ordinary + bill*(1-incoming)
    ticket = tape.extras
    threshold, rate, cap = rule
    if rule == OFF:
        switched = np.zeros(n, dtype=np.int64)
        pulled = np.zeros(n, dtype=bool)
    else:
        effective = np.minimum(rate, cap*10000//np.maximum(start, max(1, threshold)))
        share = np.minimum(900, tape.response*effective//(100+effective))
        reach = (np.minimum(1000, (start + ticket*4)*1000//threshold) if threshold else 1000)
        desired = (8*share*reach//100 + tape.rounding)//10000
        target = max(threshold, (cap*10000 + rate-1)//rate)
        room = (np.maximum(0, target-start)+ticket-1)//np.maximum(1, ticket)
        choices = np.where(ticket > 0, np.minimum(desired, room), 0)
        gap = threshold-start-choices*ticket
        pulled = ((choices > 0) & (gap > 0) & (gap <= bill) &
                  (1000*gap <= 90*threshold) & allow_pull)
        switched = np.where((gap <= 0) | pulled, choices, 0)
    col = np.arange(n)
    early = np.where(switched > 0, tape.early[switched-1, col], 0)
    late = np.where(switched > 0, tape.late[switched-1, col], 0)
    kept = switched-early-late
    added = kept*ticket
    regular = bill*(1-incoming+pulled)
    initial = tape.ordinary0 + regular + (switched-early)*ticket
    final = tape.ordinary1 + regular + added
    first, due = reward(initial, rule), reward(final, rule)
    reverse = first-due
    recovered = reverse*80//100
    margin = added*180//10000
    ops = 600*int(rule != OFF) + 120*switched + 200*(reverse > 0)
    net = margin-first+recovered-ops
    if not detailed:
        return net, pulled
    natural = tape.ordinary1+bill
    interim = (switched-early)*ticket*180//10000-first-600*int(rule != OFF)-120*switched
    natural_count = tape.ordinary_count+(bill > 0)
    actual_count = natural_count-incoming+pulled+kept
    if (np.any(first > cap) or np.any(reverse < 0)
            or np.any(final-natural != added + bill*pulled - bill*incoming)):
        raise ArithmeticError("Broken per-card ledger")
    values = dict(
        ordinary_kept_vnd=natural, actual_vnd=final, transfer_vnd=added,
        charged_vnd=switched*ticket, transfer_count=kept, charged_count=switched,
        ordinary_count=natural_count, actual_count=actual_count,
        moved_in_vnd=bill*incoming, moved_out_vnd=bill*pulled,
        moved_in_count=incoming, moved_out_count=pulled,
        late_refund_vnd=initial-final, late_refund_count=tape.ordinary_late_count+late,
        switched_early_count=early, switched_late_count=late,
        paid_vnd=first, due_vnd=due, reversal_vnd=reverse, recovered_vnd=recovered,
        written_off_vnd=reverse-recovered, margin_vnd=margin, operations_vnd=ops,
        at_cap=(first == cap) & (cap > 0), adjusted_count=(reverse > 0),
        profit_vnd=net, interim_profit_vnd=interim,
    )
    result = {k: int(v.sum()) for k, v in values.items()}
    result["committed_vnd"] = n*cap
    return result, pulled


def total(periods, n, budget):
    totals = {name: sum(row[name] for row in periods) for name in periods[0]}
    if (totals["committed_vnd"] > budget or totals["paid_vnd"] > totals["committed_vnd"]
            or totals["actual_vnd"]-totals["ordinary_kept_vnd"] != totals["transfer_vnd"]
            or totals["actual_count"]-totals["ordinary_count"] != totals["transfer_count"]):
        raise ArithmeticError("Unbalanced horizon")
    totals.update(score=totals["profit_vnd"], violations=0,
                  active_cycles=sum(p["committed_vnd"] > 0 for p in periods),
                  budget_slack_vnd=budget-totals["committed_vnd"],
                  paid_after_recovery_vnd=totals["paid_vnd"]-totals["recovered_vnd"])
    return totals


def replay(d, tapes, decisions):
    n, budget = len(d["base"]), H*d["budget"]
    carry = np.zeros(n, dtype=bool)
    periods = []
    if len(tapes) != H or len(decisions) != H:
        raise ValueError("Expected four cycles")
    for t, (tape, rule) in enumerate(zip(tapes, decisions)):
        row, carry = transact(tape, rule, carry, t % 2 == 0, detailed=True)
        periods.append(row)
    if carry.any():
        raise ArithmeticError("Borrowed beyond horizon")
    postings = [0] + [p["recovered_vnd"] for p in periods]
    # Month t+1, including the final adjustment, receives money for month t.
    return total(periods, n, budget), periods, postings

