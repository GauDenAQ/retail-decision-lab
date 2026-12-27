"""Independent scalar replay. Does not import the planner, vector ledger or API."""

from collections import Counter

from .legacy import certificate
from .spec import (DISCLAIMER, FIXED, H, HISTORIES, METHODS, N, OFF, UNIT, check_request,
                   digest, instance, menu, observed)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def grant(gross, refund, action):
    """Recalculate on the original cycle after every return, not on the next cycle's terms."""
    threshold, bp, cap = action
    for x in (gross, refund, threshold, bp, cap):
        need(type(x) is int and x >= 0, "invalid money")
    need(bp <= 10000, "rate")
    eligible = max(0, gross-refund)
    return 0 if eligible < threshold else min(cap, eligible*bp//10000)


def _observations(truth, scenario):
    # Separate reimplementation of the sampling order and categorical CDFs.
    rng = truth["rng"]
    u, e = rng.random((2, 4))
    perm = [round(1000*float(x)) for x in truth["demand"]]
    response = [round(1000*float(x)) for x in truth["sensitivity"]]
    n = len(perm)
    prior = (.5, .3, .2)

    def pick(r, w, i):
        probs = [(1-w)*p + (w if j == i else 0.) for j, p in enumerate(prior)]
        return int(r >= probs[0]) + int(r >= probs[0]+probs[1])

    track = []
    previous = None
    for t in range(4):
        if not t or scenario == "iid":
            state = pick(u[t], 0., None)
        elif scenario == "shift":
            state = 2
        elif scenario == "reversal":
            state = int(previous == 0)
        else:
            state = pick(u[t], .7, previous)
        previous = state
        signal = pick(e[t], .75, state)
        local = rng.integers(800, 1201, n).tolist()
        rounding = rng.integers(0, 10000, n).tolist()
        flags = rng.integers(0, 10000, (10,n)).T.tolist()
        track.append((state, signal, [(perm[i]*local[i]//1000, response[i], rounding[i], flags[i])
                                      for i in range(n)]))
    return track


def inspect_tree(key, tree, rules, anchors, n, budget):
    need(type(tree) is dict and set(tree) == set(HISTORIES), "missing history")
    fixed = {"none": OFF, "threshold": FIXED, **anchors}
    for h in HISTORIES:
        index = tree[h]
        need(type(index) is int and 0 <= index < len(rules), "invalid action index")
        a = rules[index]
        if key in fixed:
            need(a == fixed[key], "fixed rule changed")
        elif key == "simple":
            want = anchors["reference"] if not h or h.endswith("0") else OFF
            need(a == want, "simple rule changed")
        elif key == "static":
            need(index == tree["0"*len(h)], "static uses signal")
        elif key == "flat_dp":
            need(a.threshold == 0, "threshold under flat policy")
        promised = sum(rules[tree[h[:j]]].cap for j in range(len(h)+1))
        need(n*promised <= budget, "commitments exceed fund on history " + h)


def ticket(base, wallet, propensity, shock, regime, a, incoming, may_move):
    """Follow each order through success, early cancellation or cancellation one cycle late."""
    intensity, conversion, before, later = (
        (1000,1300,150,100), (1100,250,200,300), (1200,500,400,3000))[regime]
    scale, taste, u, coins = shock
    bill = min(150000, base//10)
    regular = (base-bill)*scale*intensity//1_000_000
    price = (wallet*scale*intensity//1_000_000)//8
    first = regular*2//5
    fixed = regular + (0 if incoming else bill)
    n = 0
    pull = False
    threshold, bp, cap = a
    if bp and price:
        power = propensity*taste*conversion//1_000_000
        rate = min(cap*10000//max(1, threshold, fixed), bp)
        propensity_bp = min(900, power*rate//(rate+100))
        reach = min(1000, (fixed+4*price)*1000//threshold) if threshold else 1000
        desired = (propensity_bp*reach*8 + 100*u)//1_000_000
        while n < desired:
            spent = fixed+n*price
            if spent >= threshold and spent*bp >= cap*10000:
                break
            n += 1
        gap = threshold-fixed-n*price
        if gap > 0:
            if may_move and n and gap <= bill and 100*gap <= 9*threshold:
                pull = True
            else:
                n = 0
    gross = fixed+n*price+int(pull)*bill
    early = late = switched = kept = new_early = new_late = late_count = ordinary = ordinary_n = 0
    for j, value in enumerate((first, regular-first) + (price,)*n):
        if not value:
            continue
        if coins[j] < before:
            early += value
            new_early += j >= 2
        elif coins[j] < before+later:
            late += value
            late_count += 1
            new_late += j >= 2
        elif j >= 2:
            switched += value
            kept += 1
        else:
            ordinary += value
            ordinary_n += 1
    paid = grant(gross, early, a)
    due = grant(gross, early+late, a)
    rev = paid-due
    credit = rev*4//5
    cost = (600 if cap else 0) + 120*n + 200*int(rev > 0)
    margin = switched*18//1000
    actual = gross-early-late
    baseline = bill+ordinary
    need(0 <= due <= paid <= cap and actual-baseline == switched+bill*(pull-incoming),
         "card imbalance")
    natural_n = ordinary_n+int(bill > 0)
    return dict(
        ordinary_kept_vnd=baseline, actual_vnd=actual, transfer_vnd=switched,
        charged_vnd=n*price, transfer_count=kept, charged_count=n,
        ordinary_count=natural_n, actual_count=natural_n+kept+pull-incoming,
        moved_in_vnd=incoming*bill, moved_out_vnd=pull*bill, moved_in_count=int(incoming),
        moved_out_count=int(pull), late_refund_vnd=late, late_refund_count=late_count,
        switched_early_count=new_early, switched_late_count=new_late, paid_vnd=paid, due_vnd=due,
        reversal_vnd=rev, recovered_vnd=credit, written_off_vnd=rev-credit, margin_vnd=margin,
        operations_vnd=cost, at_cap=int(paid > 0 and paid == cap), adjusted_count=int(rev > 0),
        profit_vnd=margin-due-(rev-credit)-cost, committed_vnd=cap,
        interim_profit_vnd=(switched+new_late*price)*18//1000-paid-600*int(cap > 0)-120*n), pull


def _integer_book(actual, expected, tag):
    need(type(actual) is dict and set(actual) == set(expected), tag+" fields")
    for field, value in expected.items():
        need(type(actual[field]) is int and actual[field] == value, tag+"."+field)


def _audit(r):
    need(type(r) is dict and set(r) == {
        "disclaimer", "seed", "scenario", "n", "unit", "input_hash", "budget_vnd",
        "anchors", "menu", "signals", "methods", "decisions", "policies", "statements",
        "recoveries", "policy_hashes", "explanation"}, "record fields")
    seed, scenario = r["seed"], r["scenario"]
    check_request(seed, scenario)
    data, truth = instance(seed)
    d = observed(data)
    need(r["input_hash"] == digest(d), "input hash")
    need(r["unit"] == UNIT and type(r["n"]) is int and r["n"] == N
         and r["disclaimer"] == DISCLAIMER and type(r["explanation"]) is str
         and r["explanation"].strip(), "metadata")
    need(type(r["budget_vnd"]) is int and r["budget_vnd"] == 4*N*35000, "fund")
    anchors = certificate(seed, r["input_hash"])["anchors"]
    rules = menu(anchors)
    need(digest(r["anchors"]) == digest(anchors) and digest(r["menu"]) == digest(rules),
         "anchor or menu")
    for field in ("decisions", "methods", "statements", "recoveries", "policies", "policy_hashes"):
        need(type(r[field]) is dict and set(r[field]) == set(METHODS), field)
    track = _observations(truth, scenario)
    signals = [s for _, s, _ in track]
    need(digest(r["signals"]) == digest(signals), "changed signals")
    profiles = list(zip(d["base"], d["wallet"], d["interest"]))
    # Cache only replays of identical realized action prefixes within this record.
    cache = {}
    for name in METHODS:
        tree = r["policies"][name]
        inspect_tree(name, tree, rules, anchors, N, r["budget_vnd"])
        need(r["policy_hashes"][name] == digest([r["input_hash"], name, rules, tree]), "tree hash")
        chosen = [tree["".join(map(str, signals[:t]))] for t in range(H)]
        need(digest(r["decisions"][name]) == digest(chosen), "wrong signal prefix")
        logs = r["statements"][name]
        need(type(logs) is list and len(logs) == H, "missing statement")
        postings = [0]
        sums = Counter()
        carry = [False]*N
        for t, (z, _, noise) in enumerate(track):
            # Every second period extinguishes outstanding timing shifts.
            index = (t, chosen[t-1] if t % 2 else None, chosen[t])
            if index not in cache:
                row = Counter()
                due = []
                for params, advance, shock in zip(profiles, carry, noise, strict=True):
                    fields, moved = ticket(*params, shock, z, rules[chosen[t]], advance, t in (0,2))
                    row.update(fields)
                    due.append(moved)
                cache[index] = row, due
            row, carry = cache[index]
            _integer_book(logs[t], row, f"{name}.{t}")
            sums.update(row)
            postings.append(row["recovered_vnd"])
        need(not any(carry) and digest(r["recoveries"][name]) == digest(postings),
             "missing later recovery")
        need(sums["paid_vnd"] <= sums["committed_vnd"] <= r["budget_vnd"], "overspend")
        need(sums["actual_vnd"]-sums["ordinary_kept_vnd"] == sums["transfer_vnd"]
             and sums["ordinary_count"]+sums["transfer_count"] == sums["actual_count"]
             and sums["moved_out_vnd"] == sums["moved_in_vnd"], "intertemporal imbalance")
        sums.update(dict(score=sums["profit_vnd"], violations=0,
                         active_cycles=sum(rules[j].cap > 0 for j in chosen),
                         budget_slack_vnd=r["budget_vnd"]-sums["committed_vnd"],
                         paid_after_recovery_vnd=sums["paid_vnd"]-sum(postings)))
        _integer_book(r["methods"][name], sums, name)


def audit(record: dict) -> list[str]:
    try:
        _audit(record)
        return []
    except (TypeError, ValueError, KeyError, ArithmeticError, IndexError,
            AttributeError, RecursionError) as exc:
        return [str(exc)[:155] or "invalid evidence"]

