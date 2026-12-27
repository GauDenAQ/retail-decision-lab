"""Start from common P05 inputs. Decisions are inferred from information available at each cut."""
from math import prod
from .shared import digest, choose, J_NAMES, NOTICE, same
from retail_lab.world import make_world
from projects.P05.model import generate

MINUTES = {"chat": (3,5,4,3), "call": (7,11,8,6)}


def inputs(seed):
    x,h = make_world(180,seed)
    people = generate(x,{})["cases"]
    u = h["rng"].random((180,5))
    profiles, potentials = [], []
    for i,q in enumerate(people):
        assert q["id"] == i and q["prefix"] == list(range(q["stage"]))
        p = q["p"][q["stage"]]
        gain = {(a["wait"]//24, a["channel"]):(a["after"]-p)/(1-p) for a in q["actions"]}
        profiles.append({**{k:q[k] for k in ("id","stage","age","consent","recent","digital","p")},
                         "lift":[[gain.get((t,c),0.) for c in MINUTES] for t in (0,1)]})
        potentials.append(dict(demand=float(h["demand"][i]), sensitivity=float(h["sensitivity"][i]),
                               u=u[i,:4].tolist(), retained=bool(u[i,4]>=.08)))
        q["gain"] = gain
    public = digest([profiles,[75,75]])
    return people, potentials, public, digest([public,potentials])


def improvement(p, j, r, coefficient):
    # Probability mass gained/lost by shifting the original threshold, conditional on survival.
    move = min(1-p[j],max(r-p[j],(1-p[j])*coefficient))
    return move*prod(p[j+1:])/(1-r)


def menu(people, style, seen=None, used=()):
    groups = []
    for i,q in enumerate(people):
        if not q["consent"] or q["recent"]>=2 or i in used:
            continue
        j,ok = seen[i] if seen is not None else (q["stage"],True)
        if j==4 or not ok:
            continue
        options = []
        p = q["p"]
        early = [z*(.4+q["digital"]/4) for z in p]
        for t in ((0,1) if style=="joint" else (int(seen is not None),)):
            if q["age"] + 24*int(t or style=="match") > 72:
                continue
            for c, lengths in MINUTES.items():
                if c=="chat" and q["digital"]<.25:
                    continue
                g = q["gain"][t,c]
                booking = t and style=="joint"
                if booking:
                    effect = .92*sum(prod(early[j:h])*(1-early[h])*improvement(p,h,early[h],g)
                                     for h in range(j,4))
                else:
                    effect = improvement(p,j,t*early[j],g)
                value = round(effect*10**9)
                minutes = max(lengths[j:]) if booking or style=="match" else lengths[j]
                if value>0:
                    options.append(((t,c),(minutes*(1-t),minutes*t),value))
        if options:
            groups.append((i,options))
    return groups


def prioritized(people, groups, fifo=False):
    order = []
    for i, options in groups:
        for (_,c),minutes,v in options:
            m = sum(minutes)
            rank = (-people[i]["age"],i,-v,m) if fifo else (-v/m,i)
            order.append((rank,c=="call",i,c,m))
    chosen, cap = {}, 75
    for _,_,i,c,m in sorted(order):
        if i not in chosen and cap>=m:
            chosen[i] = c
            cap -= m
    return chosen


def first_day(people):
    now = menu(people,"single")
    timed = prioritized(people,menu(people,"match"))
    joint,_ = choose(menu(people,"joint"),(75,75))
    early = {i:c for i,(t,c) in joint.items() if t==0}
    later = {i:c for i,(t,c) in joint.items() if t==1}
    roll = {i:c for i,(_,c) in choose(now,(75,0))[0].items()}
    return dict(none=({},{}), fifo=(prioritized(people,now,True),{}), rate=(prioritized(people,now),{}),
                rolling=(roll,{}), booked=(early,later), candidate=(early,later),
                timing_now=(timed,{}),timing_wait=({},timed))


def second_day(people,seen,name,now,book):
    if name in ("none","timing_now"):
        return {}
    groups = menu(people,"single",seen,now)
    if name in ("timing_wait","booked"):
        return {i:c for i,g in groups for (_,c),_,_ in g if book.get(i)==c}
    if name in ("fifo","rate"):
        return prioritized(people,groups,name=="fifo")
    return {i:c for i,(_,c) in choose(groups,(0,75))[0].items()}


def stages(people,hidden,scenario,now):
    seen = []
    for i,(q,h) in enumerate(zip(people,hidden)):
        j = q["stage"]
        p = list(q["p"])
        p[j] = min(.99,p[j]*h["demand"])
        if i in now and scenario!="null":
            p[j] = max(0,min(1,p[j]+(1-p[j])*h["sensitivity"]*q["gain"][0,now[i]]))
        rate = min(.96,.4+q["digital"]/4+.34*(scenario=="fast"))
        count = next((k for k in range(j,4) if h["u"][k]>=rate*p[k]),4)
        seen.append([count, q["consent"] and h["retained"]])
    return seen


def recompute(data,scenario,name,plan,decision):
    people,hidden,_,_ = data
    now,book = plan
    seen = stages(people,hidden,scenario,now)
    late = second_day(people,seen,name,now,book)
    assert not (now.keys() & (late.keys()|book.keys()))
    assert decision["observed"] == seen
    assert decision["now"] == [[i,people[i]["stage"],c] for i,c in sorted(now.items())]
    assert decision["reserved"] == [[i,c] for i,c in sorted(book.items())]
    assert decision["later"] == [[i,seen[i][0],c] for i,c in sorted(late.items())]
    n = len(people)
    both = rescued = harmed = moved = negative = 0
    counts, channels, spent = [0]*4, [0,0], [0,0]
    actual = forecast = 0.
    finish = []
    for i,(q,h) in enumerate(zip(people,hidden)):
        start = q["stage"]
        raw = list(q["p"])
        raw[start] = min(.99,raw[start]*h["demand"])
        natural = all(h["u"][k]<raw[k] for k in range(start,4))
        if i in now or i in late:
            t = int(i in late)
            c = (now, late)[t][i]
            j = seen[i][0] if t else start
            assert q["age"]+24*t<=72 and q["consent"] and q["recent"]<2
            assert c=="call" or q["digital"]>=.25
            assert not t or (seen[i][1] and j<4)
            g = q["gain"][t,c]
            early = t*q["p"][j]*(.4+q["digital"]/4)
            forecast += improvement(q["p"],j,early,g)
            g = 0 if scenario=="null" else g*h["sensitivity"]-.38*(t and scenario=="late_harm")
            threshold = t*raw[j]*min(.96,.4+q["digital"]/4+.34*(scenario=="fast"))
            effect = improvement(raw,j,threshold,g)
            actual += effect
            negative += effect<0
            # Transform the surviving mass to [0,1] then compare with a conditional threshold.
            base = (raw[j]-threshold)/(1-threshold)
            adj = min(1,max(0,base+(1-base)*g))
            raw[j] = threshold+(1-threshold)*adj
            counts[j] += 1
            channels[int(c=="call")] += 1
            spent[t] += MINUTES[c][j]
            moved += start!=j
        end = next((k for k in range(start,4) if h["u"][k]>=raw[k]),4)
        finish.append(end)
        assert start<=seen[i][0]<=end
        both += natural and end==4
        rescued += not natural and end==4
        harmed += natural and end<4
    assert finish==decision["final"]
    cost = sum(12*m for m in spent)+3*channels[0]+25*channels[1]
    reserved = sum(max(MINUTES[c][people[i]["stage"]:]) for i,c in book.items())
    assert max(*spent,reserved)<=75
    early = sum(j==4 for j,_ in seen)
    completed, control = both+rescued,both+harmed
    return dict(score=completed-control, natural=control, completed=completed, both=both,
                rescued=rescued, harmed=harmed, completed_24h=early, contacts=sum(counts),
                drop_pct=round(100*(n-completed)/n,6), natural_drop_pct=round(100*(n-control)/n,6),
                hours_capped=round((24*early+168*(n-early))/n,6), cost_kvnd=cost/10,
                minutes=spent, by_step=counts, by_channel=channels, changed_step=moved,
                negative_effect=negative, violations=0, reservations=len(book),
                unused_reservations=len(book.items()-late.items()),
                already_done=sum(seen[i][0]==4 for i in book),
                withdrawn=sum(seen[i][0]<4 and not seen[i][1] for i in book),
                switched=sum(c!=late[i] for i,c in book.items() if i in late),
                reserved_minutes=reserved, reallocated=len(late.keys()-book.keys()) if name=="candidate" else 0,
                forecast_gain=round(forecast,8), conditional_gain=round(actual,8))


def replay(record,data,plans,seed,sc):
    assert record["scenario"]==sc and record["seed"]==seed and record["n"]==180
    assert record["caps"]==[75,75] and record["disclaimer"]==NOTICE
    assert record["unit"]=="lượt hoàn tất tăng thêm / 7 ngày"
    assert (record["public_hash"],record["world_hash"])==data[2:]
    assert record["input_hash"]==digest([data[-1],sc])
    assert set(record["methods"])==set(record["decisions"])==set(J_NAMES)
    result = {}
    for name in J_NAMES:
        m = recompute(data,sc,name,plans[name],record["decisions"][name])
        same(record["methods"][name],m,1.1e-8)
        result[name] = m
    return result

