"""Strict JSON, and a read-only P12 run verifier with separate role checks."""

from hashlib import sha256
import json
import math
from pathlib import Path

from quality.trial_review.p12 import NOTICE, expected_data, inspect, menu, require, validate

HERE=Path(__file__).resolve().parent
ORDER=["baseline","neyman","interim","solve"]


def unique(items):
    out=dict(items)
    require(len(out)==len(items),"duplicate JSON key")
    return out


def invalid(token):
    raise ValueError("invalid JSON number "+token)


def parse(raw):
    obj=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique,parse_constant=invalid)
    json.dumps(obj,allow_nan=False)  # 1e999 is a float overflow, not a parse_constant
    return obj


def load(path,limit=65536):
    require(path.is_file() and not path.is_symlink(),"missing or linked "+path.name)
    with path.open("rb") as f:
        data=f.read(limit+1)
    require(len(data)<=limit,"oversized "+path.name)
    return data


def one(raw):
    require(len(raw)<=65536,"oversized request")
    request=parse(raw)
    require(type(request) is dict and request.pop("disclaimer",NOTICE)==NOTICE
            and set(request)=={"data","decision","cfg"},"request fields")
    return inspect(**request)


def compare(a,b,label="record",tol=1e-8):
    """Exact fields, counts and nullable types. Absolute tolerance only on real values."""
    if type(b) is dict:
        require(type(a) is dict and set(a)==set(b),label+" keys")
        for k in b:
            compare(a[k],b[k],label+"."+k,tol)
    elif type(b) in (list,tuple):
        require(type(a) in (list,tuple) and len(a)==len(b),label+" length")
        for j,(x,y) in enumerate(zip(a,b)):
            compare(x,y,label+"."+str(j),tol)
    elif type(b) is float:
        require(type(a) in (int,float) and math.isfinite(a) and abs(a-b)<=tol,label)
    else:
        require(type(a) is type(b) and a==b,label)


def role(data,decision,cfg,name):
    cert=inspect(data,decision,cfg)
    require(name in ORDER,"unknown role")
    if name=="solve":
        require(decision["status"]=="OPTIMAL","solve must certify optimality")
    else:
        require(decision["status"]=="FEASIBLE","unexpected comparator status")
        # Rebuild the V1 circular order. Use its exact floating priority for ties.
        p=validate(data,cfg)
        looks=2 if name=="interim" else 1
        choices=[sorted(k for k in menu(data,p,g) if k[1] in (0,looks)) for g in range(3)]
        idx=[0]*3
        left=p["budget_k"]
        while True:
            order=[]
            for g,items in enumerate(choices):
                j=idx[g]
                if j+1>=len(items):
                    continue
                step=(items[j+1][0]-items[j][0])*(g+1)+(items[j+1][2]-items[j][2])*(4+2*g)
                w=1.
                if name=="neyman":
                    cost=g+1+(4+2*g)/max(data["capacity"][g],1)
                    w=data["traffic"][g]*data["sd"][g]/math.sqrt(cost)
                if step<=left:
                    order.append((w/(j+1),-g,step))
            if not order:
                break
            _,negative,step=max(order)
            idx[-negative]+=1
            left-=step
        keys=[(r["pairs"],r["looks"],r["days"]) for r in decision["rows"]]
        require(keys==[group[i] for group,i in zip(choices,idx)],"wrong method "+name)
    return cert


def command(meta,cfg):
    from projects.P12 import model
    from retail_lab.engine import config
    seed=meta["seed"]
    require(type(seed) is int and 0<=seed<2**31,"seed")
    require(meta["project"]=="P12" and meta["disclaimer"]==NOTICE,"wrong project")
    require(meta["methods"]==ORDER and set(meta["decisions"])==set(ORDER),"method names")
    argv=meta["command"]
    require(type(argv) is list and argv[:8]==["python","lab.py","run","P12","--profile",
            cfg["profile"],"--seed",str(seed)] and len(argv)%2==0,"recorded invocation")
    params={}
    for i in range(8,len(argv),2):
        require(argv[i]=="--set" and type(argv[i+1]) is str,"parameter")
        k,raw=argv[i+1].split("=",1)
        require(k not in params,"duplicate parameter")
        params[k]=float(raw)
    compare(cfg,config(model,cfg["profile"],params),"configuration",0.)
    require(type(meta["exit_code"]) is int and type(meta["n"]) is int,"manifest numbers")


def run_folder(folder):
    """For one completed engine.execute P12 folder, never for a batch."""
    from retail_lab import engine
    from retail_lab.world import make_world
    from projects.P12 import model

    names=["run_manifest","config","input","metrics","validator","test_report",*ORDER]
    files=[n+".json" for n in names]+["integrity.sha256","command.log"]
    raw={f:load(folder/f) for f in files}
    records={n:parse(raw[n+".json"]) for n in names}
    meta,cfg,data=(records[n] for n in ("run_manifest","config","input"))
    command(meta,cfg)
    # Match the complete success record emitted by engine.execute, not just a
    # truthy status. The engine's standalone pytest suite is a separate step.
    compare(records["test_report"],dict(
        checks=["saved decisions","forecast and feasibility","input immutability",
                "finite paired scores"],
        test_suite="separate pytest run",passed=True),"test_report")
    require("error" not in meta,"conflicting manifest error")
    require(raw["command.log"].replace(b"\r\n",b"\n").decode("utf8")==
            " ".join(meta["command"])+"\nexit=0","command log")
    validate(data,cfg)
    # Only fixed method names may reach the legacy reader.
    native=engine.audit_files(folder)
    require(native["violations"]==0,"legacy checks "+str(native["issues"])[:160])
    compare(records["validator"],native,"validator",0.)
    w,truth=make_world(cfg["n"],meta["seed"])
    d=expected_data([int((w["segment"]==i).sum()) for i in range(3)],cfg["effect_scale"])
    compare(data,d,"seed input",0.)
    methods={k:role(data,records[k],cfg,k) for k in ORDER}
    report=records["metrics"]
    require(report["project"]=="P12" and report["disclaimer"]==NOTICE
            and report["unit"]==model.UNIT and report["title"]==model.TITLE
            and report["kpi"]==model.KPI and set(report["methods"])==set(ORDER)
            and type(report["violations"]) is int and not report["violations"],"metric labels")
    scores={}
    for k in ORDER:
        decision=records[k]
        result=model.evaluate(data,decision,truth,cfg)
        result.update({f:decision[f] for f in ("objective","bound","gap","status")})
        elapsed=meta["timing_s"][k]
        require(type(elapsed) in (float,int) and elapsed>=0,"runtime")
        result["runtime_s"]=elapsed
        compare(report["methods"][k],result,"metrics."+k)
        scores[k]=result["kpi"]
    delta=scores["solve"]-scores["baseline"]
    compare(report["delta"],delta,"delta")
    pct=100*delta/scores["baseline"] if scores["baseline"]>0 else None
    compare(report["delta_pct"],pct,"delta_pct")
    require(all(load(folder/f)==raw[f] for f in files),"run changed during review")
    return dict(disclaimer=NOTICE,project="P12",seed=meta["seed"],methods=methods,
                verified=True,score_k=scores,delta_k=delta,
                input_hash=sha256(raw["input.json"]).hexdigest())

