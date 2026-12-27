"""Post-measure scaling arithmetic only. Does not generate offers or run a solver."""
from statistics import median
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
PIN = "82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373"


def forecast():
    blob = (HERE/"plans.json").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(blob).hexdigest()!=PIN:
        raise ValueError("plan snapshot")
    manifest = json.loads(blob)
    samples = []
    for case in manifest["cases"]:
        r = json.loads((HERE/(case["name"]+".json")).read_bytes())
        if r["plan_sha256"]!=case["sha256"] or r["name"]!=case["name"]:
            raise ValueError("measurement case")
        samples.append((case["plan"]["n"],r))
    def metric(r,k):
        if k=="both_s":
            return r["run"]["wall_s"]+r["check"]["wall_s"]
        if k=="cpu_s":
            return r["run"]["cpu_s"]+r["check"]["cpu_s"]
        if k=="mib":
            return r["bytes"]/2**20
        return r[k]["wall_s"]
    def extrapolate(n,field):
        rates = [(size,metric(r,field)/size) for size,r in samples]
        return [round(n*rate,4) for rate in (
            min(v for s,v in rates),median(v for s,v in rates if s==20000),
            median(v for s,v in rates if s==50000),max(v for s,v in rates))]
    out = []
    peak = max(r[k]["peak_mib"] for _,r in samples for k in ("run","check"))
    lp = median(r["run"]["lp_s"] for s,r in samples if s==50000)
    for n in (10**5,10**6,10**7):
        b = n//10000
        row = {k:extrapolate(n,k) for k in ("run","check","both_s","cpu_s","mib")}
        t = b/5
        row.update(n=n,blocks=b,records=2*b+3,
                   both_if_quadratic_lp_s=round(row["both_s"][2]+lp*(t*t-t),3),
                   planning_mib=round(peak+max(0,b-5)*.25,3))
        out.append(row)
    return dict(disclaimer=manifest["disclaimer"],plans_sha256=PIN,projected_only=True,
                order=["min_rate","median20k","median50k","max_rate"],rows=out)


if __name__=="__main__":
    print(json.dumps(forecast(),ensure_ascii=False,allow_nan=False,indent=2))
