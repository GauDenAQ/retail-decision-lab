"""Check disclosed aggregate arithmetic. Never regenerate clients or claim full review."""
from math import fsum

from quality.scale_trial_review import need, cap, S
from quality.scale_trial_review.audit import METHODS, PRICES, delta, interval, mult, settings
from quality.scale_trial_review.common import same, hexid
from quality.scale_trial_review.ledger import number
from quality.scale_trial_review.policy import quantize


def uint(n):
    return type(n) is int and n >= 0


def pick_count(picks, edges, width):
    need(type(picks) is list and len(picks) <= width
         and all(uint(x) and x < edges for x in picks)
         and picks == sorted(set(picks)), "chỉ số phương án")
    return len(picks)


def diagnostic(report, edges):
    q, n = report["raw_prices"], report["variables"]
    code, nit = report["search_code"], report["iterations"]
    quantize(q)
    need(uint(n) and n <= edges and uint(nit) and nit <= 25
         and hexid(report["response_sha256"]), "thông tin tìm giá")
    if n:
        need(uint(code) and code <= 2, "trạng thái tìm giá")
    else:
        same([q, code, nit], [[0.]*4, None, 0], "giá rỗng")
    same(report, dict(raw_prices=q, status="FEASIBLE" if n else "OPTIMAL",
                      method="dual_repair" if n else "empty", variables=n,
                      eligible_positive=n, response_sha256=report["response_sha256"],
                      search_code=code, iterations=nit), "mô tả tìm giá")
    return code


def lp_info(proof, groups, caps, prefix):
    # settings() has already checked the restricted dual, prices and rounded targets.
    unit = [1, 1, 1, 1000]
    used = [0.]*4
    primal, dual, worst = [], [], [0.]*4
    minimum = [float("inf")]*4
    for i, (rows, weights, price) in enumerate(zip(groups, proof["mix"], proof["prices"], strict=True)):
        step = delta(caps[i], caps[i-1] if i else [0]*4)
        def cost(a):
            return fsum(x*p/u for x, p, u in zip(a, price, unit))
        dual.append(cost(step) + max(gain-cost(row) for row, gain in rows))
        primal.extend(w*row[1] for row, w in zip(rows, weights))
        for j in range(4):
            used[j] += fsum(w*row[0][j] for row, w in zip(rows, weights))
            margin = caps[i][j]-used[j]
            minimum[j] = min(minimum[j], margin)
            if prefix or i == len(caps)-1:
                worst[j] = max(worst[j], -margin)
    return dict(variables=proof["variables"], iterations=proof["iterations"],
                positive_weights=sum(w > 0 for ws in proof["mix"] for w in ws),
                min_signed_prefix_margin=minimum, max_constrained_excess=worst,
                restricted_primal_k=fsum(primal),
                restricted_dual_minus_primal_k=fsum(dual)-fsum(primal))


def arithmetic(get, cfg, metrics):
    width = cfg["block"]
    count = cfg["n"]//width
    caps = [cap(i*width) for i in range(1, count+1)]
    groups = []
    # Cache columns, diagnostics and pick counts only. The offer list stays out of memory.
    first = []
    for i in range(count):
        a = get(i+1)
        need(set(a) == set("start size edges fingerprint picks objective_k used columns solver raw".split())
             and hexid(a["fingerprint"]) and uint(a["edges"]) and number(a["objective_k"]), "lượt một")
        same([a["start"], a["size"], a["solver"]["raw_prices"]], [i*width, width, a["raw"]], "đầu khối")
        groups.append(a["columns"])
        a["contacts"] = pick_count(a.pop("picks"), a["edges"], width)
        first.append(a)
    prices = get(count+1)
    _, config = settings(lambda j: prices if j == count+1 else first[j-1], count, caps)
    lp = {k: lp_info(proof, groups, caps, k == "P") for k, proof in prices["proof"].items()}
    books = {k: dict(used=[0]*4, contacts=0, ticks=0, prefix_ok=True) for k in METHODS}
    codes = {k: [0]*4 for k in METHODS}
    stopped = []
    upper_ticks = dict.fromkeys(PRICES, 0)
    margins = {k: caps[-1][:] for k in METHODS}
    overages = dict.fromkeys(METHODS, 0)
    steps = []
    prior_gap_diff = 0
    for i, (a, setup, limits) in enumerate(zip(first, config, caps)):
        b = get(count+2+i)
        need(set(b) == set("start size edges picks terms total_ticks schedules old_terms_k solver".split())
             and set(b["solver"]) == set(b["picks"]) == {"pooled", "free"} and set(b["schedules"]) == set(METHODS)
             and set(b["terms"]) == set(PRICES) and number(b["old_terms_k"]), "lượt hai")
        same([b[k] for k in ("start","size","edges")], [a[k] for k in ("start","size","edges")], "khối")
        step = delta(limits, caps[i-1] if i else [0]*4)
        for k, q in setup["prices"].items():
            need(uint(b["terms"][k]), "phần dư giá")
            upper_ticks[k] += b["terms"][k] + mult(q, step)
        same(b["total_ticks"], upper_ticks, "cận nguyên tiền tố")
        for k in METHODS:
            old, row = books[k], b["schedules"][k]
            count_now = a["contacts"] if k == "v0" else pick_count(b["picks"][k], a["edges"], width)
            diag = a["solver"] if k == "v0" else b["solver"][k]
            code = diagnostic(diag, a["edges"])
            codes[k][3 if code is None else code] += 1
            if code in (1, 2):
                stopped.append([i+1, k, code, diag["iterations"]])
            if k == "v0":
                same(row["used"], a["used"], "sổ v0")
            ticks, used = row["ticks"], row["used"]
            targets = setup["targets"][k]
            need(type(used) is list and len(used) == 4 and all(map(uint, used))
                 and uint(ticks) and ticks >= old["ticks"]
                 and min(delta(targets, used)) >= 0, "đích hoặc lợi ích")
            charge = delta(used, old["used"])
            need(min(charge) >= 0 and sum(charge[:3]) == count_now and charge[3] % 50 == 0
                 and 50*count_now <= charge[3] <= 10**6*count_now, "kế toán tài nguyên")
            if i:
                need(min(delta(targets, config[i-1]["targets"][k])) >= 0, "đích giảm")
            margin = delta(limits, used)
            margins[k] = [min(x,y) for x,y in zip(margins[k], margin)]
            overages[k] += int(min(margin) < 0)
            prefix_ok = overages[k] == 0
            need(k == "free" or prefix_ok, "vượt tiền tố bắt buộc")
            if prefix_ok:
                need(ticks <= min(upper_ticks.values()), "mâu thuẫn cận tiền tố")
            if min(margin) >= 0:
                need(ticks <= min(upper_ticks["shared"], upper_ticks["v0"]), "mâu thuẫn cận cuối")
            same(row, dict(ticks=ticks, lower_vnd=ticks//S, contacts=old["contacts"]+count_now,
                           used=used, prefix_ok=prefix_ok), "sổ cộng dồn")
            books[k] = row
        g0 = -(-upper_ticks["v0"]//S) - books["v0"]["lower_vnd"]
        g1 = -(-upper_ticks["nested"]//S) - books["pooled"]["lower_vnd"]
        steps.append(g0 - g1 - prior_gap_diff)
        prior_gap_diff = g0 - g1
    upper = {k: -(-v//S) for k,v in upper_ticks.items()}
    lower = {k: v["lower_vnd"] for k,v in books.items()}
    P, F = interval(books, upper, True), interval(books, upper, False)
    same(get(2*count+2), dict(schedules=books, bounds=upper, prefix=P, final=F, status="FEASIBLE"), "tổng sổ")
    hit = g0 > 0 and 5*g1 <= 4*g0 and lower["pooled"] >= lower["v0"]
    same(metrics, dict(g0=g0, g1=g1, hit=hit, edges=sum(row["edges"] for row in first),
                       upper=upper, lower=lower, prefix=P, final=F, search_codes=codes, stopped=stopped,
                       relative={k: r["gap_vnd"]/r["lower_vnd"] if r["lower_vnd"] else None
                                 for k, r in (("prefix",P), ("final",F))},
                       tighten=[upper["v0"]-upper[k] for k in ("nested","shared")],
                       gain=[lower[k]-lower["v0"] for k in ("pooled","free")], free_blocks=overages["free"],
                       free_max=[max(0,-v) for v in margins["free"]],
                       slack={k: delta(caps[-1], v["used"]) for k, v in books.items()},
                       loss=[max(0,F["lower_vnd"]-P["upper_vnd"]), F["upper_vnd"]-P["lower_vnd"]]),
         "chỉ tiêu DONE")
    return dict(metrics=metrics, lp=lp, blocks=count, min_signed_prefix_margin=margins,
                over_prefix_blocks=overages, required_limit_violations=0,
                gain_pooled_vnd=lower["pooled"]-lower["v0"], gap_saved_vnd=g0-g1,
                gap_saved_fraction=(g0-g1)/g0 if g0 else None,
                gap_saved_vnd_per_block=(g0-g1)/count, gap_saved_vnd_steps=steps)
