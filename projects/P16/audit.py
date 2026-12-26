"""Read the plan as a quarter-by-quarter ledger. No solver imports."""

import math


def check(d: dict, choice: dict, cfg: dict) -> list[str]:
    issues = []
    try:

        def natural(x):
            return type(x) is int and x >= 0

        def resource(row):
            return len(row) == 3 and all(natural(x) for x in row)

        caps = d["caps"]
        T = d["horizon"]
        if not natural(T) or T < len(caps) or not all(resource(cap) for cap in caps):
            return ["capacity or horizon"]
        pmap = {}
        for p in d["projects"]:
            i = p["id"]
            if not natural(i) or i in pmap or not natural(p["benefit"]):
                return ["project"]
            if not p["phases"] or not all(resource(a) for a in p["phases"]):
                return ["phase"]
            pmap[i] = p
        for i, p in pmap.items():
            dependencies = p["requires"]
            if len(set(dependencies)) != len(dependencies) or any(
                not natural(j) or j not in pmap or j >= i for j in dependencies
            ):
                return ["dependency order"]
        spending = [[0, 0, 0] for _ in caps]
        start = {}
        contribution = 0
        for r in choice["rows"]:
            i = r["id"]
            q = r["start"]
            if not natural(i) or i not in pmap or i in start:
                return ["unknown or duplicate project"]
            if not natural(q) or q + len(pmap[i]["phases"]) > len(caps):
                return ["invalid quarter"]
            start[i] = q
            for k, requirements in enumerate(pmap[i]["phases"]):
                for j, x in enumerate(requirements):
                    spending[q + k][j] += x
                contribution -= requirements[0]
            for _ in range(q + len(pmap[i]["phases"]), T):
                contribution += pmap[i]["benefit"]
        for q, row in enumerate(spending):
            for j, used in enumerate(row):
                if used > caps[q][j]:
                    issues.append(f"Q{q + 1} resource {j}")
        for i, q in start.items():
            for j in pmap[i]["requires"]:
                if j not in start or start[j] + len(pmap[j]["phases"]) > q:
                    issues.append("unfinished prerequisite")
        obj = choice["objective"]
        if isinstance(obj, bool) or not math.isfinite(obj) or abs(obj - contribution) > 1e-7:
            issues.append("forecast")
        bound = choice.get("bound")
        if bound is not None and (not math.isfinite(bound) or bound + 1e-7 < contribution):
            issues.append("bound")
        if choice.get("status") == "OPTIMAL" and (
            bound is None or abs(bound - contribution) > 1e-6
        ):
            issues.append("uncertified")
    except (ValueError, KeyError, TypeError, IndexError, OverflowError):
        issues.append("schema")
    return issues
