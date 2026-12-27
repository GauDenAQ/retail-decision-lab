"""Structural, operational and capacity controls. Never echo raw values or keys."""
from collections import Counter, defaultdict
import json

from .source import TIMES, SCHEMA, damage, elapsed, generate
from .snapshot import freeze, read_only
from .verify import require

COLUMNS = {
    "jobs": {"id", "release", "due", "skill", "minutes"},
    "staff": {"id", "skill", "start", "end", "pause", "resume"},
    "visits": {"id", "attempt", "ready", "worker", "start", "end", "returned"},
}
HEAD = {"schema", "source", "opened", "closed", "calendar", *COLUMNS}


def as_bytes(batch):
    return json.dumps(batch, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("utf8")


def context_image(history, flags):
    require(type(flags) is tuple and len(flags) == 750 and all(type(x) is bool for x in flags))
    require(type(history) is list and len(history) == 3 and all(
        type(row) is list and len(row) == 10 and
        all(type(x) is float and x > 0 for x in row) for row in history))
    return freeze([history, list(flags)])


def validate(batch, request, *, context=None):
    """The caller cannot supply a comparison table, even as a duplicate of batch."""
    trusted, history, flags = generate(request)
    if context is not None:
        require(context_image(history, flags) == context)
    counts = Counter()
    affected = {name: set() for name in ("header", *COLUMNS)}

    def mark(table, row, code):
        affected[table].add(row)
        counts[table+"."+code] += 1

    def result(normal=None):
        return dict(errors=dict(sorted(counts.items())), affected={k: len(v) for k, v in affected.items()},
                    rows={k: len(batch[k]) if type(batch) is dict and type(batch.get(k)) is list else 0
                          for k in COLUMNS}), normal

    if type(batch) is not dict or set(batch) != HEAD:
        mark("header", 0, "fields")
        return result()
    try:
        matched = as_bytes(batch) == as_bytes(trusted)
    except (TypeError, ValueError, RecursionError, OverflowError):
        matched = False
    if not matched:
        mark("header", 0, "source_mismatch")
    if (batch["source"] != "P09-SYNTHETIC" or batch["schema"] != SCHEMA or
            batch["calendar"] not in ("night", "studio")):
        mark("header", 0, "version")
    try:
        if (elapsed(batch["opened"]), elapsed(batch["closed"])) != (0, 600):
            mark("header", 0, "window")
    except (ValueError, OverflowError):
        mark("header", 0, "timestamp")
    expected_n = len(trusted["staff"])
    for table, bound in (("jobs", 750), ("staff", expected_n), ("visits", None)):
        if type(batch[table]) is not list or len(batch[table]) > 1600:
            mark("header", 0, "table")
            return result()
        if ((bound is not None and len(batch[table]) != bound)
                or (bound is None and not 750 <= len(batch[table]) <= 1500)):
            mark("header", 0, table+"_count")
    parsed = {key: {} for key in COLUMNS}
    indices = {key: {} for key in COLUMNS}
    for table, fields in COLUMNS.items():
        for n, row in enumerate(batch[table]):
            if type(row) is not dict or set(row) != fields:
                mark(table, n, "fields")
                continue
            item = row.copy()
            try:
                for key in TIMES[table]:
                    if key in ("pause", "resume") and item[key] is None:
                        continue
                    if table == "visits" and key in ("start", "end") and item[key] is None:
                        continue
                    item[key] = elapsed(item[key])
            except (ValueError, OverflowError):
                mark(table, n, "timestamp")
                continue
            k = item["id"]
            limit = expected_n if table == "staff" else 750
            if type(k) is not int or not 0 <= k < limit:
                mark(table, n, "id")
                continue
            if table == "visits":
                if type(item["attempt"]) is not int or item["attempt"] not in (0, 1):
                    mark(table, n, "attempt")
                    continue
                k = (k, item["attempt"])
            if k in parsed[table]:
                mark(table, n, "duplicate")
                mark(table, indices[table][k], "duplicate_original")
                continue
            if table == "jobs":
                r, due, skill, m = (item[x] for x in ("release", "due", "skill", "minutes"))
                if not 0 <= r < 600 or due not in {min(600, r+d) for d in (60, 90, 120, 180)}:
                    mark(table, n, "window")
                if type(skill) is not int or skill not in range(3):
                    mark(table, n, "skill")
                    continue
                if type(m) is not int or m-20-10*skill not in (-10, -5, 0, 5, 10):
                    mark(table, n, "duration")
                    continue
            if table == "staff":
                skill, s = item["skill"], item["start"]
                if type(skill) is not int or skill != (3, 0, 1, 2)[k % 4]:
                    mark(table, n, "skill")
                    continue
                if s != 240*((skill+k//4) % 2) or item["end"] != s+360:
                    mark(table, n, "shift")
                pause = s+150+15*((k//4) % 4)
                required = (pause, pause+15) if batch["calendar"] == "night" else (None, None)
                if (item["pause"], item["resume"]) != required:
                    mark(table, n, "break")
                    continue
            if table == "visits":
                j, s, e, returned = (item[x] for x in ("worker", "start", "end", "returned"))
                pending = j is s is e is returned is None
                if not pending and (type(j) is not int or s is None or e is None
                                    or type(returned) is not bool):
                    mark(table, n, "partial")
                    continue
            parsed[table][k] = item
            indices[table][k] = n
    jobs, people, visits = (parsed[k] for k in COLUMNS)
    occupancy = defaultdict(list)
    for i in jobs:
        if (i, 0) not in visits:
            mark("jobs", indices["jobs"][i], "no_initial")
    for (i, step), v in visits.items():
        n = indices["visits"][i, step]
        if i not in jobs:
            mark("visits", n, "orphan_job")
            continue
        q = jobs[i]
        if step:
            prev = visits.get((i, 0))
            if not prev or not prev["returned"] or v["returned"]:
                mark("visits", n, "rework_chain")
            elif v["ready"] != prev["end"]+12:
                mark("visits", n, "rework_ready")
        else:
            if v["returned"] and (i, 1) not in visits:
                mark("visits", n, "missing_rework")
            if v["ready"] != q["release"]:
                mark("visits", n, "initial_ready")
        if v["worker"] is None:
            continue
        j, s, end = v["worker"], v["start"], v["end"]
        if j not in people:
            mark("visits", n, "orphan_worker")
            continue
        worker = people[j]
        required = (q["minutes"]+1)//2 if step else q["minutes"]
        if end-s != required:
            mark("visits", n, "duration")
        if s < v["ready"]:
            mark("visits", n, "premature")
        if not worker["start"] <= s < end <= worker["end"]:
            mark("visits", n, "outside_shift")
        if worker["skill"] not in (3, (q["skill"]+step) % 3):
            mark("visits", n, "skill")
        if worker["pause"] is not None and s < worker["resume"] and end > worker["pause"]:
            mark("visits", n, "break")
        occupancy[j].append((s, end, n))
    for rows in occupancy.values():
        stop, owner = -1, None
        for start, end, n in sorted(rows):
            if owner is not None and start < stop:
                mark("visits", n, "overlap")
                mark("visits", owner, "overlap_other")
            if stop < end:
                stop, owner = end, n
    if counts:
        return result()
    return result({name: [data[k] for k in sorted(data)] for name, data in parsed.items()})


def capacity(normal):
    """Demand and supply are minutes. Flex workers counted once per subset."""
    demand = [[0]*3 for _ in range(10)]
    supply = [[0]*4 for _ in range(10)]
    for q in normal["jobs"]:
        demand[q["release"]//60][q["skill"]] += q["minutes"]
    for p in normal["staff"]:
        for t in range(p["start"], p["end"]):
            if p["pause"] is None or not p["pause"] <= t < p["resume"]:
                supply[t//60][p["skill"]] += 1
    checks = []
    for mask in range(1, 8):
        selected = [k for k in range(3) if mask & (1 << k)]
        need = sum(d[k] for d in demand for k in selected)
        avail = sum(s[k] for s in supply for k in selected+[3])
        checks.append(dict(skills=selected, demand_min=need, capacity_min=avail,
                           deficit_min=max(0, need-avail)))
    hourly = [dict(hour=h, demand_min=sum(d), capacity_min=sum(s),
                   excess_min=max(0, sum(d)-sum(s))) for h, (d, s) in enumerate(zip(demand, supply))]
    return dict(subsets=checks, hourly=hourly, peak_hours=sum(x["excess_min"] > 0 for x in hourly),
                insufficient=any(c["deficit_min"] for c in checks))


def check_capacity(accepted, load_image):
    """Independent interval intersections, not the minute counters in capacity()."""
    normal = json.loads(accepted)
    people, jobs = normal["staff"], normal["jobs"]
    def available(p, lo=0, hi=600):
        shift = max(0, min(hi, p["end"])-max(lo, p["start"]))
        rest = 0 if p["pause"] is None else max(0, min(hi, p["resume"])-max(lo, p["pause"]))
        return shift-rest

    hourly, subsets = [], []
    for hour in range(10):
        lo, hi = 60*hour, 60*hour+60
        need = sum(q["minutes"] for q in jobs if lo <= q["release"] < hi)
        supply = sum(available(p, lo, hi) for p in people)
        hourly.append(dict(hour=hour, demand_min=need, capacity_min=supply,
                           excess_min=max(0, need-supply)))
    for skills in ([0], [1], [0, 1], [2], [0, 2], [1, 2], [0, 1, 2]):
        need = sum(q["minutes"] for q in jobs if q["skill"] in skills)
        supply = sum(available(p) for p in people if p["skill"] == 3 or p["skill"] in skills)
        subsets.append(dict(skills=skills, demand_min=need, capacity_min=supply,
                            deficit_min=max(0, need-supply)))
    require(load_image == freeze(dict(subsets=subsets, hourly=hourly,
            peak_hours=sum(bool(x["excess_min"]) for x in hourly),
            insufficient=any(x["deficit_min"] > 0 for x in subsets))))


def prepare(request):
    batch, history, flags = generate(request)
    context = context_image(history, flags)
    if request.fixture == "dirty":
        damage(batch)
    quality, normal = validate(batch, request, context=context)
    accepted = freeze(normal)
    quality = json.loads(freeze(quality))
    load_image = None if normal is None else read_only(capacity, accepted)
    if normal is not None:
        check_capacity(accepted, load_image)
    load = None if load_image is None else json.loads(load_image)
    require(freeze(normal) == accepted and context_image(history, flags) == context)
    original_history, original_flags = json.loads(context)
    status = "BLOCK_DATA" if normal is None else "BLOCK_LOAD" if load["insufficient"] else "READY"
    return (dict(status=status, quality=quality, load=load), json.loads(accepted),
            original_history, tuple(original_flags))
