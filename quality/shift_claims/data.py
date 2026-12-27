"""Rebuild the quantities used in the shift report. No scheduling or report builder imports."""

from collections import Counter
from fractions import Fraction as F
from io import BytesIO
from itertools import product
import json
import math
from pathlib import Path
import statistics
from zipfile import ZipFile

from quality.shift_review import (NOTICE, UNIT, digest, identical, require, source, panel, bound)
from quality.shift_review.ledger import Shift
from quality.shift_review.oracle import paired_cluster
from quality.appointment_cost import readback
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "shift"
STUDY = ROOT / "research" / "shift_assignment"
QA = ROOT / "quality" / "shift_review"
COST = ROOT / "quality" / "appointment_cost"
SEEDS = tuple(range(19701, 19731))
SCENES = ("absence", "base", "slowdown", "cluster")
NAMES = ("Thiếu người", "Ca thường", "Chậm độc lập", "Chậm theo vùng")
R, A = "reference", "candidate"
POLICIES = ("baseline", "p07", R, "screen", A)
FEES = ("gross", "late_fee", "owner_fee", "change_fee", "queue_fee", "score")
SIGNS = (1, -1, -1, -1, -1, 1)
THRESHOLDS = (0, 15, 30, 45, 60)


def spill():
    raw = (ROOT / "docs/shift/cases.js").read_text(encoding="utf-8-sig")
    obj = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))["spill"]
    if isinstance(obj, str):
        obj = json.loads(obj)
    problem, realized = source.hand("spill")
    identical(problem, obj["problem"], "spill inputs")
    jobs = problem["jobs"]
    identical([(x["minutes"], x["due"], x["value"]) for x in jobs],
              [(25, 60, 100000), (30, 55, 50000)], "spill specification")
    require(realized == [30, 25] and problem["horizon"] == 60, "spill realizations")
    outcome = {}
    for name, order in ((R, [1, 0]), (A, [0, 1])):
        plan = obj["decisions"][name]
        identical(plan["routes"], [order], "spill order")

        def total(minutes):
            score = now = 0
            for i in order:
                task = jobs[i]
                if now + task["minutes"] + 5 <= 60:
                    now += minutes[i]
                    score += task["value"] * (60 if now > task["due"] else 100) // 100
            return score

        # Nine outcomes. Equal, early and late probabilities are 3:1:1 per task.
        times = product(((20, 1), (25, 3), (30, 1)), ((25, 1), (30, 3), (35, 1)))
        expected = sum(F(x*y*total([a, b]), 25) for (a, x), (b, y) in times)
        require(total([25, 30]) == plan["nominal"] == plan["ceiling"] and
                expected == plan["expected"] and total(realized) == obj["methods"][name]["score"],
                "spill arithmetic")
        outcome[name] = (plan["nominal"], int(expected), total(realized))
    return outcome


def appointments(problem, ledger):
    """Discard locked jobs and new business before comparing the exact same old bookings."""
    locked = {x[0] for x in problem["locked"]}
    slots = {}
    for j, route in enumerate(problem["prior"]):
        minute = 0
        for i in route:
            if i not in locked:
                slots[i] = (j, minute)
            minute += problem["jobs"][i]["minutes"]
    items = ledger["items"]
    for i, (j, minute) in slots.items():
        item = items[i]
        require(item["id"] == i and item["booked"] == j and item["appointment"] == minute,
                "misaligned booking")
    cancelled = {i for i in slots if items[i]["start"] is None}
    delayed = [{i for i, (_, t0) in slots.items()
                if i not in cancelled and items[i]["start"] > t0+h} for h in THRESHOLDS]
    return len(slots), cancelled, delayed


def cash(problem, ledger):
    """Reprice jobs from finished times and identities, independently of the net column."""
    totals = Counter()
    for item in ledger["items"]:
        i, j = item["id"], item["worker"]
        job, end = problem["jobs"][i], item["end"]
        delivered = j is not None
        require((end is not None) == delivered and (not delivered or end <= 360),
                "unsupported execution")
        value = job["value"] if delivered else 0
        late = delivered and end > job["due"]
        charges = (
            2*value//5 if late else 0,
            18000 if delivered and job["previous"] not in (None, j) else 0,
            6000 if item["booked"] not in (j, None) else 0,
            0 if delivered else 8000,
        )
        amount = value-sum(charges)
        identical([value, *charges, amount], [item[k] for k in (*FEES[:-1], "net")], "cash by job")
        totals.update(dict(zip(FEES, (value, *charges, amount), strict=True)))
        totals["on_time" if delivered and not late else "late" if late else "queued"] += 1
        totals["moves"] += int(delivered and item["booked"] not in (None, j))
    for k in (*FEES, "on_time", "late", "queued", "moves"):
        require(totals[k] == ledger[k], "cash totals " + k)
    require(ledger["violations"] == ledger["overtime"] == 0, "constraint violations")
    return totals


def paired(items):
    values = [v[A]["score"]-v[R]["score"] for v in items]
    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    width = float(t.ppf(.975, len(values)-1))*sd/math.sqrt(len(values))
    return dict(mean=mean, sd=sd, low=mean-width, high=mean+width,
                best=SEEDS[values.index(max(values))], worst=SEEDS[values.index(min(values))],
                highest=max(values), lowest=min(values),
                counts=[sum(x>0 for x in values), values.count(0), sum(x<0 for x in values)])


def expected_bookings(board, routes, law):
    """Forward integer mass at each clock tick. Count late starts only among served jobs.

    For region shocks, integrate just one common offset per worker. This gives
    expectations by linearity, not the distribution of simultaneous delays.
    """
    draws = ((-5,1),(0,3),(5,1))
    booked = {i:board.original[i][1] for i in board.pending if i in board.original}
    served = 0
    delay = [0]*len(THRESHOLDS)
    for worker,route in enumerate(routes):
        if not route:
            continue
        for shared,mass in (draws if law=="C" else [(None,5)]):
            noise = draws if shared is None else ((shared,5),)
            states = dict(board.distribution[worker])
            scale = sum(states.values())
            delivered = 0
            late = [0]*len(THRESHOLDS)
            for i in route:
                next_state = Counter()
                for start,weight in states.items():
                    finish = start+board.minutes[i]
                    if finish+5>board.p["horizon"]:
                        next_state[start] += 5*weight
                        continue
                    if i in booked:
                        delivered += weight
                        for j,h in enumerate(THRESHOLDS):
                            if start<=booked[i]+h:
                                break
                            late[j] += weight
                    for delta,count in noise:
                        next_state[finish+delta] += count*weight
                delivered *= 5
                late = [5*x for x in late]
                scale *= 5
                states = next_state
            require(sum(states.values())==scale, "probability mass lost")
            served += F(mass*delivered,5*scale)
            for j,value in enumerate(late):
                delay[j] += F(mass*value,5*scale)
    return len(booked)-served, delay


def expected_locked(board):
    value = 0
    for i,(worker,start,end) in board.frozen.items():
        if end is not None:
            value += board.net(i,worker,end)
            continue
        nominal = start+board.jobs[i]["minutes"]
        possible = [(nominal+delta,w) for delta,w in ((-5,1),(0,3),(5,1))
                    if nominal+delta>board.p["cut"]]
        value += F(sum(board.net(i,worker,b)*w for b,w in possible),sum(w for _,w in possible))
    return value


def check_cost(item, method, ledger, board, plans, pred):
    cohort, cancelled, delayed = appointments(board.p, ledger)
    bad = [len(failures | cancelled) for failures in delayed]
    identical(item["realized"][method],
              dict(score=ledger["score"], cancelled=len(cancelled), delayed=list(map(len, delayed)), bad=bad),
              "appointment_cost realized")
    require(item["cohort"] == cohort, "appointment_cost cohort")
    for law in ("I", "C"):
        entry = item["plans"][method][law]
        money = F(entry["score"])-F(item["expected_locked"])
        expected = pred if law == "I" else board.expected(plans[method]["routes"], shared=True)
        require(money == expected, "appointment_cost expected cash")
        drop, starts = expected_bookings(board,plans[method]["routes"],law)
        require(F(entry["cancelled"])==drop and list(map(F,entry["delayed"]))==starts and
                list(map(F,entry["bad"]))==[drop+x for x in starts], "expected appointments")
    return cohort, cancelled, delayed[2]


def calculate_extra(sample, grouped, summary_rows):
    """After-the-fact comparison of R and fixed strategies at one prespecified fee."""
    gains = []
    for seed in SEEDS:
        record = sample[seed, "absence"]
        risk = record["plans"]
        penalty = 14000
        methods = (R, A, "p07", "baseline")
        def score(k, law):
            return F(risk[k][law]["score"]) - penalty*F(risk[k][law]["bad"][2])
        def floor(k):
            return min(score(k, law)-score(R, law) for law in ("I", "C"))
        chosen = max(methods, key=floor)
        require(chosen == record["rules"]["R"]["selected"][2][2] and floor(chosen)>=0,
                "robust appointment rule")
        row = grouped[seed]
        gains.append(row[chosen]["score"]-row[R]["score"]-penalty*(row[chosen]["bad"]-row[R]["bad"]))
    cells = [s for s in summary_rows if (s["scenario"], s["policy"], s["delay"], s["fee"])
             == ("absence", "R", "30", "14000")]
    require(len(cells)==1 and float(cells[0]["gain"]) == round(statistics.mean(gains), 6),
            "appointment_cost R differs")
    return sum(gains)


def replay_repeatability(old, src):
    experiment = json.loads((STUDY / "reliability/evidence.json").read_bytes())
    require(experiment["original"] == panel.sha(src["records.zip"]), "wrong repeatability panel")
    changed = []
    for item, (plans, proof, notes) in zip(experiment["rows"], experiment["plans"], strict=True):
        size, seed = item["profile"], item["seed"]
        require((size,seed) in (("standard",19701),("small",19724)) and item["mip"]=="limit" and
                notes["nominal"]["mip"]=="limit" and digest(plans)==item["decisions_hash"],
                "repeatability metadata")
        for scene in ("slowdown", "cluster"):
            prior = old[size, seed, scene]
            problem, durations = source.create(seed, scene, size)
            require(digest(problem) == prior["input_hash"] == item["input_hash"], "replicate inputs")
            board = Shift(problem)
            upper, _ = bound.verify(board, proof)
            money = []
            for decisions in (prior["decisions"], plans):
                values = []
                for k in (R,A):
                    choice = decisions[k]
                    require(board.nominal(choice["routes"]) == choice["nominal"] <= upper and
                            choice["ceiling"] == upper, "replicate nominal")
                    values.append(board.settle(choice["routes"], durations)["score"])
                money.append(values)
            same = plans == prior["decisions"]
            require(item["same"] is same and
                    [b-a for a,b in money] == [item["original_"+scene], item[scene]], "replicate cash")
            if not same:
                require(len(problem["jobs"])==288 and upper==10038402,
                        "replicate job count or ceiling")
                for k,nominal in ((R,9918559),(A,9879942)):
                    first, second = prior["decisions"][k]["routes"], plans[k]["routes"]
                    require([i for i,(a,b) in enumerate(zip(first,second,strict=True)) if a!=b]==[3,11]
                            and set(first[3]) - set(second[3]) == set(second[11]) - set(first[11]) == {252}
                            and set(second[3]) - set(first[3]) == set(first[11]) - set(second[11]) == {77}
                            and prior["decisions"][k]["nominal"]==plans[k]["nominal"]==nominal,
                            "replicate handover")
                if scene=="slowdown":
                    changed.append((size, seed, item["round"], money))
                else:
                    require([b-a for a,b in money]==[134657,134657], "repeat cluster result")
    require(len(experiment["rows"])==10 and len(changed)==1 and
            changed[0][:3]==("standard",19701,4), "repeatability exception")
    return changed[0][3]


def reconstruct():
    src, manifest = panel.load()
    audit = readback.verify()
    require(audit["rows"]==420 and audit["cases"]==120, "cost study count")
    old_slots = panel.rows((STUDY/"posthoc/appointments.csv").read_bytes())
    appendix = {(int(r["seed"]),r["policy"]):r for r in old_slots}
    require(len(appendix)==len(old_slots)==120, "appendix rows")
    archive = json.loads((COST/"cases.json").read_bytes())
    costs = {(x["seed"], x["scenario"]):x for x in archive["cases"]}
    require(manifest == archive["manifest_sha256"] and archive["delays"]==list(THRESHOLDS),
            "appointment_cost panel or index")
    observations = {(int(x["seed"]), x["scenario"], x["policy"]):x
                    for x in panel.rows(src["observations.csv"])}
    require(len(observations)==600, "observations")
    with ZipFile(BytesIO(src["records.zip"])) as z:
        require(len(z.namelist())==len(panel.CASES)==128, "records count")
        records = {key:panel.record(z.read("%s-%s-%s.json" % key)) for key in panel.CASES}
    scenarios = {s:{} for s in SCENES}
    totals = {k:Counter() for k in POLICIES}
    comparisons = Counter()
    expected = {}
    shared = {}
    contacts = []
    example = None
    statuses = []
    timing = panel.measurements(src["timings.csv"])
    for (size, seed, scene), obj in records.items():
        if scene == "cluster":
            twin = records[size,seed,"slowdown"]
            for field in ("input_hash","decisions_hash","problem","decisions","proof","diagnostics"):
                identical(obj[field], twin[field], "same-information pair "+field)
        p, durations = source.create(seed,scene,size)
        require((obj["profile"],obj["seed"],obj["scenario"]) == (size,seed,scene)
                and obj["notice"] == NOTICE and obj["unit"]==UNIT and p == obj["problem"]
                and digest(p)==obj["input_hash"] and digest(obj["decisions"])==obj["decisions_hash"],
                "record identity or scenario")
        if size=="small":
            require(p["cut"]==125 and p["horizon"]==360 and len(p["jobs"])==144 and
                    len(p["staff"])==12 and p["extra"]==(5 if scene in ("cluster","slowdown") else 0)
                    and {x["region"] for x in p["staff"]}==set(range(4))
                    and (scene!="absence" or (p["absent"]==[0,1,2,3] and
                         {p["staff"][i]["region"] for i in p["absent"]}==set(range(4)))),
                    "shift scope")
        board = Shift(p)
        if size=="small":
            require(expected_locked(board)==F(costs[seed,scene]["expected_locked"]), "locked points")
        ceiling, _ = bound.verify(board,obj["proof"])
        plans = dict(obj["decisions"], screen=obj["diagnostics"]["screen"])
        ledgers, scores, ev = {}, {}, {}
        slots = {}
        for k in POLICIES:
            plan = plans[k]
            routes = plan["routes"]
            require(board.nominal(routes)==plan["nominal"]<=ceiling and ceiling == plan["ceiling"]
                    and plan["gap"]==ceiling-plan["nominal"], "nominal bound")
            ledger = ledgers[k] = board.settle(routes, durations)
            if k!="screen":
                identical(ledger, obj["methods"][k], f"{seed}/{scene}/{k} saved ledger")
            scores[k] = cash(p, ledger)
            if size != "small":
                continue
            observed = observations[seed,scene,k]
            for field in ("profile","n","input_hash","decisions_hash","unit","notice"):
                require(observed[field]==str(obj[field]), "observation identity "+field)
            for field in (*FEES, "on_time","late","queued","moves","guarded","cancelled","violations","overtime"):
                require(int(observed[field])==ledger[field], "observation "+field)
            for field in ("nominal","expected","gap","ceiling","status"):
                require(observed[field]==str(plan[field]), "observation decision "+field)
            ev[k] = board.expected(routes)
            require(round(ev[k])==plan["expected"], "expected rounding")
            scores[k]["nominal"] = plan["nominal"]
            if k!="screen":
                slots[k] = check_cost(costs[seed,scene], k, ledger, board, plans, ev[k])
                _, cancelled, delayed = slots[k]
                scores[k].update(bad=len(cancelled|delayed),delay=len(delayed),cancel=len(cancelled))
                if scene=="absence":
                    row = appendix[seed,k]
                    require(row["scenario"]==scene and row["notice"]==NOTICE and
                            int(row["pending_booked"])==slots[k][0] and
                            int(row["cancelled"])==len(cancelled) and
                            int(row["delayed_over_30"])==len(delayed) and
                            int(row["later_or_cancelled"])==scores[k]["bad"] and
                            F(row["fraction_later_or_cancelled"])==F(scores[k]["bad"],slots[k][0]),
                            "posthoc appointments")
            if scene=="absence":
                totals[k].update(scores[k])
                if ceiling==plan["nominal"]:
                    statuses.append((seed,k,ceiling))
        if size != "small":
            continue
        scenarios[scene][seed] = scores
        expected[seed,scene] = ev[A]-ev[R]
        if scene=="cluster":
            common = paired_cluster(board, plans[A]["routes"],plans[R]["routes"],
                                    realized=scores[A]["score"]-scores[R]["score"])
            shared[seed] = (common["mean"],common["loss"])
        if scene!="absence":
            continue
        n, old, late = slots[R]
        count, new, delay = slots[A]
        require(n==count, "cohort")
        left, right = old|late, new|delay
        comparisons.update(denominator=n,restored=len(left-right),newly_failed=len(right-left),
                           both=len(left&right),good=n-len(left|right),
                           wins_with_more=int(scores[A]["score"]>scores[R]["score"] and len(right)>len(left)))
        contacts.append((seed, len(right-left), len(left-right)))
        if seed==19727:
            r, a = (ledgers[k]["items"] for k in (R,A))
            only = [i for i,(x,y) in enumerate(zip(r,a,strict=True)) if x["net"]!=y["net"]]
            require(only==[26] and [122,3,115,None] in p["locked"] and
                    plans[A]["routes"][11][-2:]==[29,26] and a[26]["reason"]=="guard" and
                    (r[26]["scheduled"],a[26]["scheduled"])==(11,11), "19727 mechanism")
            example = dict(ref=r[26], candidate=a[26], free=a[29]["end"], n=len(p["jobs"]),
                           locked=len(p["locked"]), active=sum(z[-1] is None for z in p["locked"]),
                           upper=ceiling, nominal=plans[A]["nominal"], gap=plans[A]["gap"],
                           points=[scores[k]["score"] for k in (R,A)])
            require(plans[R]["nominal"]==example["nominal"] and
                    r[26]["booked"]==3 and r[26]["appointment"]==230 and r[26]["due"]==480 and
                    a[29]["end_planned"]==335 and a[29]["worker"]==11 and
                    a[29]["end"] + a[26]["minutes"] + 5 == p["horizon"]+5, "19727 example")
    require(statuses==[(19730,R,2037058),(19730,"screen",2037058)] and
            records["small",19730,"absence"]["decisions"][R] ==
            records["small",19730,"absence"]["diagnostics"]["screen"], "bound matches")
    stats = {s:paired([scenarios[s][seed] for seed in SEEDS]) for s in SCENES}
    summary = json.loads(src["summary.json"])
    for s,v in stats.items():
        table = summary["scenarios"][s]["candidate_minus"][R]
        require(v["counts"] == [table[k] for k in ("wins","ties","losses")] and
                [round(v[e],6) for e in ("low","high")]==table["descriptive_ci95"] and
                round(v["mean"],6)==table["mean"], "paired statistics")
    ap = json.loads((QA/"appointments.json").read_bytes())
    q = totals[A]["bad"]-totals[R]["bad"]
    money = totals[A]["score"]-totals[R]["score"]
    require(ap["scenario"]=="absence" and ap["comparison"]=="candidate - reference" and
            ap["extra"]==q and ap["notice"]==NOTICE and F(ap["penalty_per_extra"])==F(money,q),
            "appointment threshold")
    identical(ap["counts"],dict(candidate_late=totals[A]["delay"], reference_late=totals[R]["delay"],
              failed_both=comparisons["both"], wins_with_more=comparisons["wins_with_more"],
              less=sum(a<b for _,a,b in contacts), more=sum(a>b for _,a,b in contacts),
              tie=sum(a==b for _,a,b in contacts), newly_failed=comparisons["newly_failed"],
              original_slots=comparisons["denominator"], restored=comparisons["restored"],
              score_gain=totals[A]["score"]-totals[R]["score"]), "posthoc aggregates")
    require([tuple([r[k] for k in ("seed","newly_failed","restored")]) for r in ap["rows"]]==contacts,
            "appointment comparison")
    for r in ap["rows"]:
        scores = scenarios["absence"][r["seed"]]
        require(r["net_extra"]==r["newly_failed"]-r["restored"] and
                r["score_difference"]==scores[A]["score"]-scores[R]["score"], "appointment deltas")
    corr = panel.rows((STUDY/"posthoc/correlation.csv").read_bytes())
    require(len(corr)==len(SEEDS) and [int(x["seed"]) for x in corr]==list(SEEDS), "cluster rows")
    for seed,x in zip(SEEDS,corr,strict=True):
        require(shared[seed]==(F(x["common"]),F(x["loss"])) and
                expected[seed,"cluster"]==F(x["independent"]), "cluster statistics")
    cost = calculate_extra(costs, scenarios["absence"], panel.rows((COST/"summary.csv").read_bytes()))
    require(timing["reused"]==32 and cost==240011 and money-q*14000==-47556,
            "separate cost study or reuse")
    return dict(stats=stats, total=totals, compare=comparisons, example=example,
                expected=expected, shared=shared, spill=spill(), scenarios=scenarios,
                repeats=replay_repeatability(records,src), robust=cost, manifest=manifest)
