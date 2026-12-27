"""Independent replay of an archived shift. Does not call a planner or the main scorer."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from math import isfinite

from . import market


def _need(test, why):
    if not test:
        raise ValueError(why)


def _same(left, right, why):
    _need(market.encode(left) == market.encode(right), why)


def _json(x):
    if type(x) is dict:
        for key, value in x.items():
            _need(type(key) is str, "Non-string key")
            _json(value)
    elif type(x) is list:
        for value in x:
            _json(value)
    else:
        _need(x is None or type(x) in (int, str) or type(x) is float and isfinite(x),
              "Invalid JSON atom or boolean in numeric record")


def _original(jobs, staff):
    """Rebuild P07.greedy directly from value per minute, not from solver output."""
    eligible = []
    for s, person in enumerate(staff):
        for q in jobs:
            if q["region"] == person["region"] and q["skill"] in person["skills"]:
                gain = q["value"] - (0 if q["previous"] in (None, s) else q["switch"])
                if gain > 0:
                    eligible.append((-Fraction(gain, q["minutes"]), -gain, q["id"], s))
    assigned = set()
    room = [360] * len(staff)
    routes = [[] for _ in staff]
    for _, _, i, j in sorted(eligible):
        if i not in assigned and room[j] >= jobs[i]["minutes"]:
            assigned.add(i)
            routes[j].append(i)
            room[j] -= jobs[i]["minutes"]
    return [sorted(line, key=lambda i: (jobs[i]["due"], i)) for line in routes]


def _inputs(rec):
    """The P07 market sampler is a shared dependency. Reconstruct subsequent events."""
    profile, scenario = rec["profile"], rec["scenario"]
    if profile == "gold":
        _need(rec["seed"] is None, "Unexpected seed for hand case")
        return market.golden(scenario)
    _need(scenario in market.SCENARIOS, "Unknown scenario")
    jobs, staff, draw, shocks = market.draw(rec["seed"], profile)
    prior = _original(jobs, staff)
    times = [q["minutes"] + draw[q["id"]] for q in jobs]
    seen = set()
    rows = []
    for j, line in enumerate(prior):
        t = 0
        for i in line:
            if t < 125:
                seen.add(i)
                rows.append([i, j, t, None if t + times[i] > 125 else t + times[i]])
                t += times[i]
    slow = scenario in ("slowdown", "cluster")
    if slow:
        for i in range(len(jobs)):
            if i not in seen:
                if scenario == "cluster":
                    times[i] = jobs[i]["minutes"] + shocks[jobs[i]["region"]]
                times[i] += 5
    p = dict(cut=125, horizon=360, extra=5 * slow, change_fee=6000, queue_fee=8000, late_pct=40,
             absent=[0, 1, 2, 3] if scenario == "absence" else [], prior=prior, jobs=jobs,
             staff=staff, locked=rows)
    return p, times


def _percentile(waits, percentage):
    if not waits:
        return 0.0
    at = Fraction((len(waits) - 1) * percentage, 100)
    left = int(at)
    right = left if left == at else left + 1
    return float(waits[left] + (at - left) * (waits[right] - waits[left]))


class Replay:
    def __init__(self, problem, elapsed):
        self.p, self.elapsed = problem, elapsed
        self.jobs, self.staff = problem["jobs"], problem["staff"]
        h, cut = problem["horizon"], problem["cut"]
        self.indices = range(len(self.staff))
        self.fixed = {i: (s, t, e) for i, s, t, e in problem["locked"]}
        self.ids = sorted(set(range(len(self.jobs))) - self.fixed.keys())
        self.period = [q["minutes"] + problem["extra"] for q in self.jobs]
        self.loss = [q["value"] * problem["late_pct"] // 100 for q in self.jobs]
        self.book = {}
        self.start = [{cut: Fraction(1)} for _ in self.staff]
        self.free = [cut for _ in self.staff]
        for s, line in enumerate(problem["prior"]):
            clock = eta = 0
            for i in line:
                q = self.jobs[i]
                self.book[i] = s, eta, eta + q["minutes"]
                eta += q["minutes"]
                if clock < cut:
                    done = clock + elapsed[i]
                    _same(self.fixed[i], (s, clock, done if done <= cut else None), "Locked job")
                    if done > cut:
                        outcomes = [clock + q["minutes"] + z for z in (-5, 0, 0, 0, 5)
                                    if clock + q["minutes"] + z > cut]
                        self.start[s] = {t: Fraction(outcomes.count(t), len(outcomes))
                                         for t in set(outcomes)}
                        self.free[s] = done
                    clock = done
            _need(eta <= h, "Overbooked published route")
        self.latest = [max(w) for w in self.start]
        self.room = [max(0, h - self.latest[j] - 5) if j not in problem["absent"] else 0
                     for j in self.indices]
        self.allowed = {}
        self.gains = {}
        self.empty = 0
        for i in self.ids:
            q = self.jobs[i]
            self.allowed[i] = [j for j, s in enumerate(self.staff) if j not in problem["absent"]
                               and s["region"] == q["region"] and q["skill"] in s["skills"]]
            old = None if i not in self.book else self.book[i][0]
            no_service = problem["queue_fee"] + (problem["change_fee"] if old is not None else 0)
            self.empty -= no_service
            for j in self.allowed[i]:
                if self.period[i] <= self.room[j]:
                    value = q["value"] + no_service
                    if old is not None and old != j:
                        value -= problem["change_fee"]
                    if q["previous"] is not None and q["previous"] != j:
                        value -= q["switch"]
                    self.gains[i, j] = value
        self.planned = {}

    def _one(self, j, route):
        # Cost of each decision under the independent duration law, via exact fractions.
        code = j, tuple(route)
        if code in self.planned:
            return self.planned[code]
        nominal, mean, finish = 0, Fraction(), self.latest[j]
        free = self.start[j]
        for i in route:
            p, d, g = self.period[i], self.jobs[i]["due"], self.gains[i, j]
            finish += p
            nominal += g if finish <= d else g - self.loss[i]
            after = Counter()
            served = Fraction()
            late = Fraction()
            for a, probability in free.items():
                if self.p["horizon"] - a < p + 5:
                    after[a] += probability
                else:
                    served += probability
                    for t, mass in ((a + p - 5, 1), (a + p, 3), (a + p + 5, 1)):
                        w = probability * mass / 5
                        after[t] += w
                        if t > d:
                            late += w
            mean += g * served - self.loss[i] * late
            free = after
        _need(sum(free.values()) == 1, "Lost probability mass")
        self.planned[code] = (nominal, mean)
        return nominal, mean

    def decision(self, d, ceiling):
        routes = d["routes"]
        _need(type(routes) is list and len(routes) == len(self.staff), "Wrong route count")
        nominal = self.empty
        mean = Fraction(self.empty)
        seen = set()
        for j, route in enumerate(routes):
            _need(type(route) is list, "Route type")
            for i in route:
                _need(type(i) is int and (i, j) in self.gains and i not in seen,
                      "Invalid assignment or modified locked work")
                seen.add(i)
            _need(sum(self.period[i] for i in route) <= self.room[j], "Capacity")
            a, b = self._one(j, route)
            nominal += a
            mean += b
        _need(nominal <= ceiling, "Claimed bound below a feasible schedule")
        wanted = dict(routes=routes, queue=sorted(set(self.ids) - seen), expected=round(mean),
                      nominal=nominal, ceiling=ceiling, gap=ceiling - nominal,
                      status="FEASIBLE" if nominal < ceiling else "BOUND_MET")
        _same(wanted, d, "Incorrect nominal or expected score, queue, gap or status")
        return mean

    def _profit(self, j, prices):
        """Alternative suffix recursion on remaining full capacity and earliest completion."""
        from functools import lru_cache

        line = sorted((i for i in self.ids if (i, j) in self.gains),
                      key=lambda i: (self.jobs[i]["due"], -i))

        @lru_cache(maxsize=None)
        def suffix(k, left, clock):
            if k == len(line):
                return 0
            i = line[k]
            value = suffix(k + 1, left, clock)
            room = left - self.period[i]
            if room >= 0:
                reward = self.gains[i, j] * 1000 - prices[i]
                value = max(value, reward - self.loss[i] * 1000 + suffix(k + 1, room, clock))
                due = clock + self.period[i]
                if due <= self.jobs[i]["due"]:
                    value = max(value, reward + suffix(k + 1, room, due))
            return value

        try:
            return suffix(0, self.room[j], self.latest[j])
        finally:
            suffix.cache_clear()

    def ceiling(self, proof):
        prices = proof["prices"]
        best = [0] * len(self.jobs)
        for (i, j), gain in self.gains.items():
            due = self.jobs[i]["due"]
            if self.period[i] > due - self.latest[j]:
                gain -= self.loss[i]
            best[i] = max(gain, best[i])
        _need(type(prices) is list and len(prices) == len(best)
              and all(type(v) is int and 0 <= v <= best[k] * 1000 for k, v in enumerate(prices)),
              "Unusable prices")
        staff = [self._profit(j, prices) for j in self.indices]
        cap = self.empty + min(sum(best), (sum(prices) + sum(staff)) // 1000)
        _same(dict(scale=1000, prices=prices, staff=staff, empty=self.empty,
                   independent=self.empty + sum(best), ceiling=cap), proof,
              "Incorrect integer pricing certificate")
        return cap

    def method(self, dec, supplied):
        """Reconstruct service from the actual availability, never from reported fees."""
        p, h = self.p, self.p["horizon"]
        plan = {}
        real = {}
        status = {}
        usage = [set() for _ in self.staff]
        for i, (j, a, d) in self.fixed.items():
            plan[i] = (j, a, d if d is not None else self.latest[j])
            real[i] = (j, a, a + self.elapsed[i])
            status[i] = "active" if d is None else "done"
        for j in self.indices:
            planned = self.latest[j]
            actual = self.free[j]
            for i in dec["routes"][j]:
                plan[i] = j, planned, planned + self.period[i]
                planned += self.period[i]
                if actual <= h - self.period[i] - 5:
                    real[i] = (j, actual, actual + self.elapsed[i])
                    actual += self.elapsed[i]
        rows, counts, waits = [], Counter(), []
        for i, q in enumerate(self.jobs):
            old, eta, etb = self.book.get(i, (None,) * 3)
            assigned, a, z = plan.get(i, (None,) * 3)
            person, start, end = real.get(i, (None,) * 3)
            phase = status.get(i, "pending")
            if i in self.fixed:
                why = status[i]
            elif i not in plan:
                if not self.allowed[i]:
                    why = "no_skill"
                elif max(self.room[k] for k in self.allowed[i]) < self.period[i]:
                    why = "no_room"
                else:
                    why = "deferred"
            elif i not in real:
                why = "guard"
                counts["guarded"] += 1
            elif i not in self.book:
                why = "new"
            elif old == person:
                why = "kept"
            elif old in p["absent"]:
                why = "absence"
            else:
                why = "transfer"
            gross = late = owner = notice = queue = 0
            if person is None:
                queue = p["queue_fee"]
                outcome = "queued"
                waits.append(h)
            else:
                _need(0 <= start < end <= h, "Work outside shift")
                _need(person not in p["absent"] or start < p["cut"], "Post-absence assignment")
                slot = set(range(start, end))
                _need(not slot.intersection(usage[person]), "Overlapping service")
                usage[person].update(slot)
                gross = q["value"]
                waits.append(start)
                outcome = "on_time"
                if q["due"] < end:
                    late = self.loss[i]
                    outcome = "late"
                if q["previous"] is not None and q["previous"] != person:
                    owner = q["switch"]
                    counts["switches"] += 1
            if old is not None and old != person:
                notice = p["change_fee"]
                counts["cancelled" if person is None else "moves"] += 1
            elif old is not None:
                counts["retained"] += 1
            elif person is not None:
                counts["added"] += 1
            counts[outcome] += 1
            net = gross - sum((late, owner, notice, queue))
            rows.append(dict(id=i, region=q["region"], skill=q["skill"], minutes=q["minutes"],
                             value=q["value"], due=q["due"], owner=q["previous"], booked=old,
                             appointment=eta, appointment_end=etb, phase=phase,
                             scheduled=assigned, start_planned=a, end_planned=z,
                             worker=person, start=start, end=end, reason=why, outcome=outcome,
                             wait=waits[-1], gross=gross, late_fee=late, owner_fee=owner,
                             change_fee=notice, queue_fee=queue, net=net))
        amounts = {key: sum(q[key] for q in rows)
                   for key in ("gross", "late_fee", "change_fee", "queue_fee", "owner_fee")}
        loads = [len(s) for s in usage]
        waits.sort()
        names = "late on_time queued moves added retained switches cancelled guarded".split()
        total = sum(q["net"] for q in rows)
        wanted = dict(score=total, **amounts, **{name: counts[name] for name in names},
                      items=rows, loads=loads, minutes=sum(loads), overtime=0, violations=0,
                      wait_p50=_percentile(waits, 50), wait_p95=_percentile(waits, 95),
                      peak_load_bp=round(Fraction(10000 * max(loads, default=0), h)))
        _same(supplied, wanted, "Inconsistent execution, item ledger or KPI")
        return total

    def baseline(self):
        left = self.room.copy()
        queues = [[] for _ in self.staff]
        todo = set(self.ids)
        for j, r in enumerate(self.p["prior"]):
            for i in r:
                if i in todo and j in self.allowed[i] and self.period[i] <= left[j]:
                    left[j] -= self.period[i]
                    queues[j].append(i)
                    todo.remove(i)
        for i in sorted(todo, key=lambda i: (i not in self.book, self.jobs[i]["due"], i)):
            feasible = [(self.gains[i, j], left[j], -j) for j in self.allowed[i]
                        if self.period[i] <= left[j]]
            if feasible:
                j = -max(feasible)[2]
                left[j] -= self.period[i]
                queues[j].append(i)
        return queues

    def _count(self, routes, region):
        # Count neighborhood entries combinatorially, retaining repeated permutations.
        team = [j for j in self.indices if self.staff[j]["region"] == region]
        waiting = {i for i in self.ids if self.jobs[i]["region"] == region}
        slack = {}
        count = 0
        for j in team:
            waiting.difference_update(routes[j])
            count += len(routes[j]) ** 2
            slack[j] = self.room[j] - sum(self.period[i] for i in routes[j])
        for j in team:
            for i in waiting:
                if (i, j) in self.gains:
                    if self.period[i] <= slack[j]:
                        count += len(routes[j]) + 1
                    count += sum(self.period[i] <= slack[j] + self.period[u] for u in routes[j])
            for k in team:
                if j == k:
                    continue
                for i in routes[j]:
                    if (i, k) not in self.gains:
                        continue
                    if self.period[i] <= slack[k]:
                        count += len(routes[k]) + 1
                    if j < k:
                        count += sum((u, j) in self.gains and
                                     self.period[i] + slack[j] >= self.period[u] and
                                     self.period[u] + slack[k] >= self.period[i] for u in routes[k])
        return count

    @staticmethod
    def _edit(original, now, group):
        old = [i for r in original for i in r]
        new = [i for r in now for i in r]
        moved = {i for j in group for i in set(original[j]) ^ set(now[j])}
        diff = [j for j in group if original[j] != now[j]]
        _need(len(diff) == len(group), "Unchanged move")
        if len(group) == 2:
            _need(sorted(old) == sorted(new), "Transfer lost an appointment")
        if len(moved) == 2:
            _need(all(len(original[j]) == len(now[j]) and
                      sum(x != y for x, y in zip(original[j], now[j])) == 1
                      for j in group), "Illegal replacement or swap")
        elif len(moved) == 1:
            _need(all([i for i in original[j] if i not in moved] ==
                      [i for i in now[j] if i not in moved] for j in group), "Illegal insertion")
        else:
            j = group[0]
            _need(not moved and len(group) == 1 and
                  any([i for i in original[j] if i != v] == [i for i in now[j] if i != v]
                      for v in original[j]), "Illegal reorder")

    def _trace(self, info, winner):
        search = info["search"]
        routes = info["screen"]["routes"][:]
        cursor = checks = improvements = limited = 0
        for region in sorted({s["region"] for s in self.staff}):
            for step in range(info["passes"]):
                count = self._count(routes, region)
                move = search["rounds"][cursor]["move"]
                _same(search["rounds"][cursor], dict(region=region, examined=min(2000, count),
                                                     move=move), "Round counter")
                cursor += 1
                checks += min(2000, count)
                limited += int(count > 2000)
                _need(type(move) is list and len(move) <= 2, "Move shape")
                if not move:
                    break
                improvements += 1
                changed = []
                trial = routes[:]
                for pair in move:
                    j, r = pair
                    _need(type(j) is int and j in self.indices and j not in changed and
                          self.staff[j]["region"] == region and type(r) is list and
                          all(type(i) is int and (i, j) in self.gains for i in r) and
                          sum(self.period[i] for i in r) <= self.room[j], "Invalid intermediate move")
                    trial[j] = r
                    changed.append(j)
                chosen = [i for row in trial for i in row]
                _need(len(chosen) == len(set(chosen)), "Duplicate in local search")
                self._edit(routes, trial, changed)
                diff = sum(self._one(j, trial[j])[1] - self._one(j, routes[j])[1] for j in changed)
                _need(diff > 0, "No strict improvement")
                routes = trial
        _same(routes, winner["routes"], "Trace does not yield candidate")
        _same([cursor, checks, improvements, limited],
              [len(search["rounds"]), search["checked"], search["accepted"], search["truncated"]],
              "Inconsistent local search account")

    def consistency(self, decisions, info, cap):
        _same(decisions["baseline"]["routes"], self.baseline(), "Policy mislabeled baseline")
        _need(set(info) == {"seconds", "passes", "p07", "screen", "nominal", "search"},
              "Diagnostics keys")
        _need(type(info["seconds"]) is float and 0 <= info["seconds"] <= 5 and
              type(info["passes"]) is int and 0 <= info["passes"] <= 4,
              "Runtime settings")
        _need(info["p07"] in ("OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE", "error"),
              "Bad P07 status")
        if info["p07"] == "error":
            _same(decisions["baseline"], decisions["p07"], "Bad P07 fallback")
        else:
            for route in decisions["p07"]["routes"]:
                _same(route, sorted(route, key=lambda i: (self.jobs[i]["due"], i)), "P07 order")
        ref = info["nominal"]
        local = info["search"]
        _need(set(ref) == {"edges", "nodes", "lp", "mip", "region_sources"} and
              set(local) == {"region_sources", "checked", "truncated", "accepted", "rounds"},
              "Search keys")
        _need(all(type(ref[k]) is int and ref[k] >= 0 for k in ("edges", "nodes")) and
              all(ref[k] in ("finished", "empty", "limit", "error") for k in ("lp", "mip")),
              "Search status")
        edges = sum(int(self.latest[j] + self.period[i] <= self.jobs[i]["due"] and reward > 0)
                    + int(self.latest[j] + self.room[j] > self.jobs[i]["due"] and reward > self.loss[i])
                    for (i, j), reward in self.gains.items())
        _same(edges, ref["edges"], "Nominal variable count")
        _need(all((ref[k] == "empty") == (edges == 0) for k in ("lp", "mip")),
              "Unexpected empty status")
        _need(type(local["rounds"]) is list and
              all(type(local[k]) is int and local[k] >= 0 for k in ("accepted", "checked", "truncated")),
              "Search counters")
        self.decision(info["screen"], cap)
        regions = sorted({p["region"] for p in self.staff})
        _need(len(regions) == len(ref["region_sources"]) == len(local["region_sources"]),
              "Region count")
        _need(local["accepted"] <= len(regions) * info["passes"] and
              local["truncated"] <= len(regions) * info["passes"] and
              local["accepted"] <= local["checked"] <= len(regions) * 2000 * info["passes"],
              "Search limits")
        if info["seconds"] == 0:
            _need(ref["lp"] in ("limit", "empty") and ref["mip"] in ("limit", "empty"),
                  "Budget zero")
            _need(ref["nodes"] == 0, "Budget zero with branch nodes")
        if not local["accepted"]:
            _same(info["screen"], decisions["candidate"], "Unexplained edits")
        self._trace(info, decisions["candidate"])
        for idx, region in enumerate(regions):
            staff = [j for j in self.indices if self.staff[j]["region"] == region]

            def val(k, t):
                return sum(self._one(j, decisions[k]["routes"][j])[t] for j in staff)

            def equal(a, k):
                for j in staff:
                    _same(a["routes"][j], decisions[k]["routes"][j], "Region choice differs")

            ref_source = ref["region_sources"][idx]
            incumbent = max(("baseline", "p07", "empty"),
                            key=lambda k: val(k, 0) if k != "empty" else 0)
            if val("reference", 0) > max(0, val("baseline", 0), val("p07", 0)):
                _need(ref_source == "mip", "Improvement must come from a new solution")
                _need(info["seconds"] > 0 and ref["edges"] > 0, "No solver allowed")
            elif incumbent == "empty":
                _need(ref_source == "empty", "Unexpected empty fallback")
                _need(not any(decisions["reference"]["routes"][j] for j in staff), "Nonempty")
            else:
                _same(ref_source, incumbent, "Wrong tie-breaking fallback")
                equal(decisions["reference"], ref_source)
            _need(val("reference", 0) >= max(0, val("baseline", 0), val("p07", 0)),
                  "Reference lower than a fallback")
            winner = max(("reference", "p07", "baseline"), key=lambda k: val(k, 1))
            _same(local["region_sources"][idx], winner, "Wrong screening source")
            equal(info["screen"], winner)
            _need(val("candidate", 1) >= val(winner, 1), "Expected value fell")


def audit(record):
    """Validate arithmetic and observations. Does not authenticate solver provenance."""
    try:
        _json(record)
        _need(type(record) is dict and set(record) == {
            "schema", "seed", "scenario", "profile", "unit", "notice", "n", "input_hash",
            "decisions_hash", "methods", "decisions", "diagnostics", "proof", "problem"
        }, "Wrong record fields")
        _need(record["schema"] == market.SCHEMA and record["unit"] == market.UNIT
              and record["notice"] == market.NOTICE, "Schema, unit or notice")
        _same(record["seed"], None if record["profile"] == "gold" else int(record["seed"]),
              "Seed type")
        p, durations = _inputs(record)
        _same(record["problem"], p, "Not the same market or locked observations")
        _same(record["n"], len(p["jobs"]), "Wrong number of jobs")
        _need(record["input_hash"] == market.digest(p)
              and record["decisions_hash"] == market.digest(record["decisions"]), "Fingerprint")
        checker = Replay(p, durations)
        cap = checker.ceiling(record["proof"])
        if record["diagnostics"]["nominal"]["lp"] != "finished":
            _need(not any(record["proof"]["prices"]), "Unexpected price data")
        _need(set(record["methods"]) == set(record["decisions"]) == set(market.METHODS),
              "Wrong policy list")
        for key in market.METHODS:
            checker.decision(record["decisions"][key], cap)
            checker.method(record["decisions"][key], record["methods"][key])
        checker.consistency(record["decisions"], record["diagnostics"], cap)
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError, IndexError,
            RecursionError) as exc:
        return [f"{type(exc).__name__}: {exc}"]
    return []
