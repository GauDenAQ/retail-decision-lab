"""No import from scheduling_app, dispatch or the proof producers.

Use the independent public model and proof replay in quality.certificate_review.
Only report a v3 upper bound where we can prove it from scratch or by a tighter
independently valid upper bound. An unsupported case causes an explicit failure.
"""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from itertools import combinations

from quality.certificate_review import NOTICE, UNIT
from quality.certificate_review.contract import Book, check, integer, keys, same, stamp
from quality.certificate_review.proof import validate

VERSION = "dispatch-case-1"
ORDER = ("v0", "v3", "screen")
SIZES = {"smoke": (80, 4), "small": (1000, 8)}
SCENARIOS = ("initial", "steady", "absence", "withdrawals", "contraction", "combined", "exchange")


def rank(n, seed, name, size):
    indexed = [(sha256(f"redispatch/{name}/{seed}/{i}".encode()).digest(), i) for i in range(n)]
    return sorted(i for _, i in sorted(indexed)[:size])


def exercise_source(source, seed):
    n = source["n"]
    rate = (1000 + seed - 13601) * 1000
    same([source["capacity"], source["budget"]], [[1, n - 1, 0], 101 * rate], "exercise limits")
    check(len(source["offers"]) == n, "one offer per client")
    for i, offer in enumerate(source["offers"]):
        if i == n-1:
            ch, units, gain = 0, 0, 1
        elif i == n-2:
            ch, units, gain = 1, 50, 4_975_000
        elif not i:
            ch, units, gain = 1, 52, 5_200_000
        else:
            ch, units, gain = 1, 51, 5_100_000-i
        same(offer, dict(channel=ch, client=i, reserve=rate*units, region=0, product=0,
                         minutes=0 if ch else 12, gain=gain), "exercise offer")
    for i, worker in enumerate(source["staff"]):
        same(worker, dict(region=1 if i else 0, minutes=60, skills=[0]), "exercise worker")


def reconstruct(data):
    cfg = data["recipe"]
    keys(cfg, "seed scenario profile capacity_pct budget_pct seconds")
    integer(cfg["seed"], 13601, 13699)
    integer(cfg["seconds"], 0, 30)
    for field in ("budget_pct", "capacity_pct"):
        integer(cfg[field], 0, 100)
    seed, mode = cfg["seed"], cfg["scenario"]
    check(mode in SCENARIOS and cfg["profile"] in SIZES, "unsupported recipe")
    n, count = SIZES[cfg["profile"]]
    raw, prior = data["source"], data["initial"]
    original = Book(raw)
    check(raw["n"] == n and len(raw["staff"]) == count, "size")
    same([raw["blocked"], raw["prior"], raw["penalties"]], [[], [], [600, 200, 50]], "history")
    if mode == "exchange":
        exercise_source(raw, seed)
    else:
        same([raw["capacity"], raw["budget"]], [[n // 10, n * 3 // 20, n * 17 // 100], 1650*n],
             "base limits")
        check(all(a["minutes"] == 60 for a in raw["staff"]), "initial time")
    check((prior is None) == (mode in {"initial", "exchange"}), "required prior")
    p = deepcopy(raw)
    if prior is not None:
        check(type(prior) is dict, "prior format")
        original.plan(prior)
        p["prior"] = prior["rows"]
    missed = rank(count, seed, "staff", int(mode in {"combined", "absence"}))
    for w in missed:
        p["staff"][w]["minutes"] = 0
    size = {"combined": 3*n//50, "withdrawals": n//10}.get(mode, 0)
    p["blocked"] = rank(n, seed, "withdraw", size)
    p["budget"] = cfg["budget_pct"] * raw["budget"] // 100
    p["capacity"] = [cfg["capacity_pct"] * v // 100 for v in raw["capacity"]]
    check(stamp(p) == data["problem_sha256"], "different revised problem")
    context = dict(n=n, offers=len(p["offers"]), staff=count, absent=missed, blocked=size,
                   base_budget=raw["budget"], budget=p["budget"], base_capacity=raw["capacity"],
                   capacity=p["capacity"], prior_contacts=len(p["prior"]),
                   prior_score=prior["score"] if prior is not None else None)
    return Book(p), context


def enumerate_exchange(book):
    """All feasible singletons and pairs, plus the independent, free call."""
    sms = [o for o in book.offers if o["channel"] == 1]
    budget, calls, slots = book.limits[:3]
    check(sum(sorted(o["reserve"] for o in sms)[:3]) > budget, "triples possible")
    hi = max((o["gain"] for o in sms if slots and o["reserve"] <= budget), default=0)
    if slots >= 2:
        for a, b in combinations(sms, 2):
            if a["reserve"] + b["reserve"] <= budget:
                hi = max(hi, a["gain"] + b["gain"])
    return hi + int(bool(calls))


def compare_book(book, plan, baseline, upper):
    check(type(plan) is dict, "a six-field plan is required")
    ledger, price, _, rows = book.plan(plan)
    current, used = book.assignment(rows)
    old = book.history
    ref = book.assignment(baseline["rows"])[0]
    kept = sum(row == old.get(i) for i, row in current.items())
    dropped, changed, moved = ledger["events"]
    changes = dict(kept=kept, added=len(current.keys()-old.keys()), dropped=dropped, changed=changed,
                   moved=moved, withdrawn=len(old.keys() & book.blocked))
    check(sum(changes.values()) == len(current.keys() | old.keys()), "incomplete edit partition")
    score = ledger["score"]
    integer(upper, score, price)

    def event(i, mapping):
        if i in mapping:
            j, a = mapping[i]
            o = book.offers[j]
            return dict(offer=j, worker=a, channel=("call", "sms", "app")[o["channel"]],
                        product="P%02d" % (o["product"] + 2))
        return None

    edits = [dict(client=i, before=event(i, ref), after=event(i, current))
             for i in range(book.p["n"]) if current.get(i) != ref.get(i)]
    result = dict(score=score, price_upper=price, upper=upper, gap=upper-score, changes=changes,
                  delta_vs_v0=score-baseline["score"], changed_vs_v0=len(edits),
                  usage=used[1:4], worker_minutes=used[4:])
    for name in ("gross", "penalty", "reserve", "contacts", "minutes"):
        result[name] = ledger[name]
    return result, edits



def exclude_increment(book, plan, claimed, *, max_states=65_536, max_work=2_500_000, stats=None):
    """Test the target claimed+1 using retained full resource vectors and integer prices."""
    unit = 10**6
    q = book.prices(plan["proof"])
    room = book.root(q) - (claimed + 1) * unit
    if stats is not None:
        stats.update(margin_millionths=room, groups=0, decisions=0, work=0, peak_states=0)
    if room < 0:
        return True
    groups = []
    for _, menu in book.menus():
        paid = [(gain*unit - sum(q[k]*v for k, v in use), use) for _, _, gain, use in menu]
        best = max(value for value, _ in paid)
        groups.append([(best-value, use) for value, use in paid if best-value <= room])
    # Process forced actions first, then scarce worker choices and expensive
    # deviations. Unspent resources that no remaining menu can use are charged
    # immediately. Saturate the balance to merge histories with identical futures.
    def order(group):
        only = len(group) == 1
        staff = any(k >= 4 for _, use in group for k, _ in use)
        penalty = 0 if only else sorted(cost for cost, _ in group)[1]
        return only, staff, penalty

    groups.sort(key=order, reverse=True)
    if stats is not None:
        stats.update(groups=len(groups), decisions=sum(len(g) > 1 for g in groups))
    states = {tuple(book.limits): 0}
    work = 0
    remaining = []
    total = [0] * len(q)
    for group in reversed(groups):
        remaining.append(total.copy())
        for k in {i for _, use in group for i, _ in use}:
            total[k] += max(dict(use).get(k, 0) for _, use in group)
    for group in groups:
        available = remaining.pop()
        work += len(states)*len(group)
        check(work <= max_work, "review operation limit, no conclusion")
        after = {}
        for rest, prior in states.items():
            for delta, use in group:
                if prior + delta > room:
                    continue
                resources = list(rest)
                for k, v in use:
                    resources[k] -= v
                if min(resources) < 0:
                    continue
                cost = prior + delta
                for i, cap in enumerate(available):
                    if resources[i] > cap:
                        cost += q[i] * (resources[i]-cap)
                        resources[i] = cap
                if cost > room:
                    continue
                key = tuple(resources)
                after[key] = min(after.get(key, room+1), cost)
                check(len(after) <= max_states, "review state limit, no conclusion")
        if stats is not None:
            stats.update(work=work, peak_states=max(stats["peak_states"], len(after)))
        if not after:
            return True
        states = after
    for rest, loss in states.items():
        waste = sum(x*y for x, y in zip(rest, q, strict=True))
        if loss + waste <= room:
            return False
    return True


def provenance(book, data):
    """Tie the included v2 portfolio to the case, separately from proving the upper bound."""
    result = data["v3"]
    evidence = data["v3_evidence"]
    original, archive = evidence["plan"], evidence["portfolio"]
    first, second = archive["summary"], evidence["summary"]
    check(archive["mode"] == "guard", "expected guard mode")
    check(first["basis"] in ("optimal", "compared"), "strict mode requires a verified fallback")
    plans = archive["solutions"]
    if "v0" in plans:
        same(plans["v0"], data["v0"], "v0 identity")
    for plan in [original, *plans.values()]:
        check(type(plan) is dict, "component plan format")
        book.plan(plan)
    check(original["score"] == max(a["score"] for a in plans.values()), "v2 winner")
    same(plans[first["winner"]]["rows"], original["rows"], "v2 reference")
    same(plans[first["price"]]["proof"], original["proof"], "v2 public price")
    same(original["proof"], result["proof"], "copied prices")
    check(data["v0"]["score"] <= original["score"] <= result["score"] <= second["upper"]
          <= first["upper"] <= original["ceiling"], "portfolio sandwich")
    if original["score"] == result["score"]:
        same(original["rows"], result["rows"], "v3 tie")
    return second["upper"]


def audit(record):
    keys(record, "version disclaimer payload payload_sha256 summary")
    same([record["version"], record["disclaimer"]], [VERSION, NOTICE], "record scope")
    data = record["payload"]
    keys(data, "recipe source initial v0 v3 v3_evidence screen_evidence signals problem_sha256")
    check(stamp(data) == record["payload_sha256"], "record fingerprint")
    book, context = reconstruct(data)
    evidence = data["screen_evidence"]
    v0, v3 = data["v0"], data["v3"]
    s = data["signals"]
    keys(s, "v3 screen")
    check(s["v3"] in ("complete", "timeout", "degraded"), "v3 signal")
    check(s["screen"] in ("screened", "searched", "disabled", "timeout"), "screen signal")
    proof = evidence["proof"]["method"]
    check((s["screen"] == "screened") == (proof == "screen"), "screen claim")
    duration = data["recipe"]["seconds"]
    if duration == 0:
        check(evidence["proposal"] is None and s["screen"] != "searched", "unrequested refinement")
        if proof != "screen":
            same(evidence["proof"], dict(method="price", floor=v0["score"], prices=v0["proof"]),
                 "a zero-second run cannot use a search witness or new prices")
    else:
        check(s["screen"] != "disabled", "inconsistent timer")
    screen = validate(book, v0, evidence, {}, allow_screen=True)
    methods, edits = {}, {}
    plans = dict(v0=v0, v3=v3, screen=v0 if evidence["proposal"] is None else evidence["proposal"])
    bounds = dict(v0=v0["ceiling"], v3=provenance(book, data), screen=screen["upper"])
    upper = min(bounds.values())
    for k in ORDER:
        line, edits[k] = compare_book(book, plans[k], v0, bounds[k])
        line["gap_to_shared_upper"] = upper - line["score"]
        methods[k] = line
    best = max(row["score"] for row in methods.values())
    check(upper >= best, "interval excludes a feasible schedule")
    exact = None
    if data["recipe"]["scenario"] == "exchange":
        exact = enumerate_exchange(book)
        check(best <= exact <= upper, "wrong interval for enumerated case")
        basis = "enumeration"
    elif upper >= min(bounds["screen"], v0["ceiling"], v3["ceiling"]):
        # A tighter independently proved certificate also validates a looser inequality.
        basis = "screen" if upper == bounds["screen"] else "public"
    else:
        check(exclude_increment(book, v3, upper), "a better feasible schedule exceeds v3 bound")
        basis = "integer-DP"
    winners = [k for k in ORDER if plans[k]["score"] == best]
    chosen = winners[0]
    decision = dict(score=best, upper=upper, method=chosen, affected=len(edits[chosen]), tied=winners,
                    gap=upper-best, bound_sources=[k for k in ORDER if bounds[k] == upper],
                    improvement=best-v0["score"], edits=edits[chosen])
    degraded = s["v3"] == "degraded" or bool(data["v3_evidence"]["portfolio"]["errors"])
    code = 7 if "timeout" in s.values() else 3 if best != upper or degraded else 0
    summary = dict(version=VERSION, disclaimer=NOTICE, unit=UNIT, recipe=data["recipe"], context=context,
                   problem_sha256=stamp(book.p), signals=s, exit_code=code, degraded=degraded,
                   decision=decision, methods=methods)
    same(summary, record["summary"], "public decision or ledger differs")
    return dict(problem_sha256=stamp(book.p), recipe=data["recipe"], method=chosen, affected=len(edits[chosen]),
                estimated_gain=best-v0["score"], score=best, upper=upper, gap=upper-best,
                proof=proof, checked_by=basis, enumerated=exact, code=code,
                old_customers=len(book.history), changes=methods[chosen]["changes"],
                penalty=methods[chosen]["penalty"], summary_sha256=stamp(summary))
