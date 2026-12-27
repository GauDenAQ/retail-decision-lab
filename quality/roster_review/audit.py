"""Read-only validation of frozen assignments, each data stream, and full action logs."""
from io import StringIO
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import csv
import json

from . import DAYS, DELTAS, POLICIES, NOTICE, require
from .oracle import HISTORY, STAFF, convex_rank, counts, fixed, nearest, solve
from .replay import day_input, replay, stamp

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "research" / "roster_balance"
EVIDENCE = BASE / "evidence"
OLDER = ROOT / "research" / "p09_followup" / "days.csv"
METRICS = ("on_time","late_completed","backlog","p50_wait_min","p95_wait_min",
           "long_wait_count","repeat_required","repeat_done","service_min")
FIELDS = ("delta","seed","policy","early","late",*METRICS,"input_sha256","trace_sha256","notice")
POSITIONS = tuple((d,s,k) for d in DELTAS for s in DAYS for k in POLICIES)


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj
    def fail(value):
        raise ValueError("malformed number")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=fail)


def same(a,b,where):
    def data(x):
        return json.dumps(x,sort_keys=True,allow_nan=False,ensure_ascii=False,separators=(",",":"))
    require(data(a) == data(b),where)


def canonical_roster(vector):
    """The old P09 solver assigns early to the first x workers in each skill."""
    return tuple(int(STAFF[:j].count(skill) >= vector[skill]) for j,skill in enumerate(STAFF))


def exact():
    first = solve()
    required = first["optimum"],first["balanced"],first["rank"]
    require(convex_rank() == required,"different optimum in integer convex search")
    return first


def build_plans(grid, nominal):
    require(len(nominal) == 4 and all(type(n) is int for n in nominal)
            and nominal in grid["nominal"],"nominal not optimal")
    duties = dict(fixed=fixed(STAFF),roster=canonical_roster(nominal),
                  balanced=nearest(STAFF,grid["balanced"]))
    policies = {}
    for k,plan in duties.items():
        v = counts(STAFF,plan)
        covered = grid["coverage"][v]
        regrets = [r-c for r,c in zip(grid["optimum"],covered)]
        policies[k] = dict(early_counts=list(v), shifts=list(plan), coverage_units=list(covered),
                           regret_units=regrets, max_regret_units=max(regrets),
                           sum_regret_units=sum(regrets), changed_staff=sum(
                               a!=b for a,b in zip(plan,duties["fixed"])))
    return dict(notice=NOTICE,scale=100,deltas=list(DELTAS),staff=list(STAFF),
                history_units=list(map(list,HISTORY)),vectors=grid["vectors"],
                oracle_units=list(grid["optimum"]),oracle_multiplicity=list(grid["multiplicity"]),
                survivors=list(grid["frontier"]),policies=policies)


def verify_plans(grid, claims):
    # The original optimizer admits many tied vectors. Only its identity is read here.
    previous = tuple(claims["policies"]["roster"]["early_counts"])
    plans = build_plans(grid,previous)
    same(claims,plans,"plans or tie-breaking")
    return plans


def read_panel(raw):
    table = csv.DictReader(StringIO(raw.decode("utf-8")))
    require(tuple(table.fieldnames or ()) == FIELDS,"daily fields")
    rows = list(table)
    require(len(rows) == len(POSITIONS),"panel length")
    for point,row in zip(POSITIONS,rows):
        actual = tuple(row[key] for key in FIELDS[:3])
        require(actual == tuple(map(str,point)),"panel order, duplicate or missing")
    return rows


def check_zip(z):
    meta = z.infolist()
    expected = [f"{d}/{s}/{k}.json" for s in DAYS for d in DELTAS for k in POLICIES]
    require(len(meta) == len(expected) and z.namelist() == expected
            and all(0 < item.file_size < 256000 and not item.is_dir() for item in meta),
            "trace member set or size")


def one(plans, point, data, u):
    d,seed,k = point
    shifts = plans["policies"][k]["shifts"]
    trace,stats = replay(data,shifts,lambda i: u[i] < .16)
    envelope = dict(notice=NOTICE,delta=d,seed=seed,policy=k,shifts=shifts,trace=trace)
    row = dict(delta=d,seed=seed,policy=k,early=shifts.count(0),late=shifts.count(1),
               **stats,input_sha256=stamp([data,u]),trace_sha256=stamp(trace),notice=NOTICE)
    return envelope,row


def check_one(zipped, line, solution):
    envelope, expected = solution
    position = (expected["delta"],expected["seed"],expected["policy"])
    same(zipped,envelope,"not EDF or wrong state "+str(position))
    require(line == {k:str(v) for k,v in expected.items()},"KPI or digest mismatch "+str(position))


def ceiling(data, u):
    """Post-scoring only: dedicated worker every instant, no capacity conflict."""
    impossible = first_never_fit = 0
    for job,x in zip(data["jobs"],u):
        start = job["release"]
        end = start+job["minutes"]
        first_never_fit += end > 600
        if x < .16:
            end += 12+(job["minutes"]+1)//2
        impossible += end > job["due"]
    return dict(instant_upper=len(data["jobs"])-impossible,backlog_lower=first_never_fit)


def review_days(plans, folder=EVIDENCE):
    observations = read_panel((folder/"days.csv").read_bytes())
    rows = {}
    limits = {}
    cache = {}
    fingerprints = {}
    with ZipFile(folder/"traces.zip") as z:
        check_zip(z)
        for (d,s,k),line in zip(POSITIONS,observations):
            if k == POLICIES[0]:
                data,u = day_input(s,d)
                latent = stamp([u,[(j["minutes"],j["skill"],j["release"]%60) for j in data["jobs"]]])
                require(cache.setdefault(s,latent) == latent,"unpaired jobs")
            sol = one(plans,(d,s,k),data,u)
            name = f"{d}/{s}/{k}.json"
            raw = z.read(name)
            fingerprints[name] = sha256(raw).digest()
            require(sha256(raw).hexdigest() == stamp(sol[0]), "trace encoding "+name)
            saved = decode(raw)
            check_one(saved,line,sol)
            rows[d,s,k] = sol[1]
            if k == POLICIES[-1]:
                limits[d,s] = ceiling(data,u)
                for policy in POLICIES:
                    row = rows[d,s,policy]
                    require(row["on_time"] <= limits[d,s]["instant_upper"]
                            and row["backlog"] >= limits[d,s]["backlog_lower"],"physical screen")
    members = sha256()
    for s in DAYS:
        for d in DELTAS:
            for k in POLICIES:
                name = f"{d}/{s}/{k}.json"
                members.update(name.encode("ascii")+b"\0"+fingerprints[name])
    return rows,limits,members.hexdigest()


def check_old(rows):
    with OLDER.open(encoding="utf8",newline="") as src:
        legacy = list(csv.DictReader(src))
    expected = {(d,s,k) for d in (-2,0) for s in DAYS for k in ("fixed","roster")}
    seen = set()
    for row in legacy:
        if row["policy"] not in ("fixed_edf","roster_edf"):
            continue
        point = {"normal":0,"early":-2}[row["scenario"]],int(row["seed"]),row["policy"][:-4]
        require(point in expected and point not in seen,"unknown or duplicate historical day")
        seen.add(point)
        for key,value in row.items():
            if key not in ("policy","scenario"):
                require(str(rows[point][key]) == value,
                        f"prior {point} changed {key}, review before reporting comparability")
    require(seen == expected,"incomplete earlier evidence")
    return len(seen)


PROTOCOL = "eeecfdfb6cc97def8cce10980a8a12c45aa3ffeab835afce6ded48c73193bdbf"
OLDER_DAYS = "e5bddc2cd15e1ce2d0c029f194d19eb96ece80c544ba17ba5390e20b48537b5f"
SOURCE = "387d12d86a17995580d825518b081bc7a8724f52cf39988ac73a1c5ce3b85424"


def lf(path):
    return path.read_bytes().replace(b"\r\n",b"\n")


def pin(path):
    return sha256(lf(path)).hexdigest()


def inputs():
    files = [ROOT/"lab.py", ROOT/"requirements.lock", *sorted((ROOT/"configs").glob("*.json")),
             *sorted((ROOT/"src"/"retail_lab").glob("*.py")),
             *sorted((ROOT/"projects"/"P09").glob("*.py"))]
    code = sha256()
    for path in files:
        code.update(path.relative_to(ROOT).as_posix().encode()+b"\0")
        code.update(lf(path))
    require(pin(BASE/"PROTOCOL.md") == PROTOCOL and pin(OLDER) == OLDER_DAYS
            and code.hexdigest() == SOURCE, "public experiment pin changed")
    scripts = ("__init__.py","__main__.py","archive.py","certificate.py",
               "policy.py","experiment.py","report.py")
    return dict(protocol_sha256=PROTOCOL,source_hash=SOURCE,
                previous={n:pin(OLDER.parent/n) for n in ("days.csv","summary.json","trace.py")},
                scripts={n:pin(BASE/n) for n in scripts})


def manifest(members, original, folder=EVIDENCE):
    require(inputs() == original,"source changed while reviewing")
    texts = {name:pin(folder/name) for name in ("days.csv","plans.json","summary.json")}
    expected = dict(notice=NOTICE,schema="roster_balance/1",**original,seeds=list(DAYS),
                    deltas=list(DELTAS),policies=list(POLICIES),traces=len(POSITIONS),
                    members_sha256=members,text_sha256_lf=texts)
    same(decode((folder/"manifest.json").read_bytes()),expected,"manifest and code provenance")
    return expected
