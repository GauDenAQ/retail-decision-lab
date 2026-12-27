"""Verify the complete paired development panel without calling the author's code."""
import csv
import hashlib
import io
import json
import math
import zipfile
from collections import Counter
from statistics import fmean

from scipy.stats import t

from . import DEV, METHODS, NOTICE, SCENES, SOURCE, UNIT, encode, identical, require
from .audit import FEES, check
from .ledger import Shift
from .oracle import paired_cluster
from .posthoc import appointments

FOLDER = SOURCE / "development"
NAMES = ("records.zip","observations.csv","summary.json","timings.csv")
ORDER = ("baseline","p07","reference","screen","candidate")
METRICS = ("score gross late_fee owner_fee change_fee queue_fee on_time late queued guarded "
           "moves cancelled retained added switches wait_p50 wait_p95 peak_load_bp minutes "
           "overtime violations").split()
SUFFIX = ("nominal","expected","gap","ceiling")
CASES = [(size,seed,scene) for size in ("smoke","small","standard")
         for seed in (DEV if size=="small" else DEV[:1]) for scene in SCENES]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    raw = path.read_bytes()
    return raw if path.suffix==".zip" else raw.replace(b"\r\n",b"\n")


def record(raw):
    obj = json.loads(raw)
    require(encode(obj)+b"\n" == raw, "noncanonical JSON or duplicate key")
    return obj


def load():
    data = {name:read(FOLDER/name) for name in NAMES}
    raw = read(FOLDER/"manifest.json")
    manifest = record(raw)
    require(manifest["schema"]=="shift-assignment-development/1" and
            manifest["notice"]==NOTICE, "manifest")
    identical(manifest["records"], len(CASES), "panel size")
    require(manifest["cpu_threads"]==1 and manifest["pools"] and
            all(row["threads"]==1 for row in manifest["pools"]), "thread counts")
    identical(manifest["files"], {name:sha(content) for name,content in data.items()}, "input hashes")
    base = SOURCE.parents[1]
    # Only local project sources from an explicit list, never trust paths from a manifest.
    paths = [base/f for f in ("lab.py","requirements.lock","projects/P07/model.py","src/retail_lab/world.py")]
    paths += [*SOURCE.glob("*.py"), SOURCE/"PROTOCOL.md", SOURCE/"CONTRACT.md"]
    identical(manifest["sources"], {p.relative_to(base).as_posix():sha(read(p)) for p in paths},
              "the archive is from a different source version")
    return data, sha(raw)


def rows(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    columns = reader.fieldnames
    require(len(columns)==len(set(columns)), "duplicate field")
    return list(reader)


def measurements(raw):
    times = rows(raw)
    labels = ("prepare_s","decide_s","execute_s","audit_s","total_s","cpu_s","peak_mib")
    require(len(times)==len(CASES), "measurement count")
    for info, (size,seed,scene) in zip(times,CASES,strict=True):
        ident = dict(profile=size,seed=str(seed),scenario=scene,reuse=str(int(scene=="cluster")),
                     notice=NOTICE)
        identical({k:v for k,v in info.items() if k not in labels},ident,"case and reuse")
        values = [float(info[k]) for k in labels]
        require(all(math.isfinite(v) and v>=0 for v in values) and values[-1]>0, "invalid timing")
        require(abs(math.fsum(values[:4])-values[4])<=1e-9, "total time")
    return dict(count=len(times),reused=sum(int(q["reuse"]) for q in times),
                max_peak_mib=round(max(float(r["peak_mib"]) for r in times),4),
                all_seconds=round(math.fsum(float(q["total_s"]) for q in times),4))


def compare(a,b,path=""):
    """Allow only the precision of the six-decimal reporting convention."""
    if isinstance(b,dict):
        require(type(a) is dict and set(a)==set(b), "mapping "+path)
        for key in b:
            compare(a[key],b[key],path+"/"+key)
    elif isinstance(b,list):
        require(type(a) is list and len(a)==len(b), "list "+path)
        for key,(x,y) in enumerate(zip(a,b,strict=True)):
            compare(x,y,path+"/"+str(key))
    elif type(b) is float:
        require(type(a) in (float,int) and abs(a-b)<=0.5001e-6,
                f"summary mismatch {path} ({a} vs {b})")
    else:
        identical(a,b,path)


def contrast(values):
    require(len(values)==len(DEV)==30,"incomplete pairs")
    n = len(values)
    mean = fmean(values)
    deviation = math.sqrt(math.fsum((v-mean)**2 for v in values)/(n-1))
    half = float(t.ppf(.975,n-1))*deviation/math.sqrt(n)
    return dict(n=n,mean=mean,sd=deviation,min=min(values),max=max(values),
                worst_seed=DEV[values.index(min(values))],best_seed=DEV[values.index(max(values))],
                wins=sum(v>0 for v in values),losses=sum(v<0 for v in values),ties=values.count(0),
                descriptive_ci95=[mean-half,mean+half])


def statistics(panel):
    out = {}
    for scene in SCENES:
        sample = [panel[seed,scene] for seed in DEV]
        def pair(label="score",left="candidate",right="reference",free=None):
            def value(row):
                return row[label] + (row[free] if free else 0)
            return contrast([value(case[left])-value(case[right]) for case in sample])
        policies = {}
        for key in ORDER:
            avg = {m:fmean(obs[key][m] for obs in sample) for m in [*METRICS,*SUFFIX]}
            policies[key] = dict(mean=avg,bound_met=sum(obs[key]["gap"]==0 for obs in sample))
        out[scene] = dict(policies=policies, candidate_minus={k:pair(right=k) for k in ORDER[:-1]},
                          waived={k:pair(free=k) for k in FEES}, screen_minus_reference=pair(left="screen"),
                          on_time_difference=pair("on_time"), expected_difference=pair("expected"),
                          nominal_difference=pair("nominal"))
    return dict(schema="shift-development/1", unit=UNIT, notice=NOTICE, primary="absence",
                comparator="reference", kpi="score",seeds=list(DEV),profile="small",scenarios=out)



def details(rec, results, method):
    plan = rec["diagnostics"]["screen"] if method=="screen" else rec["decisions"][method]
    actual = results["actual"][method]
    obs = {k:rec[k] for k in ("profile","seed","scenario","n","input_hash","decisions_hash","unit")}
    obs.update({k:actual[k] for k in METRICS})
    obs.update({k:plan[k] for k in [*SUFFIX,"status"]})
    locked = len(rec["problem"]["locked"])
    assigned = locked + sum(len(r) for r in plan["routes"])
    require(assigned==rec["n"]-actual["queued"]+actual["guarded"], "planned appointments")
    return dict(obs,policy=method,assigned=assigned,locked=locked,notice=NOTICE)


def match(first,slower,observed):
    for key in ("jobs","staff","prior","locked"):
        identical(first["problem"][key],observed["problem"][key],"pre-cut "+key)
    if observed["scenario"]=="cluster":
        for key in ("input_hash","decisions_hash","problem","decisions","proof","diagnostics"):
            identical(slower[key],observed[key],"non-anticipation "+key)


def replay(data):
    observations = rows(data["observations.csv"])
    require(len(observations)==len(DEV)*len(SCENES)*len(ORDER), "observation count")
    names = [f"{profile}-{seed}-{scene}.json" for profile,seed,scene in CASES]
    position = 0
    panel, risks, predicted, cohorts = {}, {}, {}, {}
    counts = Counter()
    diagnostics = Counter()
    with zipfile.ZipFile(io.BytesIO(data["records.zip"])) as bundle:
        identical(bundle.namelist(),names,"missing, duplicate or swapped case")
        for name,(profile,seed,scene) in zip(names,CASES,strict=True):
            member = bundle.getinfo(name)
            require(0<member.file_size<=2**21 and member.compress_type==zipfile.ZIP_DEFLATED,
                    "invalid member")
            obj = record(bundle.read(member))
            identical([obj["profile"],obj["seed"],obj["scenario"]],[profile,seed,scene],"case")
            if scene=="base":
                first, slower = obj, None
            if scene=="slowdown":
                slower = obj
            match(first,slower,obj)
            journal = obj["diagnostics"]
            require(journal["seconds"]==2.0 and journal["passes"]==4,"unexpected development setting")
            statuses = dict(p07=journal["p07"],lp=journal["nominal"]["lp"],mip=journal["nominal"]["mip"])
            require("error" not in statuses.values(), "solver error")
            validated = check(obj)
            counts["checked_records"] += 1
            counts["all_method_items"] += len(METHODS)*obj["n"]
            counts["screen_items"] += obj["n"]
            counts["staff_values"] += len(obj["problem"]["staff"])
            counts["prices"] += obj["n"]
            if scene!="cluster":
                counts["planning_calls"] += 1
                for key in ("truncated","accepted","checked"):
                    counts["search_"+key] += journal["search"][key]
                for k,v in statuses.items():
                    diagnostics[k+"_"+v] += 1
            if profile!="small":
                continue
            entry = panel[seed,scene] = {}
            for k in ORDER:
                obs = entry[k] = details(obj,validated,k)
                identical(observations[position],{field:str(q) for field,q in obs.items()},
                          f"observation {position} {name} {k}")
                position += 1
            predicted[seed,scene] = {
                law:validated[law]["candidate"]-validated[law]["reference"]
                for law in ("independent","common")}
            if scene=="absence":
                cohorts[seed] = appointments(obj,validated["actual"])
            if scene=="cluster":
                schedules = obj["decisions"]
                realized = entry["candidate"]["score"]-entry["reference"]["score"]
                risk = paired_cluster(Shift(obj["problem"]),schedules["candidate"]["routes"],
                                      schedules["reference"]["routes"],realized=realized)
                require(risk["mean"]==predicted[seed,scene]["common"], "paired cluster")
                risks[seed] = risk
    computed = statistics(panel)
    compare(record(data["summary.json"]),computed)
    counts["observations"] = position
    return dict(counts=counts,solver_status=diagnostics,statistics=computed["scenarios"],
                risk=risks,predicted=predicted,panel=panel,cohorts=cohorts)

