"""Finite direct enumeration on small synthetic instances, independent of Shift and solver."""
from fractions import Fraction
from itertools import permutations, product
from math import prod

from . import require


def tiny():
    """An active job overlapping the cut, a no-skill job and two interchangeable staff."""
    def one(i,m,d,value,owner=None,skill=0):
        return dict(id=i, minutes=m, due=d, region=0, skill=skill, value=value,
                    previous=owner, switch=18000)
    return dict(cut=20, horizon=70, extra=0, absent=[], late_pct=40,
                change_fee=6000, queue_fee=8000,
                staff=[dict(region=0,skills=[0,1]), dict(region=0,skills=[0])],
                jobs=[one(0,25,30,80000), one(1,20,45,50003,1),
                      one(2,15,40,39999,0,1), one(3,25,45,73001),
                      one(4,10,60,55003,0), one(5,15,70,89000,1,2)],
                prior=[[0,1,2],[]], locked=[[0,0,0,None]])


def piece(p, i, worker, end):
    """Compute net from the final outcome, with each deduction at most once."""
    job = p["jobs"][i]
    change = any(i in old and j != worker for j,old in enumerate(p["prior"]))
    net = -int(change)*p["change_fee"]
    if worker is None:
        return net-p["queue_fee"]
    net += job["value"]
    if job["previous"] is not None and job["previous"] != worker:
        net -= job["switch"]
    if end > job["due"]:
        net -= (job["value"]*p["late_pct"])//100
    return net


class Oracle:
    """Generate ordered routes, enumerate raw weighted offsets, discard censored paths."""

    def __init__(self, p):
        self.p = p
        self.jobs = p["jobs"]
        self.people = range(len(p["staff"]))
        self.pending = set(range(len(self.jobs)))-{item[0] for item in p["locked"]}
        self.active = [(i,j,a) for i,j,a,b in p["locked"] if b is None]
        require(len(self.active)+len(self.pending) <= 6 and len(self.people) <= 3,
                "small controls only")
        self.latest = [p["cut"]] * len(self.people)
        for i,j,a in self.active:
            self.latest[j] = a + self.jobs[i]["minutes"] + 5
        self.center = [item["minutes"]+p["extra"] for item in self.jobs]
        self.possible = []
        for j,worker in enumerate(p["staff"]):
            items = sorted(i for i in self.pending if j not in p["absent"]
                           and self.jobs[i]["skill"] in worker["skills"]
                           and self.jobs[i]["region"]==worker["region"])
            routes = [()]
            for n in range(1,len(items)+1):
                for line in permutations(items,n):
                    if self.latest[j]+sum(self.center[i] for i in line)+5 <= p["horizon"]:
                        routes.append(line)
            self.possible.append(routes)

    def schedules(self):
        for routes in product(*self.possible):
            used = [item for line in routes for item in line]
            if len(set(used)) == len(used):
                yield [list(line) for line in routes]

    def endpoints(self, routes, common):
        jobs = sorted(i for line in routes for i in line)
        channel = {i:self.jobs[i]["region"] if common else i for i in jobs}
        keys = sorted(set(channel.values()))
        for raw in product((-5,0,5), repeat=len(keys)+len(self.active)):
            starts = [self.p["cut"]]*len(routes)
            for delta,(i,j,a) in zip(raw,self.active):
                end = a+self.jobs[i]["minutes"]+delta
                if end <= self.p["cut"]:
                    break
                starts[j] = end
            else:
                table = dict(zip(keys,raw[len(self.active):]))
                weight = prod(3 if u==0 else 1 for u in raw)
                yield starts, {i:table[channel[i]] for i in jobs}, weight

    def suffix(self, routes, starts, offsets):
        served = {}
        for j,line in enumerate(routes):
            time = starts[j]
            for i in line:
                projected = time+self.center[i]
                if offsets is not None and projected+5 > self.p["horizon"]:
                    continue
                time = projected + (offsets[i] if offsets is not None else 0)
                served[i] = (j,time)
        return sum(piece(self.p,i,*served.get(i,(None,None))) for i in self.pending)

    def expected(self, routes, common=False):
        total = mass = 0
        for starts, offsets, weight in self.endpoints(routes,common):
            total += self.suffix(routes,starts,offsets)*weight
            mass += weight
        return Fraction(total,mass)

    def nominal(self, routes):
        return self.suffix(routes,self.latest,None)

    def staff_price(self, prices):
        empty = sum(piece(self.p,i,None,None) for i in self.pending)
        answer = []
        for j in self.people:
            values = []
            for line in self.possible[j]:
                trial = [[] for _ in self.people]
                trial[j] = list(line)
                values.append((self.nominal(trial)-empty)*1000-sum(prices[i] for i in line))
            answer.append(max(values))
        return answer



def combine(one, two):
    """Convolve independent integer outcomes with unnormalized integer weights."""
    result = {}
    for left,u in one.items():
        for right,v in two.items():
            key = left+right
            result[key] = result.get(key,0)+u*v
    return result


def paired_cluster(board, candidate, reference, *, realized=None):
    """Exact conditional downside under a region shock shared by both schedules."""
    from bisect import bisect_left
    from collections import Counter
    from itertools import accumulate

    board.valid(candidate)
    board.valid(reference)
    require(len(board.people)<=12, "exact cluster analysis limited to 12 staff")

    def gain(route,j,start,shock):
        total = 0
        now = start
        for i in route:
            until = now+board.minutes[i]
            if until+5<=board.p["horizon"]:
                now = until+shock
                total += piece(board.p,i,j,now)-piece(board.p,i,None,None)
        return total

    # Condition on a regional shock, then marginalize the same residual time
    # of each busy specialist in both plans. Only regions, not workers, factor.
    areas = sorted({s["region"] for s in board.staff})
    parts = [{0:1}, {0:1}]
    paths = 0
    for k,area in enumerate(areas):
        region = Counter()
        positions = [j for j in board.people if board.staff[j]["region"]==area]
        paths += 3*prod(len(board.distribution[j]) for j in positions)
        for shift,mass in ((-5,1),(0,3),(5,1)):
            outcomes = {0:mass}
            for j in positions:
                delta = Counter()
                for t,w in board.distribution[j]:
                    amount = gain(candidate[j],j,t,shift)-gain(reference[j],j,t,shift)
                    delta[amount] += w
                outcomes = combine(outcomes, delta)
            region.update(outcomes)
        side = k%2
        parts[side] = combine(parts[side], region)
    # Evaluate inequalities between independent halves without building every sum.
    first, second = parts
    right = sorted(second)
    mass = list(accumulate((second[v] for v in right),initial=0))
    moment = list(accumulate((v*second[v] for v in right),initial=0))
    loss = shortfall = tie = 0
    for amount,w in first.items():
        n = bisect_left(right,-amount)
        loss += w*mass[n]
        shortfall -= w*(moment[n]+amount*mass[n])
        tie += w*second.get(-amount,0)
    den = mass[-1]*sum(first.values())
    mean = sum(Fraction(sum(x*w for x,w in group.items()),sum(group.values())) for group in parts)
    require(mean == board.expected(candidate,True)-board.expected(reference,True),
            "joint and marginal common-shock expectations disagree")
    support = {u+v for u in first for v in second}
    if realized is not None:
        require(realized in support,"realized paired score not in joint support")
    return dict(mean=mean, paths=paths, support=len(support), loss=Fraction(loss,den), tie=Fraction(tie,den),
                win=Fraction(den-loss-tie,den), downside=Fraction(shortfall,den),
                minimum=min(first)+min(second), maximum=max(first)+max(second))

