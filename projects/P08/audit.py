"""Fractional worst-tail average, independent of the LP epigraph."""

from math import fsum, isclose, isfinite


def check(data, decision, cfg):
    errors = []
    try:
        c = data["settings"]
        m = len(data["keys"])
        if len(decision["rows"]) != m or any(
            type(r["asset"]) != int or r["asset"] != j for j, r in enumerate(decision["rows"])
        ):
            return ["asset index"]
        w = [r["weight"] for r in decision["rows"]]
        if (
            any(not isfinite(v) or v < -1e-9 or v > c["cell_max"] + 1e-8 for v in w)
            or abs(fsum(w) - 1) > 1e-8
        ):
            errors.append("weights")
        if any(c.get(k) != v for k, v in cfg.items()):
            errors.append("config")
        for axis, limit in ((0, "product_max"), (2, "region_max")):
            for group in set(k[axis] for k in data["keys"]):
                if fsum(v for v, k in zip(w, data["keys"]) if k[axis] == group) > c[limit] + 1e-8:
                    errors.append(limit)
        if fsum(v for v, k in zip(w, data["keys"]) if k[1] == 0) < c["min_short"] - 1e-8:
            errors.append("liquidity")
        losses = sorted(
            [fsum(v * a for v, a in zip(w, s, strict=True)) for s in data["loss"]], reverse=True
        )
        if max(losses) > c["loss_limit"] + 1e-8:
            errors.append("loss scenario")
        q = len(losses) * (1 - c["alpha"])
        h = int(q)
        risk = (fsum(losses[:h]) + (q - h) * losses[h]) / q
        gross = fsum(v * a for v, a in zip(w, data["pre"], strict=True))
        fee = c["fee"] * 0.005 * fsum(abs(v - z) for v, z in zip(w, data["old"], strict=True))
        net = c["fund"] * (gross - fee - fsum(losses) / len(losses) - c["penalty"] * risk)
        if not isclose(net, decision["objective"], rel_tol=1e-9, abs_tol=1e-7):
            errors.append("net")
        if decision["status"] not in {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}:
            errors.append("status")
    except (IndexError, KeyError, ArithmeticError, TypeError, ValueError):
        errors.append("invalid data")
    return errors
