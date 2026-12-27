"""Rescore the bundled schedules and test whether one more đồng is possible."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json

from .measure import NOTICE, ROOT, UNIT, read, require

SCALE = 10**6


def sha(record):
    raw = json.dumps(record, separators=(",", ":"), ensure_ascii=False, sort_keys=True, allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def scenario(raw):
    problem = deepcopy(raw["source"])
    config = raw["recipe"]

    def choose(tag, n, count):
        def rank(i):
            return sha256(f"redispatch/{tag}/{config['seed']}/{i}".encode("ascii")).digest()

        return sorted(sorted(range(n), key=rank)[:count])

    require(not problem["prior"] and not problem["blocked"] and problem["penalties"] == [600, 200, 50],
            "Sai lịch ban đầu")
    if raw["initial"] is not None:
        plan = raw["initial"]
        require(score(problem, plan["rows"])["score"] == plan["score"], "Sai điểm lịch đầu kỳ")
        problem["prior"] = plan["rows"]
        problem["budget"] = problem["budget"] * 80 // 100
        problem["blocked"] = choose("withdraw", problem["n"], problem["n"] * 6 // 100)
        absent, = choose("staff", len(problem["staff"]), 1)
        problem["staff"][absent]["minutes"] = 0
    require(sha(problem) == raw["problem_sha256"], "Dấu đề sau biến động")
    return problem


def limits(p):
    return (p["budget"], *p["capacity"], *(person["minutes"] for person in p["staff"]))


def eligible(offer, person):
    return offer["region"] == person["region"] and offer["product"] in person["skills"]


def score(p, rows):
    hard = limits(p)
    used = [0] * len(hard)
    old = {p["offers"][j]["client"]: (j, w) for j, w in p["prior"]}
    blocked, new, gross = set(p["blocked"]), {}, 0
    for index, worker in rows:
        require(type(index) is int and 0 <= index < len(p["offers"]), "Mã đề xuất")
        offer = p["offers"][index]
        i, c = offer["client"], offer["channel"]
        require(i not in new and i not in blocked, "Trùng hoặc bị chặn")
        require(offer["minutes"] == ((12, 16, 20)[offer["product"]] if not c else 0), "Phút")
        if c == 0:
            require(type(worker) is int and 0 <= worker < len(p["staff"]) and
                    eligible(offer, p["staff"][worker]), "Nhân viên")
            used[4+worker] += offer["minutes"]
        else:
            require(worker is None, "Gán người cho kênh số")
        used[0] += offer["reserve"]
        used[1+c] += 1
        gross += offer["gain"]
        new[i] = (index, worker)
    require(all(a <= b for a, b in zip(used, hard)), "Vượt hạn mức")
    counts = dict.fromkeys(("added", "kept", "withdrawn", "dropped", "changed", "moved"), 0)
    for i in set(new) | set(old):
        if i not in old:
            event = "added"
        elif i in blocked:
            event = "withdrawn"
        elif i not in new:
            event = "dropped"
        elif old[i][0] != new[i][0]:
            event = "changed"
        else:
            event = "kept" if old[i] == new[i] else "moved"
        counts[event] += 1
    penalty = counts["dropped"]*600 + counts["changed"]*200 + counts["moved"]*50
    return dict(contacts=len(new), changes=counts, gross=gross, penalty=penalty, score=gross-penalty,
                reserve=used[0], usage=used[1:4], worker_minutes=used[4:], minutes=sum(used[4:]))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def projected(p, proof):
    """Construct a relaxation. Remove every resource dimension with zero price."""
    hard = limits(p)
    prices = (proof["budget"], *proof["capacity"], *proof["staff"])
    require(len(prices) == len(hard) and min(prices) >= 0, "Giá âm hoặc thiếu")
    active = [i for i, v in enumerate(prices) if v]
    rates = tuple(prices[i] for i in active)
    cap = tuple(hard[i] for i in active)
    root = dot(rates, cap)
    prior = {p["offers"][j]["client"]: (j, w) for j, w in p["prior"]}
    zero = (0,) * len(active)
    blocked = set(p["blocked"])
    menus = {i: {zero: -600*SCALE if i in prior else 0} for i in range(p["n"]) if i not in blocked}
    for j, o in enumerate(p["offers"]):
        i = o["client"]
        if i not in menus:
            continue
        workers = [None] if o["channel"] else [
            w for w, s in enumerate(p["staff"]) if eligible(o, s) and s["minutes"] >= o["minutes"]]
        for w in workers:
            cost = 0
            if i in prior and (j, w) != prior[i]:
                cost = 50 if j == prior[i][0] else 200
            use = {0: o["reserve"], 1 + o["channel"]: 1}
            if w is not None:
                use[4 + w] = o["minutes"]
            key = tuple(use.get(k, 0) for k in active)
            paid = (o["gain"] - cost)*SCALE - dot(rates, key)
            if key not in menus[i] or paid > menus[i][key]:
                menus[i][key] = paid
    groups = []
    for menu in menus.values():
        best = max(menu.values())
        root += best
        groups.append([(best-paid, key) for key, paid in menu.items()])
    return root, rates, cap, groups


def exclude(p, proof, target):
    """Exclude all plans scoring at least target by an integer resource-loss bound."""
    root, rates, cap, groups = projected(p, proof)
    slack = root - SCALE*target
    if slack < 0:
        return dict(excluded=True, upper=root//SCALE, peak=1, dimensions=len(cap))
    groups = [[(loss, use) for loss, use in group if loss <= slack] for group in groups]
    # Project out fixed choices and visit menus with rare dimensions first.
    fixed = [g[0][1] for g in groups if len(g) == 1]
    start = tuple(map(sum, zip(*fixed))) if fixed else (0,)*len(cap)
    menus = [g for g in groups if len(g) > 1]
    maxima = [tuple(map(max, zip(*(v for _, v in menu)))) for menu in menus]
    frequency = [sum(x > 0 for x in col) for col in zip(*maxima)]
    order = sorted(range(len(menus)), key=lambda i: (
        min((n for n, x in zip(frequency, maxima[i]) if x), default=len(menus)),
        -sorted(loss for loss, _ in menus[i])[1]))
    remaining = list(map(sum, zip(*maxima))) if menus else [0]*len(cap)
    frontier = {start: 0}
    peak = 1
    for i in order:
        following = {}
        remaining = [a - b for a, b in zip(remaining, maxima[i])]
        for prior, spent in frontier.items():
            for loss, use in menus[i]:
                spent2 = spent + loss
                if spent2 > slack:
                    continue
                state = tuple(a+b for a, b in zip(prior, use))
                if any(a>b for a, b in zip(state, cap)):
                    continue
                forced = sum((b-a-r)*q for a, b, r, q in zip(state, cap, remaining, rates) if a+r < b)
                if spent2 + forced <= slack and spent2 < following.get(state, slack+1):
                    following[state] = spent2
        frontier = following
        peak = max(peak, len(frontier))
        require(peak <= 180_000, "Quá nhiều trạng thái, chưa kết luận")
        if not frontier:
            break
    possible = any(all(a <= b for a, b in zip(state, cap)) and
                   cost + dot(cap, rates) - dot(state, rates) <= slack for state, cost in frontier.items())
    return dict(excluded=not possible, upper=root//SCALE, peak=peak, dimensions=len(cap))


def exchange_cases(p):
    offers = p["offers"]
    sms = [o for o in offers if o["channel"] == 1]
    require(len(sms) == 999 and len({o["client"] for o in offers}) == 1000 and not p["prior"] and
            min(o["reserve"] for o in sms)*3 > p["budget"] and offers[999]["channel"] == 0 and
            offers[999]["reserve"] == 0 and offers[999]["minutes"] == 12 and offers[999]["gain"] == 1,
            "Cấu trúc đổi một lấy hai")
    require(sms[998]["reserve"] == min(o["reserve"] for o in sms) and
            p["capacity"] == [1, 999, 0] and p["budget"] == 101_000_000, "Hạn mức exchange")
    cash = p["budget"] * 99 // 100
    best_one = max(o["gain"] for o in sms if o["reserve"] <= cash)
    require(best_one == sms[0]["gain"] and max(o["gain"] for o in sms) == best_one, "Tin A")
    pair_value = 0
    best_indices = ()
    minimum = 2*p["budget"]
    for i, j in combinations(range(len(sms)), 2):
        cost = sms[i]["reserve"] + sms[j]["reserve"]
        minimum = min(minimum, cost)
        gain = sms[i]["gain"] + sms[j]["gain"]
        if cost <= p["budget"] and gain > pair_value:
            pair_value, best_indices = gain, (i, j)
    require(best_indices == (1, 998) and minimum == p["budget"] > cash and
            [i*99//100 for i in p["capacity"]] == [0, 989, 0], "Tin B, C hoặc cách làm tròn")
    return dict(scores=[pair_value+1, best_one+1, pair_value], budget99=cash, short=minimum-cash,
                offers=[(offers[i]["reserve"], offers[i]["gain"]) for i in (0, 1, 998, 999)])


def inspect_examples(paired, root=ROOT):
    evidence = read("quality/scheduling_cli_review/evidence.json", root)
    require(evidence["unit"] == UNIT and evidence["disclaimer"] == NOTICE, "Đơn vị chứng cứ")
    generated = evidence["generated"]
    examples = {}
    batch_ids = {r["problem_sha256"] for r in paired.values()}
    for name, seed, n, seconds in (("exchange", 13601, 1000, 5), ("combined", 13601, 80, 5),
                                   ("open", 13603, 1000, 0)):
        folder = "scheduling_app/examples/" + name + "/"
        bundle = read(folder+"result.json", root)
        raw = bundle["payload"]
        p = scenario(raw)
        pub = bundle["summary"]
        ref = evidence["examples"][name]
        require(sha(raw) == bundle["payload_sha256"] and pub == read(folder+"summary.json", root) and
                sha(pub) == ref["summary_sha256"] and pub["disclaimer"] == bundle["disclaimer"] == NOTICE and
                pub["unit"] == UNIT, f"Định danh ví dụ {name}")
        require(pub["problem_sha256"] == ref["problem_sha256"] == sha(p) and
                ref["problem_sha256"] not in batch_ids, f"Đề {name}")
        config = dict(seed=seed, profile="smoke" if n == 80 else "small", capacity_pct=100,
                      budget_pct=100 if name == "exchange" else 80, seconds=seconds,
                      scenario="exchange" if name == "exchange" else "combined")
        require(ref["recipe"] == raw["recipe"] == pub["recipe"] == config, f"Cấu hình {name}")
        ctx = pub["context"]
        require(p["n"] == n == ctx["n"] and ctx["blocked"] == len(p["blocked"]) and
                ctx["prior_contacts"] == len(p["prior"]) and ctx["budget"] == p["budget"] and
                ctx["absent"] == [i for i, worker in enumerate(p["staff"]) if worker["minutes"] == 0],
                f"Biến động {name}")
        plans = dict(v0=raw["v0"], v3=raw["v3"], screen=raw["screen_evidence"]["proposal"] or raw["v0"])
        for method, plan in plans.items():
            fields = score(p, plan["rows"])
            report = pub["methods"][method]
            require(all(report[k] == v for k, v in fields.items()) and fields["score"] == plan["score"],
                    f"Phí hoặc điểm {name} {method}")
            require(projected(p, plan["proof"])[0]//SCALE == plan["ceiling"] == report["price_upper"],
                    f"Cận giá {name} {method}")
        best = max(plan["score"] for plan in plans.values())
        tied = [k for k, v in plans.items() if v["score"] == best]
        decision = pub["decision"]
        upper = min(m["upper"] for m in pub["methods"].values())
        require(tied == decision["tied"] and tied[0] == decision["method"] == ref["method"] and
                best == decision["score"] == ref["score"] == ref["posthoc"]["direct_optimum"] and
                upper == decision["upper"] == ref["upper"] and
                upper-best == decision["gap"] == ref["gap"] and
                pub["exit_code"] == ref["code"] == (3 if best < upper else 0), f"Quyết định {name}")
        cur = dict(score=best, upper=upper, code=ref["code"], context=ctx, v0=pub["methods"]["v0"])
        if name == "exchange":
            cur.update(exchange_cases(p))
            require(cur["scores"][:2] == [best, plans["v0"]["score"]] and
                    [x["client"] for x in decision["edits"]] == [0, 1, 998], "Kiểm bằng từng cặp")
        else:
            cur["proof"] = exclude(p, plans["v0"]["proof"], best+1)
            require(cur["proof"]["excluded"], f"Chưa bác được phương án tăng điểm ở {name}")
            if name == "combined":
                zero = dict(p, budget=0)
                require(all(o["reserve"] > 0 for o in p["offers"]) and
                        sha(zero) == generated["zero_cash"]["problem_sha256"] and
                        score(zero, [])["score"] == generated["zero_cash"]["score"] == -9000, "Quỹ bằng 0")
            else:
                cur["posthoc"] = ref["posthoc"]
                closed = generated["closed"]
                require(all(ref[k] == closed[k] for k in ("problem_sha256", "score", "method", "changes",
                                                          "penalty", "old_customers", "affected")) and
                        closed["recipe"] == dict(config, seconds=5) and closed["code"] == closed["gap"] == 0 and
                        closed["proof"] == "tree" and closed["upper"] == best, "Hạt 13603, hạn 5 giây")
                cur["closed"] = closed
        examples[name] = cur

    hand = read("research/certificate_engine/example/problem.json", root)
    witness = score(hand, [[1, None], [2, 0]])
    for rate, expected in ((0, 9800), (1900, 7900)):
        proof = dict(budget=0, capacity=[rate*SCALE, 0, 0], staff=[0])
        require(projected(hand, proof)[0] == expected*SCALE, "Cận tính tay")
    require(witness["score"] == 7900 and witness["reserve"] == 3700, "Ví dụ tính tay")
    return examples
