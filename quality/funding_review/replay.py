"""Verification of submitted decisions and all path-level summaries by cohort."""
import numpy as np
from .inputs import (MENU,METHODS,SCENES,NOTICE,cohort,digest,fields,check)
from .flows import observations,settle
from .pricing import books,fixed_bounds,certificate

BASE_FIELDS = ("score_k","bucket_score_k","contacts","days_short","gap_k","breach_rate",
               "timing_k","reserved_k","tail90_k","bridge_k")
BRIDGE_FIELDS = ("score_k","gap_k","days_short","breach_rate","shortage_k_days")


def compare(actual,expected,where="",tol=1e-7):
    if isinstance(expected,dict):
        fields(actual,expected)
        for key,v in expected.items():
            compare(actual[key],v,where+"/"+key,tol)
    elif isinstance(expected,list):
        check(type(actual) is list and len(actual)==len(expected),where)
        for x,y in zip(actual,expected):
            compare(x,y,where,tol)
    elif isinstance(expected,(float,np.floating)):
        check(type(actual) in (float,int) and abs(actual-expected)<=tol,
              f"{where}: {actual} vs {expected}")
    else:
        check(type(actual) is type(expected) and actual==expected,where)


def validate(seed,a,m,bridge):
    fields(a,["seed","n","eligible","input_sha256","decision_sha256","total_k","decisions",
              "base_organic_6m","certificate","scenarios","notice"])
    fields(m,["seed","input_sha256","plans","base","verification","notice"])
    fields(bridge,["seed","methods","keep_k_days","notice"])
    for record in (a,m,bridge):
        compare(record["seed"],seed,"seed")
        compare(record["notice"],NOTICE,"notice")
    p,truth = cohort(seed)
    check(a["input_sha256"]==m["input_sha256"]==p.signature(),"wrong input")
    compare(a["n"],8000)
    compare(a["eligible"],len(p.ids))
    compare(a["total_k"],p.P)
    check(a["decision_sha256"]==digest(a["decisions"]),"decision hash")
    fields(a["decisions"],METHODS)
    fields(m["plans"],MENU)
    fields(m["verification"],MENU)
    fields(a["scenarios"],SCENES)
    ids = {}
    for k,plan in a["decisions"].items():
        fields(plan,["masks","rows","forecast_k"])
        check(type(plan["masks"]) is list,"missing masks")
        ids[k] = p.columns(plan["rows"],plan["masks"])
    check(not ids["keep"] and ids["uniform"]==p.uniform(),"benchmark")
    for k,plan in m["plans"].items():
        fields(plan,["rows","objective","price"])
        ids[k+"Full"] = p.columns(plan["rows"])
    return p,truth,ids


def forecasts(p,ids,a,m):
    models = books(p)
    for k in METHODS:
        compare(a["decisions"][k]["forecast_k"],
                {name:model.objective(ids[k]) for name,model in models.items()},k)
    count,bounds = fixed_bounds(p,models)
    compare(a["certificate"],dict(valid=count,bounds_k=bounds,max_abs_error_k=0.))
    for k,best in bounds.items():
        check(abs(models[k].objective(ids[k])-best)<1e-7,"not optimal "+k)
    for k in MENU:
        plan,proof = m["plans"][k],m["verification"][k]
        fields(proof,["examined","split_examined","grid_gain_k","envelope_k"])
        actual = models[k].objective(ids[k+"Full"])
        compare(plan["objective"],actual)
        n,upper,best = certificate(models[k],p,plan["price"],actual,ids[k+"Full"])
        compare(proof["envelope_k"],upper)
        compare(proof["grid_gain_k"],actual-bounds[k])
        compare(proof["split_examined"],n)
        check(type(proof["examined"]) is int and 0<proof["examined"]<=n
              and best>=bounds[k]-1e-7,"invalid menu search")
    return count


def replay(seed,a,m,bridge):
    p,truth,ids = validate(seed,a,m,bridge)
    count = forecasts(p,ids,a,m)
    panel,other,wide,short,base_paths = {},{},{},{},{}
    mc = {}
    max_error = 0.
    for rho,state in observations(p,truth):
        for scene,(_,r,_,_) in SCENES.items():
            if rho!=r:
                continue
            panel[scene] = {}
            paths = {}
            for k,chosen in ids.items():
                full = k.endswith("Full")
                if full and scene!="base":
                    continue
                values,alt,area,path = settle(p,chosen,state,scene)
                paths[k] = path
                if not full:
                    panel[scene][k] = values
                if scene=="base":
                    base_paths[k] = path
                    if not full:
                        other[k] = alt
                    if k=="keep":
                        # Exact no-offer integral over [12,24), [24,92), [92,194), [194,389).
                        exact = int(p.A.sum())*(28*12+50*68+32*102+2*195)/100000
                        check(abs(area-exact)<4e-6,"no-offer integral")
                        compare(bridge["keep_k_days"],exact,"keep area",2e-6)
                    if full or k in MENU:
                        name = k[:-4] if full else k+"20"
                        wide[name] = {f:values[f] for f in BASE_FIELDS}
                        short[name] = {f:values[f] for f in BRIDGE_FIELDS[:-1]}
                        short[name]["shortage_k_days"] = area
                if scene=="lag":
                    check(np.all(path<=base_paths[k]+1e-7),"delay gain")
                    for f in ("bucket_score_k","bonus_k","internal_cost_k","contact_k"):
                        check(abs(values[f]-panel["base"][k][f])<1e-7,"delay changed cost")
                if scene=="late":
                    check(values["breach_rate"]==1 and values["gap_k"]>=.002*p.P-1e-6,
                          "late terminal deficit")
            for suffix in (("","Full") if scene=="base" else ("",)):
                delta = paths["dated"+suffix]-paths["bucket"+suffix]
                paired = (delta[:128]+delta[128:])/2
                mc[scene+suffix] = paired.var(ddof=1)/128
            compare(a["scenarios"][scene],panel[scene],scene)
            max_error = max(max_error,max(abs(a["scenarios"][scene][k][f]-x)
                            for k,row in panel[scene].items() for f,x in row.items()))
    compare(a["base_organic_6m"],other,"organic")
    compare(m["base"],wide,"menu")
    compare(bridge["methods"],short,"bridge",1e-6)
    return dict(seed=seed,principal=p.P,valid=count,scenes=panel,alt=other,menu=wide,short=short,
                equal=ids["dated"]==ids["bucket"],max_error=max_error,mc=mc)
