"""Public decision checks, posterior expected value and a separate end-of-shift ledger."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache

from . import DRAWS, identical, require


class Shift:
    def __init__(self, public):
        self.p = public
        self.jobs = public["jobs"]
        self.staff = public["staff"]
        self.ids = range(len(self.jobs))
        self.people = range(len(self.staff))
        self.frozen = {i:(j,a,b) for i,j,a,b in public["locked"]}
        self.pending = [i for i in self.ids if i not in self.frozen]
        self.original = {}
        self.distribution = [[(public["cut"], 1)] for _ in self.people]
        for j in self.people:
            clock = 0
            for i in public["prior"][j]:
                finish = clock+self.jobs[i]["minutes"]
                self.original[i] = j, clock, finish
                clock = finish
        for i, (j, a, b) in self.frozen.items():
            if b is None:
                center = a+self.jobs[i]["minutes"]
                future = [(center+u,w) for u,w in DRAWS if center+u > public["cut"]]
                require(future and max(x for x,w in future) <= public["horizon"], "active duration")
                self.distribution[j] = future
        self.ready = [max(v for v,w in items) for items in self.distribution]
        self.room = [max(0, public["horizon"]-self.ready[j]-5)
                     if j not in public["absent"] else 0 for j in self.people]
        self.minutes = [job["minutes"]+public["extra"] for job in self.jobs]
        self.can = {}
        for i in self.pending:
            job = self.jobs[i]
            self.can[i] = [j for j, worker in enumerate(self.staff) if
                           job["region"] == worker["region"] and job["skill"] in worker["skills"]
                           and j not in public["absent"]]
        self.unscheduled = [self.net(i, None, None) for i in self.ids]
        self.empty = sum(self.unscheduled[i] for i in self.pending)
        self.store = {}

    def previous(self, i):
        return self.original[i][0] if i in self.original else None

    def amount(self, i, worker, end):
        job = self.jobs[i]
        gross = job["value"] if worker is not None else 0
        late = gross*self.p["late_pct"]//100 if end is not None and end > job["due"] else 0
        handover = job["switch"] if worker is not None and job["previous"] not in (None,worker) else 0
        change = self.p["change_fee"] if self.previous(i) not in (None,worker) else 0
        queue = self.p["queue_fee"] if worker is None else 0
        return dict(gross=gross, late_fee=late, owner_fee=handover, change_fee=change,
                    queue_fee=queue, net=gross-late-handover-change-queue)

    def net(self, i, worker, end):
        return self.amount(i, worker, end)["net"]

    def valid(self, routes):
        require(type(routes) is list and len(routes) == len(self.staff), "route count")
        waiting = set(self.pending)
        for j, row in enumerate(routes):
            require(type(row) is list, "route shape")
            balance = self.room[j]
            for i in row:
                require(type(i) is int and i in waiting, "duplicate or frozen job")
                waiting.remove(i)
                require(j in self.can[i], "absence, skill or geography")
                balance -= self.minutes[i]
                require(balance >= 0, "nominal overbooking")
        return sorted(waiting)

    def nominal(self, routes):
        queue = self.valid(routes)
        value = sum(self.unscheduled[i] for i in queue)
        for j, route in enumerate(routes):
            finish = self.ready[j]
            for i in route:
                finish += self.minutes[i]
                value += self.net(i, j, finish)
        return value

    def future(self, j, route, shared=False):
        """Backward recursion. Always check the start guard before a service draw."""
        key = j, tuple(route), shared
        if key in self.store:
            return self.store[key]
        if not route:
            return Fraction()

        @lru_cache(None)
        def tail(position, now, fixed):
            if position == len(route):
                return Fraction()
            i = route[position]
            end = now + self.minutes[i]
            if end+5 > self.p["horizon"]:
                return self.unscheduled[i] + tail(position+1, now, fixed)
            outcomes = DRAWS if fixed is None else [(fixed, 1)]
            total = sum(mass * (self.net(i,j,end+noise)+tail(position+1, end+noise, fixed))
                        for noise,mass in outcomes)
            return total / sum(w for _,w in outcomes)

        # A worker serves just one region. Sum over that region's common offset ONCE.
        choices = DRAWS if shared else [(None, 1)]
        initial = self.distribution[j]
        mass = sum(w for _,w in choices)*sum(w for _,w in initial)
        mean = sum(a*b*tail(0, t, shift) for t,a in initial for shift,b in choices) / mass
        tail.cache_clear()
        self.store[key] = mean
        return mean

    def net_increments(self, routes, shared=False):
        return [self.future(j,r,shared) - sum(self.unscheduled[i] for i in r)
                for j, r in enumerate(routes)]

    def expected(self, routes, shared=False):
        self.valid(routes)
        return self.empty + sum(self.net_increments(routes, shared))

    def decision(self, doc, ceiling):
        routes = doc["routes"]
        queue = self.valid(routes)
        value = self.nominal(routes)
        expected = self.expected(routes)
        require(value <= ceiling, "upper bound violation")
        identical(doc, dict(routes=routes, queue=queue, nominal=value, expected=round(expected),
                  ceiling=ceiling, gap=ceiling-value,
                  status="FEASIBLE" if value < ceiling else "BOUND_MET"), "decision totals")
        return expected

    def baseline(self):
        left = list(self.room)
        pending = set(self.pending)
        keep = [[] for _ in self.people]
        for j in self.people:
            for i in self.p["prior"][j]:
                if i in pending and j in self.can[i] and left[j] >= self.minutes[i]:
                    pending.remove(i)
                    keep[j].append(i)
                    left[j] -= self.minutes[i]
        for i in sorted(pending, key=lambda i: (i not in self.original, self.jobs[i]["due"], i)):
            choices = [j for j in self.can[i] if left[j] >= self.minutes[i]]
            if choices:
                j = max(choices, key=lambda j:(self.net(i,j,0), left[j], -j))
                keep[j].append(i)
                left[j] -= self.minutes[i]
        return keep


    def settle(self, routes, durations):
        self.valid(routes)
        require(len(durations)==len(self.jobs), "duration count")
        planned, actual = {}, {}
        ready = [self.p["cut"]]*len(self.staff)
        for i, (j, a, end) in self.frozen.items():
            spent = durations[i]
            require(type(spent) is int and spent-self.jobs[i]["minutes"] in (-5,0,5),
                    "prefix duration domain")
            finish = a + spent
            if end is not None:
                require(finish == end <= self.p["cut"], "frozen completion")
            else:
                require(self.p["cut"] < finish <= self.ready[j], "active task")
                ready[j] = finish
            planned[i] = j, a, self.ready[j] if end is None else end
            actual[i] = j, a, finish
        for j, jobs in enumerate(routes):
            nominal = self.ready[j]
            for i in jobs:
                until = nominal + self.minutes[i]
                planned[i] = j, nominal, until
                nominal = until
                if self.p["horizon"]-ready[j] >= self.minutes[i]+5:
                    spent = durations[i]
                    require(type(spent) is int and spent-self.minutes[i] in (-5,0,5), "duration domain")
                    finish = ready[j] + spent
                    actual[i] = j, ready[j], finish
                    ready[j] = finish
        loads = []
        for j in self.people:
            intervals = sorted((a,b) for worker,a,b in actual.values() if worker==j)
            last = 0
            work = 0
            for a, b in intervals:
                require(last <= a < b <= self.p["horizon"], "worker interval")
                work += b-a
                last = b
            loads.append(work)

        items = []
        counts = Counter()
        for i, job in enumerate(self.jobs):
            worker, start, end = actual.get(i, (None,)*3)
            assigned, opening, target = planned.get(i, (None,)*3)
            reserved, appointment, due = self.original.get(i, (None,)*3)
            phase = "pending"
            if i in self.frozen:
                phase = "active" if self.frozen[i][2] is None else "done"
            outcome = "queued" if worker is None else "on_time" if end <= job["due"] else "late"
            counts[outcome] += 1
            if reserved is not None:
                counts["cancelled" if worker is None else "retained" if worker==reserved else "moves"] += 1
            elif worker is not None:
                counts["added"] += 1
            if worker is not None and job["previous"] not in (None, worker):
                counts["switches"] += 1
            if phase != "pending":
                reason = phase
            elif assigned is None:
                if not self.can[i]:
                    reason = "no_skill"
                elif self.minutes[i] > max(self.room[j] for j in self.can[i]):
                    reason = "no_room"
                else:
                    reason = "deferred"
            elif worker is None:
                reason = "guard"
                counts["guarded"] += 1
            elif reserved is None:
                reason = "new"
            elif worker == reserved:
                reason = "kept"
            else:
                reason = "absence" if reserved in self.p["absent"] else "transfer"
            base = {k:job[k] for k in ("id","region","skill","minutes","due","value")}
            amounts = self.amount(i, worker, end)
            items.append(dict(base, **amounts, owner=job["previous"], booked=reserved,
                              appointment=appointment, appointment_end=due, phase=phase,
                              scheduled=assigned, start_planned=opening, end_planned=target,
                              worker=worker, start=start, end=end, reason=reason, outcome=outcome,
                              wait=self.p["horizon"] if start is None else start))
        cash = {k:sum(x[k] for x in items) for k in ("gross","late_fee","owner_fee","change_fee","queue_fee")}
        score = cash["gross"]*2-sum(cash.values())
        require(score == sum(x["net"] for x in items), "ledger balance")
        counts = {k:counts[k] for k in ("on_time","late","queued","guarded","moves","cancelled",
                                        "retained","added","switches")}
        quantiles = sorted(r["wait"] for r in items)
        def quantile(percentage):
            base, tail = divmod((len(items)-1)*percentage, 100)
            f = Fraction(tail, 100)
            return float((1-f)*quantiles[base] + f*quantiles[min(base+1, len(items)-1)])
        return dict(**cash, **counts, items=items, score=score, minutes=sum(loads), loads=loads,
                    peak_load_bp=round(Fraction(10000*max(loads), self.p["horizon"])),
                    wait_p50=quantile(50), wait_p95=quantile(95), violations=0, overtime=0)
