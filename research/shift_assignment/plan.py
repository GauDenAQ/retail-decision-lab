"""Recoverable suffix and an exact finite-state evaluation of fixed routes."""

from __future__ import annotations

from fractions import Fraction
from functools import lru_cache

from .market import WEIGHTS, p07
from .validation import validate


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ordered(routes):
    return tuple(tuple(route) for route in routes)


class Board:
    """Has no access to a seed, a scenario label or a duration realization."""

    def __init__(self, p):
        validate(p)
        self.p = p
        self.jobs, self.staff = p["jobs"], p["staff"]
        self.n, self.m = len(self.jobs), len(self.staff)
        self.old = {i: j for j, route in enumerate(p["prior"]) for i in route}
        self.ready = [p["cut"]] * self.m
        self.start_mass = [{p["cut"]: 60} for _ in self.staff]
        frozen = set()
        for i, j, start, end in p["locked"]:
            frozen.add(i)
            if end is None:
                d = start + self.jobs[i]["minutes"]
                w = {d + k: weight for k, weight in WEIGHTS if d + k > p["cut"]}
                require(w, "No possible completion after the cut")
                self.ready[j] = max(w)
                self.start_mass[j] = {t: 60 * mass // sum(w.values()) for t, mass in w.items()}
        self.ids = tuple(i for i in range(self.n) if i not in frozen)
        self.cap = [0 if j in p["absent"] else max(0, p["horizon"] - self.ready[j] - 5)
                    for j in range(self.m)]
        self.period = [q["minutes"] + p["extra"] for q in self.jobs]
        self.loss = [q["value"] * p["late_pct"] // 100 for q in self.jobs]
        self.base = -p["queue_fee"] * len(self.ids)
        self.base -= p["change_fee"] * sum(i in self.old for i in self.ids)
        self.matches = {i: tuple(j for j, s in enumerate(self.staff)
                                 if s["region"] == self.jobs[i]["region"]
                                 and self.jobs[i]["skill"] in s["skills"]
                                 and j not in p["absent"]) for i in self.ids}
        self.gain = {}
        for i in self.ids:
            q = self.jobs[i]
            for j in self.matches[i]:
                if self.period[i] <= self.cap[j]:
                    # Increment relative to leaving every pending appointment in the queue.
                    self.gain[i, j] = (q["value"] + p["queue_fee"]
                                       + p["change_fee"] * (self.old.get(i) == j)
                                       - q["switch"] * (q["previous"] not in (None, j)))
        # Shared denominator for exact comparisons. No rounding before reporting.
        longest = max(self.cap, default=0) // min(self.period, default=1)
        self.powers = [5 ** k for k in range(longest + 1)]
        self.denominator = 60 * self.powers[-1]
        # Cache is scoped to this shift; an explicit clear after search releases all entries.
        self.prefix = lru_cache(maxsize=4096)(self._prefix)

    def _prefix(self, j: int, route: tuple) -> tuple[dict[int, int], int]:
        """Distribution of free minutes and weighted score after a route prefix."""
        if not route:
            return self.start_mass[j], 0
        mass, reward = self.prefix(j, route[:-1])
        i = route[-1]
        period, due = self.period[i], self.jobs[i]["due"]
        on_time, discount = self.gain[i, j], self.loss[i]
        horizon = self.p["horizon"]
        nxt = {}
        reward *= 5
        for t, w in mass.items():
            finish = t + period
            if finish + 5 > horizon:
                nxt[t] = nxt.get(t, 0) + 5 * w
                continue
            a, b = finish - 5, finish + 5
            nxt[a] = nxt.get(a, 0) + w
            nxt[finish] = nxt.get(finish, 0) + 3 * w
            nxt[b] = nxt.get(b, 0) + w
            lost = 5 if due < a else 4 if due < finish else 1 if due < b else 0
            reward += w * (5 * on_time - lost * discount)
        return nxt, reward

    def expected_gain(self, j, route):
        return self.prefix(j, route)[1] * self.powers[-1 - len(route)]

    def expected(self, routes):
        total = sum(self.expected_gain(j, r) for j, r in enumerate(routes))
        return Fraction(total, self.denominator) + self.base

    def nominal_gain(self, j, route):
        value, t = 0, self.ready[j]
        for i in route:
            t += self.period[i]
            value += self.gain[i, j] - self.loss[i] * (t > self.jobs[i]["due"])
        return value

    def nominal(self, routes):
        return self.base + sum(self.nominal_gain(j, r) for j, r in enumerate(routes))

    def check(self, routes):
        require(len(routes) == self.m, "Missing routes")
        used = set()
        for j, r in enumerate(routes):
            for i in r:
                require(type(i) is int and i not in used and (i, j) in self.gain,
                        "Duplicate, locked or ineligible work")
                used.add(i)
            require(sum(self.period[i] for i in r) <= self.cap[j], "Overbooked staff")
        return sorted(set(self.ids) - used)

    def emit(self, routes, ceiling):
        queue = self.check(routes)
        nominal = self.nominal(routes)
        require(nominal <= ceiling, "Nominal value exceeded its bound")
        return dict(routes=[list(r) for r in routes], queue=queue, nominal=nominal,
                    expected=round(self.expected(routes)), ceiling=ceiling, gap=ceiling - nominal,
                    status="BOUND_MET" if nominal == ceiling else "FEASIBLE")


def keep_and_fill(b: Board):
    """Preserve published order. Only then append redispatches and new work."""
    routes = [[] for _ in b.staff]
    room = list(b.cap)
    waiting = set(b.ids)
    for j, old in enumerate(b.p["prior"]):
        for i in old:
            if i in waiting and (i, j) in b.gain and b.period[i] <= room[j]:
                routes[j].append(i)
                waiting.remove(i)
                room[j] -= b.period[i]
    for i in sorted(waiting, key=lambda i: (i not in b.old, b.jobs[i]["due"], i)):
        options = [j for j in b.matches[i] if b.period[i] <= room[j]]
        if options:
            j = min(options, key=lambda j: (-b.gain[i, j], -room[j], j))
            routes[j].append(i)
            room[j] -= b.period[i]
    return ordered(routes)


def original(b: Board, seconds):
    """Same availability as the other methods. P07's own objective and deadline order."""
    jobs = [dict(b.jobs[i], minutes=b.period[i]) for i in b.ids]
    staff = [dict(s, minutes=b.cap[j]) for j, s in enumerate(b.staff)]
    answer = p07.solve(p07.from_jobs(jobs, staff), {"seconds": seconds})
    routes = [[] for _ in staff]
    for row in answer["rows"]:
        routes[row["staff"]].append(row["id"])
    for r in routes:
        r.sort(key=lambda i: (b.jobs[i]["due"], i))
    routes = ordered(routes)
    b.check(routes)
    return routes, answer["status"]
