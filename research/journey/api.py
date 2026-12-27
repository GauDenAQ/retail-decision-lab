"""Generate a paired P05 record. Policy arguments never contain future outcomes."""
from math import prod

from .policy import NAMES, first, gain, second
from .world import (N, CAP, CHANNELS, CONDITIONS, DURATION, NOTICE, draw, hashes,
                    final, morning, probability, clamp, speed, multiplier)
from .check import audit

__all__ = ["run", "audit"]


def evaluate(cases, hidden, scenario, now, booked, later, seen, ends, natural):
    pages = [[], []]
    forecast = actual = 0.
    minutes, fees, by_step, by_channel = [0, 0], 0, [0]*4, [0]*2
    negative = moved = 0
    for t, selected in enumerate((now, later)):
        for i, c in sorted(selected.items()):
            q, h = cases[i], hidden[i]
            j = seen[i][0] if t else q.stage
            minutes[t] += DURATION[c][j]
            fees += DURATION[c][j]*12 + (3, 25)[c]
            by_step[j] += 1
            by_channel[c] += 1
            moved += j != q.stage
            pages[t].append([i, j, CHANNELS[c]])
            forecast += gain(q, j, c, t)
            p = probability(q, h, j)
            r = p*speed(q, scenario) if t else 0
            z = (p-r)/(1-r)
            delta = clamp(z + (1-z)*multiplier(q, h, scenario, t, c)) - z
            actual += delta*prod(q.p[j+1:])
            negative += delta < 0
    rescued = sum(x < 4 and y == 4 for x, y in zip(natural, ends))
    harmed = sum(x == 4 and y < 4 for x, y in zip(natural, ends))
    n = len(cases)
    completed, early = ends.count(4), sum(j == 4 for j, _ in seen)
    m = dict(score=rescued-harmed, natural=natural.count(4), completed=completed,
             rescued=rescued, harmed=harmed, both=completed-rescued, completed_24h=early,
             drop_pct=round((n-completed)*100/n, 6), natural_drop_pct=round(100*(n-natural.count(4))/n, 6),
             hours_capped=round(168-144*early/n, 6), cost_kvnd=fees/10, minutes=minutes,
             contacts=len(now)+len(later), by_step=by_step, by_channel=by_channel,
             changed_step=moved, negative_effect=negative, reservations=len(booked),
             unused_reservations=sum(later.get(i) != c for i, c in booked.items()),
             already_done=sum(seen[i][0] == 4 for i in booked),
             withdrawn=sum(seen[i][0] != 4 and not seen[i][1] for i in booked),
             switched=sum(i in later and later[i] != c for i, c in booked.items()),
             reserved_minutes=sum(max(DURATION[c][cases[i].stage:]) for i,c in booked.items()),
             reallocated=sum(i not in booked for i in later) if booked else 0,
             forecast_gain=round(forecast, 8), conditional_gain=round(actual, 8), violations=0)
    d = dict(now=pages[0], reserved=[[i, CHANNELS[c]] for i, c in sorted(booked.items())],
             later=pages[1], observed=[list(v) for v in seen], final=list(ends))
    return m, d


def run(seed: int, scenario: str, n: int = N, caps=CAP) -> dict:
    if type(scenario) is not str or scenario not in CONDITIONS:
        raise ValueError("unknown scenario")
    if type(caps) not in (tuple, list) or len(caps) != 2 or any(
            type(x) is not int or not 0 <= x <= 300 for x in caps):
        raise ValueError("invalid capacity")
    cases, hidden = draw(seed, n)
    public, paired, signature = hashes(cases, hidden, scenario, caps)
    plans = first(cases, caps)
    seen0 = morning(cases, hidden, scenario, {})
    natural = final(cases, hidden, scenario, seen0, {}, {})
    methods, decisions = {}, {}
    for name in NAMES:
        now, reserved = plans[name]
        seen = morning(cases, hidden, scenario, now)
        later = second(name, cases, seen, now, reserved, caps[1])
        ends = final(cases, hidden, scenario, seen, now, later)
        methods[name], decisions[name] = evaluate(
            cases, hidden, scenario, now, reserved, later, seen, ends, natural)
    return dict(seed=seed, scenario=scenario, n=n, caps=list(caps), disclaimer=NOTICE,
                unit="lượt hoàn tất tăng thêm / 7 ngày", public_hash=public, world_hash=paired,
                input_hash=signature, methods=methods, decisions=decisions)
