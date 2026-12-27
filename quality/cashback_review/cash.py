"""Independent P06 default grid, ticket matrix and accrual accounting."""

from itertools import product

import lab  # initialise locked environment before numpy
import numpy as np
from retail_lab.world import make_world

N = 1000
OFF = (0, 0, 0)
FIXED = (3000000, 50, 25000)
FLAT = (0, 100, 35000)
FUND = N * 140000
METHODS = ("none", "baseline", "reference", "v1", "threshold", "simple", "static",
           "flat_dp", "candidate")
CASES = ("base", "shift", "reversal", "iid")
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "VND / 4 kỳ và quyết toán"


def check(test, label):
    if not test:
        raise ValueError(label)


def sample(seed):
    world, truth = make_world(N, seed)
    spend = np.rint(world["spend"] * 1000).astype("int64")
    base = np.rint(spend * (.10 + .42 * world["activity"])).astype("int64")
    prop = np.rint(350 + 950 * world["digital"]).astype("int64")
    cards = base, spend - base, prop
    inputs = dict(id=list(range(N)), base=base.tolist(), wallet=cards[1].tolist(),
                  interest=prop.tolist(), refund_bp=250, margin_bp=180, pull=90,
                  thresholds=[0, 10**6, 2*10**6, 3*10**6, 5*10**6, 8*10**6],
                  rates=[25, 50, 100, 150, 200], caps=[15000, 25000, 35000, 60000],
                  flat=dict(threshold=0, rate_bp=100, cap=35000), budget=N * 35000)
    return inputs, cards, truth


def v1_ledger(cards, action):
    t, r, c = action
    if not c:
        return 0, 0, 0, 0
    b, w, i = cards
    bp = np.minimum(r, c * 10000 // np.maximum(b, max(t, 1)))
    reach = 1000 if t == 0 else np.minimum(1000, (b + w//2)*1000//t)
    possible = (w * np.minimum(900, i * bp // (100+bp)) // 1000) * reach // 1000
    before = np.maximum(b, np.minimum(b+possible, max(t, -(-10000*c//r))))
    paid = before - before//40
    short = np.maximum(0, t-paid)
    move = short * ((possible > 0) & (short <= w) & (short*100 <= 9*t))
    qualifies = paid+move >= t
    subsidy = np.minimum(c, (paid+move)*r//10000) * qualifies
    increment = (paid - (b-b//40)) * qualifies
    margin = int((9*increment//500).sum())
    return margin-int(subsidy.sum()), int(subsidy.sum()), int(increment.sum()), margin


def legacy(data, cards, hidden):
    choices = set(product(data["thresholds"], data["rates"], data["caps"][:3]))
    choices.update((0, 100, j*1000) for j in range(1, 36))
    choices.add(OFF)
    scores = {a: v1_ledger(cards, a) for a in choices}
    def rank(a):
        return -scores[a][0], a[2], a[0], a[1]
    ref = min((a for a in choices if not a[0]), key=rank)
    actual = tuple(np.rint(v*hidden[k]).astype("int64") for v, k in
                   zip(cards, ("demand", "demand", "sensitivity")))
    anchors = dict(reference=ref, v1=min(choices, key=rank), baseline=FLAT)
    result = {k: dict(rule=list(a), forecast_vnd=scores[a][0],
                      score_vnd=v1_ledger(actual, a)[0]) for k, a in anchors.items()}
    result["count"] = len(choices)
    for k in ("same", "best_positive"):
        a = min((a for a in choices if a[0] and (k != "same" or a[1:] == ref[1:])), key=rank)
        diff = [x-y for x, y in zip(scores[a], scores[ref])]
        result[k] = dict(rule=list(a), delta_vnd=diff[0], saved_reward_vnd=-diff[1],
                         switched_change_vnd=diff[2], margin_change_vnd=diff[3])
    return anchors, result


def menu(anchors):
    rules = {OFF, FIXED, *anchors.values()}
    for t in (0, 1, 3, 5, 8):
        for r in (25, 50):
            caps = (15, 35) if t else ((15, 25, 35, 60) if r == 25 else (25, 35))
            rules.update((t*1000000, r, c*1000) for c in caps)
    return sorted(rules, key=lambda a: (a[2], a[0], a[1]))


def draw(hidden):
    g = hidden["rng"]
    u = g.random(8)
    demand, taste = (np.rint(1000 * hidden[k]).astype("int64") for k in ("demand", "sensitivity"))
    rounds = []
    for _ in range(4):
        scale = demand * g.integers(800, 1201, N) // 1000
        coins = g.integers(10000, size=(11, N))
        rounds.append((scale, taste, coins[0], coins[1:]))
    return u, rounds


def tickets(cards, noise, z):
    b, w, i = cards
    d, s, rounding, flags = noise
    spend = (10+z)*d
    f = np.minimum(b//10, 150000)
    ordinary = (b-f)*spend//10000
    a = ordinary*2//5
    u = w*spend//80000
    v = i*s*(26, 5, 10)[z]//20000
    early = flags < (150, 200, 400)[z]
    late = (~early) & (flags < (250, 500, 3400)[z])
    return f, a, ordinary-a, u, v, rounding, early, late


def account(pack, action, carry=False, allow=False, *, details=False):
    """Lay out two ordinary tickets and eight prospective switches per card."""
    f, left, right, u, v, rounding, early, late = pack
    n = f.size
    incoming = np.broadcast_to(carry, (n,)).astype("int64")
    t, r, c = action
    base = left + right + f*(1-incoming)
    rate = np.minimum(r, 10000*c//np.maximum(base, max(1, t)))
    alpha = np.minimum(900, v*rate//(100+rate))
    reach = np.minimum(1000, (base+4*u)*1000//t) if t else 1000
    want = (8*alpha*reach + 100*rounding)//1000000
    # Ticket j is taken only when the balance BEFORE j has not earned the maximum.
    j = np.arange(8)[:, None]
    pre = base + j*u
    request = (j < want) & (u > 0) & ((pre < t) | (pre*r < c*10000))
    short = t - base - request.sum(axis=0)*u
    moved = allow & request[0] & (short > 0) & (short <= f) & (100*short <= 9*t)
    booked = request & ((short <= 0) | moved)
    count = booked.sum(axis=0)
    amounts = np.vstack((left, right, booked*u))
    valid = amounts * ~(early | late)
    new = valid[2:].sum(axis=0)
    ordinary = valid[:2].sum(axis=0) + f
    actual = ordinary + new + f*(moved-incoming)
    late_sum = (late*amounts).sum(axis=0)

    def entitlement(net):
        return (net >= t)*np.minimum(c, net*r//10000)

    due, paid = entitlement(actual), entitlement(actual+late_sum)
    excess = paid-due
    loss = (excess+4)//5
    change = excess > 0
    service = 600*int(c > 0) + 120*count
    ops = service + 200*change
    margin = new*9//500
    profit = margin - due - loss - ops
    if not details:
        return profit, moved
    check(np.all((due >= 0) & (due <= paid) & (paid <= c)), "entitlement")
    check(np.all(actual == (valid.sum(axis=0)+f*(1-incoming+moved))), "bill balance")
    natural_count = (valid[:2] > 0).sum(axis=0)+(f > 0)
    kept = (valid[2:] > 0).sum(axis=0)
    late_switched = (late[2:] & booked).sum(axis=0)
    lines = dict(ordinary_kept_vnd=ordinary, actual_vnd=actual, transfer_vnd=new,
                 charged_vnd=count*u, transfer_count=kept, charged_count=count,
                 ordinary_count=natural_count, actual_count=natural_count+kept-incoming+moved,
                 moved_in_vnd=f*incoming, moved_out_vnd=f*moved, moved_in_count=incoming,
                 moved_out_count=moved, late_refund_vnd=late_sum,
                 late_refund_count=(late & (amounts > 0)), switched_early_count=early[2:] & booked,
                 switched_late_count=late_switched, paid_vnd=paid, due_vnd=due, reversal_vnd=excess,
                 recovered_vnd=excess-loss, written_off_vnd=loss, margin_vnd=margin, operations_vnd=ops,
                 at_cap=(paid == c) & (paid > 0), adjusted_count=change, profit_vnd=profit,
                 interim_profit_vnd=(new+u*late_switched)*9//500 - paid - service)
    return dict(committed_vnd=c*n, **{k: int(x.sum()) for k, x in lines.items()}), moved


def book(packs, actions):
    rows = []
    carry = False
    for t, (pack, action) in enumerate(zip(packs, actions, strict=True)):
        row, carry = account(pack, action, carry, t in (0, 2), details=True)
        rows.append(row)
    check(len(rows) == 4 and not carry.any(), "unsettled")
    total = {k: sum(r[k] for r in rows) for k in rows[0]}
    for kind in ("count", "vnd"):
        check(total["actual_"+kind] == total["ordinary_"+("kept_vnd" if kind == "vnd" else kind)]
              + total["transfer_"+kind], "horizon")
        check(total["moved_in_"+kind] == total["moved_out_"+kind], "timing")
    check(total["paid_vnd"] <= total["committed_vnd"] <= FUND, "budget")
    settlements = [0] + [r["recovered_vnd"] for r in rows]
    net = total["paid_vnd"]-sum(settlements)
    check(net == total["due_vnd"]+total["written_off_vnd"], "reversals")
    total.update(score=total["margin_vnd"] - net - total["operations_vnd"], violations=0,
                 budget_slack_vnd=FUND-total["committed_vnd"], paid_after_recovery_vnd=net,
                 active_cycles=sum(a[2] > 0 for a in actions))
    check(total["score"] == total["profit_vnd"], "profit")
    return total, rows, settlements
