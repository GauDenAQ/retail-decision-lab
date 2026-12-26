"""Independent verification from the persisted ledger. No model imports."""

from math import floor, fsum, isclose, isfinite


def close(x, y):
    return isfinite(x) and isclose(x, y, rel_tol=1e-10, abs_tol=1e-8)


def check(data, decision, cfg):
    errors = []
    try:
        seen = set()
        cap = []
        el = []
        values = []
        reviews = 0
        by_region = {j: [] for j in range(4)}
        full = "profiles" in data
        if full:
            n = len(data["profiles"])

            def p(k, default):
                return cfg.get(k, default)

            kmax = n * p("capital_each", 55)
            if not (
                close(data["capital_cap"], kmax)
                and close(data["region_cap"], kmax * p("region_share", 31) / 100)
                and close(data["loss_cap"], n * p("loss_each", 5))
                and data["reviews"] == int(n * p("review_pct", 2) / 100)
            ):
                errors.append("changed hard limits")
        for row in decision["rows"]:
            i, j = row["id"], row["offer"]
            if type(i) != int or type(j) != int or min(i, j) < 0 or i in seen:
                return ["duplicate or invalid id"]
            seen.add(i)
            o = data["offers"][j]
            a = o["action"]
            if i != o["id"] or a not in ("low", "high", "review"):
                return ["not a valid proposal"]
            k, l, v = o["capital"], o["loss"], o["net"]
            if not all(isfinite(z) for z in (k, l, v)) or min(k, l) < 0:
                return ["invalid amounts"]
            if full:
                h = data["profiles"][i]
                old, inc, spend, risk, act = (
                    h[s] for s in ("old", "income", "spend", "risk", "activity")
                )
                if (
                    not h["eligible"]
                    or old <= 0
                    or inc - spend < p("min_surplus", 2200)
                    or risk > p("max_pd", 0.066)
                    or h["region"] != o["region"]
                ):
                    errors.append("eligibility")
                if a == "review":
                    if (
                        o["limit"] != old
                        or k
                        or l
                        or not close(v, 6 + 270 * risk + 5 * (1 - act) - p("review_cost", 12))
                    ):
                        errors.append("review cash flow")
                else:
                    b = p(a, 0.2 if a == "low" else 0.55)
                    delta = o["limit"] - old
                    if (
                        delta <= 0
                        or delta > 1.5 * (inc - spend)
                        or o["limit"] > inc * p("max_ratio", 2.6)
                        or delta != 100 * floor(old * b / 100)
                    ):
                        errors.append("affordability")
                    u = min(0.96, 0.17 + 0.59 * act + 0.1 * b)
                    q = 0.27 + 0.37 * spend / inc
                    drawn = delta * u * q
                    ead = delta * p("conversion", 0.31) + drawn * (1 - p("conversion", 0.31))
                    pd = min(1, risk * (1 + 0.9 * b) * p("pd_bias", 1))
                    lgd = min(1, p("lgd", 0.46) + 0.07 * b)
                    net = (
                        drawn * p("margin", 0.083)
                        - k * p("cost_equity", 0.10)
                        - p("processing", 9)
                        - l
                    )
                    if not (
                        close(k, ead * p("capital_rate", 0.12))
                        and close(l, ead * pd * lgd)
                        and close(v, net)
                        and all(
                            close(o[key], z)
                            for key, z in dict(
                                u=u, q=q, drawn=drawn, ead=ead, pd=pd, lgd=lgd
                            ).items()
                        )
                    ):
                        errors.append("credit arithmetic")
            reviews += a == "review"
            cap.append(k)
            el.append(l)
            values.append(v)
            by_region[o["region"]].append(k)
        if (
            reviews > data["reviews"]
            or fsum(cap) > data["capital_cap"] + 1e-9
            or fsum(el) > data["loss_cap"] + 1e-9
        ):
            errors.append("portfolio limits")
        if any(fsum(b) > data["region_cap"] + 1e-9 for b in by_region.values()):
            errors.append("region")
        if not close(decision["objective"], fsum(values)):
            errors.append("wrong objective")
        if decision["status"] not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("status")
    except (IndexError, KeyError, ValueError, TypeError, ArithmeticError):
        errors.append("invalid evidence format")
    return errors
