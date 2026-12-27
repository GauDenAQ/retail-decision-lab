"""Ledger arithmetic. The bundle has edge indices, not the offer matrix."""
from math import comb
from . import SCALE, WIDTH, METHODS, PRICES
from .proof import (cap, delta, digest, dot, hexid, match, natural, number, quantize,
                    require, resources, verify_all, verify_columns)


def primary(rows):
    require(len(rows) == 30, "not 30 primary draws")
    hits = sum(row["hit"] for row in rows)
    n = 2**62
    numerator = sum(comb(n//2, j)*comb(n//2, 30-j) for j in range(hits, 31))
    denominator = comb(n, 30)
    return dict(hits=hits, zero=sum(row["g0"] == 0 for row in rows),
                numerator=str(numerator), denominator=str(denominator),
                p_value=numerator/denominator, confirmed=hits >= 20 and 20*numerator <= denominator)


def gaps(upper, lower):
    g0 = upper["v0"] - lower["v0"]
    g1 = upper["nested"] - lower["pooled"]
    require(min(g0, g1) >= 0, "negative gap")
    return g0, g1, g0 > 0 and 5*g1 <= 4*g0 and lower["pooled"] >= lower["v0"]


def check_picks(picks, edges):
    require(type(picks) is list and len(picks) <= WIDTH and
            all(natural(x) and x < edges for x in picks) and len(set(picks)) == len(picks),
            "index absent or duplicated")
    return len(picks)


def diagnostic(info, pick_count, edges):
    quantize(info["raw_prices"])
    eligible = info["eligible_positive"]
    require(natural(eligible) and pick_count <= eligible <= edges and bool(pick_count) == bool(eligible)
            and natural(info["iterations"]) and info["iterations"] <= 25
            and hexid(info["response_sha256"]), "local diagnostic")
    require(eligible > 0 and info["status"] == "FEASIBLE" and info["method"] == "dual_repair"
            and natural(info["variables"]) and info["variables"] == eligible, "local status")
    code = info["search_code"]
    require(natural(code) and code <= 2, "local search code")
    return code


def advance(before, row, goal, end, count):
    used, ticks = row["used"], row["ticks"]
    require(resources(used) and min(delta(goal, used)) >= 0 and natural(ticks),
            "target or integral ledger")
    consumption = delta(used, before["used"])
    require(min(consumption) >= 0 and sum(consumption[:3]) == count and
            consumption[3] <= count*10**6, "resource increments")
    change = ticks - before["ticks"]
    require(0 <= change <= count*10**13, "score range")
    excess = delta(used, cap(end))
    good = before["prefix_ok"] and max(excess) <= 0
    match(row, dict(used=used, contacts=sum(used[:3]), ticks=ticks,
                    lower_vnd=ticks//SCALE, prefix_ok=good), "ledger floor or sticky prefix")
    return consumption, change, excess


def certificate(books, total, prefix):
    # Bound applies to its own feasible set. A feasible free schedule MAY enter prefix.
    choices = [name for name in METHODS if not prefix or books[name]["prefix_ok"]]
    winner = max(choices, key=lambda k: books[k]["ticks"])
    lower = books[winner]["ticks"]
    upper = min(total[k] for k in (PRICES if prefix else ("shared", "v0")))
    require(upper >= lower, "upper below lower at tick precision")
    u, l = -(-upper//SCALE), lower//SCALE
    return dict(winner=winner, upper_vnd=u, lower_vnd=l, gap_vnd=u-l)


def tally(first, pricing, get_second, summary):
    """No use of recorded metrics. first contains small projections of first-pass blocks."""
    blocks = len(first)
    groups = [row["columns"] for row in first]
    lp = verify_all(first[0]["raw"], groups, pricing)
    config = pricing["settings"]
    ledger = {m: dict(used=cap(0), ticks=0, prefix_ok=True) for m in METHODS}
    deficits = dict.fromkeys(METHODS, 0)
    margins = {m: cap(blocks) for m in METHODS}
    counts = {m: [0]*4 for m in METHODS}
    stopped, steps, details = [], [], []
    cumulative = dict.fromkeys(PRICES, 0)
    telescoped = dict.fromkeys(PRICES, 0)
    extras = [0]*4
    prior_delta = 0
    for i, a in enumerate(first, 1):
        b = get_second(i)
        match([b["size"], b["start"], b["edges"]], [WIDTH, (i-1)*WIDTH, a["edges"]],
              "second coordinates")
        require(set(b["schedules"]) == set(METHODS) and set(b["solver"]) == set(b["picks"])
                == {"pooled", "free"} and set(b["terms"]) == set(PRICES), "methods")
        cfg = config[i-1]
        local = {}
        for name in METHODS:
            if name == "v0":
                n, info = a["n"], a["solver"]
                match(a["raw"], info["raw_prices"], "old raw")
            else:
                n, info = check_picks(b["picks"][name], b["edges"]), b["solver"][name]
            code = diagnostic(info, n, a["edges"])
            counts[name][code] += 1
            if code:
                stopped.append([i, name, code, info["iterations"]])
            book = b["schedules"][name]
            use, value, over = advance(ledger[name], book, cfg["targets"][name], i, n)
            if name == "v0":
                match(book["used"], a["used"], "old usage")
                # Earlier objective_k is a floating sum. Each selected item loses <1 tick.
                require(-100 <= a["objective_k"]*10**9 - value <= n+100, "old objective ticks")
                verify_columns(a["columns"], use, a["objective_k"])
            if name != "free":
                require(book["prefix_ok"], "required prefix violation")
            else:
                extras = [x + int(z > 0) for x, z in zip(extras, over)]
            margins[name] = [min(x, -z) for x, z in zip(margins[name], over)]
            deficits[name] += int(max(over) > 0)
            ledger[name] = book
            local[name] = use, value
        for p in PRICES:
            price = cfg["prices"][p]
            residual = b["terms"][p]
            require(natural(residual) and residual <= WIDTH*10**13, "residual")
            # The unknown full residual must dominate each incumbent/recorded LP column.
            for use, value in local.values():
                require(residual >= value - dot(price, use), "residual too small for schedule")
            for use, gain in a["columns"]:
                require(residual + dot(price, use) + 100 >= gain*10**9, "residual too small for column")
            if p == "v0":
                raw = b["old_terms_k"]
                require(number(raw) and -100 <= residual - raw*10**9 + WIDTH*(10**6+1)
                        and residual - raw*10**9 <= WIDTH+100, "old residual range")
            cumulative[p] += residual + dot(price, cap(1))
            next_price = config[i]["prices"][p] if i < blocks else cap(0)
            telescoped[p] += residual + dot(delta(price, next_price), cap(i))
        match(b["total_ticks"], cumulative, "block upper arithmetic")
        up = {k: -(-v//SCALE) for k, v in cumulative.items()}
        low = {m: ledger[m]["ticks"]//SCALE for m in METHODS}
        g0, g1, hit = gaps(up, low)
        steps.append(g0 - g1 - prior_delta)
        prior_delta = g0 - g1
        details.append(dict(block=i, free_cash_above_vnd=max(0, ledger["free"]["used"][3]-cap(i)[3]),
                            gap_change_vnd=steps[-1]))
    match(cumulative, telescoped, "telescoping dual")
    P = certificate(ledger, cumulative, True)
    F = certificate(ledger, cumulative, False)
    match(summary(), dict(schedules=ledger, bounds=up, prefix=P, final=F,
                          status="FEASIBLE"), "summary bounds")
    gain = low["pooled"] - low["v0"]
    require(sum(steps) == gain + up["v0"] - up["nested"], "gap decomposition")
    loss = [max(0, F["lower_vnd"]-P["upper_vnd"]), F["upper_vnd"]-P["lower_vnd"]]
    require(loss[0] <= loss[1], "inconsistent nesting")
    m = dict(edges=sum(a["edges"] for a in first), g0=g0, g1=g1, hit=hit, lower=low, upper=up,
             prefix=P, final=F, relative={key: val["gap_vnd"]/val["lower_vnd"]
                                        for key, val in (("prefix", P), ("final", F))},
             tighten=[up["v0"]-up["nested"], up["v0"]-up["shared"]],
             gain=[gain, low["free"]-low["v0"]], free_max=[max(0, -x) for x in margins["free"]],
             free_blocks=deficits["free"], search_codes=counts, stopped=stopped,
             slack={k: delta(cap(blocks), ledger[k]["used"]) for k in METHODS}, loss=loss)
    row = dict(metrics=m, blocks=blocks, min_signed_prefix_margin=margins, lp=lp,
               over_prefix_blocks=deficits, required_limit_violations=0,
               gain_pooled_vnd=gain, gap_saved_vnd=g0-g1, gap_saved_fraction=(g0-g1)/g0 if g0 else None,
               gap_saved_vnd_per_block=(g0-g1)/blocks, gap_saved_vnd_steps=steps)
    internal = dict(details=details, overshoots=extras, ticks={m: v["ticks"] for m, v in ledger.items()},
                    contacts={m: v["contacts"] for m, v in ledger.items()})
    return row, internal


def first_pass(row, i):
    match([row["size"], row["start"]], [WIDTH, i*WIDTH], "first coordinates")
    require(natural(row["edges"]) and row["edges"] <= WIDTH*50 and
            hexid(row["fingerprint"]), "edge count or digest")
    signature = digest(row)
    count = check_picks(row["picks"], row["edges"])
    return {**{k: row[k] for k in ("columns", "raw", "edges", "solver", "used", "objective_k")},
            "n": count, "signature": signature, "fingerprint": row["fingerprint"]}
