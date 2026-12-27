"""Validated inputs for the P04 document. No optimizer or trial execution."""
import ast
import csv
import io
import json
import math
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import fmean, median, stdev

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
E = HERE.parent / "evidence"
TRIAL = ROOT / "research/reserve_trial"
Q = ROOT / "quality"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SUMMARY = "8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f"
CSV = "0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af"
A, B = "scalar", "conditional"
SCENES = ("base","shift","reversal")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def near(a,b):
    require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8), f"Sai lệch {a} / {b}")


def raw(path, key):
    data = path.read_bytes().replace(b"\r\n",b"\n")
    require(sha256(data).hexdigest()==key, f"Sai phiên bản {path.name}")
    return data


def tail(k,n,p):
    # Lower binomial tail by term recurrence.
    term = (1-p)**n
    total = term
    for j in range(k):
        term *= (n-j)*p/((j+1)*(1-p))
        total += term
    return total


def tcdf(t, df):
    # Substitute t = sqrt(df)*tan(theta). Here df = 999.
    def integral(angle):
        v = angle
        c, s = math.cos(angle), math.sin(angle)
        for k in range(2, df, 2):
            v = (s*c**(k-1)+(k-1)*v)/k
        return v
    require(df%2==1,"Cần bậc tự do lẻ")
    return .5 + integral(math.atan(t/math.sqrt(df)))/(2*integral(math.pi/2))


S = json.loads(raw(E/"summary.json",SUMMARY))
M, D, G, P = S["methods"], S["paired"], S["gates"], S["primary"]
N = P["n"]
require(N==1000 and S["disclaimer"]==NOTICE, "Sai lô")
manifest = json.loads((E/"manifest.json").read_bytes())
require(manifest==S["manifest"] and manifest["mode"]=="trial", "Sai chế độ")
plan = json.loads(raw(E/"reserve-plan.json", manifest["plan_sha256"]))
lock = json.loads(raw(TRIAL/"FREEZE.json", manifest["lock_sha256"]))
model = ast.parse(raw(ROOT/"projects/P04/model.py",lock["sources_sha256_lf"]["projects/P04/model.py"]).decode())
defaults = next(x.value for x in model.body if isinstance(x,ast.Assign) and
                any(isinstance(v,ast.Name) and v.id=="DEFAULTS" for v in x.targets))
cfg = {kw.arg:ast.literal_eval(kw.value) for kw in defaults.keywords}
require(len(plan)==len(set(plan))==N and lock["size"]==N and manifest["n"]==N
        and lock["plan_sha256"]==manifest["plan_sha256"] and lock["runtime"]==manifest["runtime"], "Khóa lô")
protocol = raw(TRIAL/"PROTOCOL.md","6bb68e1b1aeb588a846377da14d26659ad51cea08ad39bab9687a37ead05b456").decode()
require("C = 165.000" in protocol and "51.150" in protocol and "3.000 hồ sơ" in protocol,"Điều kiện")
finite = json.loads(raw(Q/"reserve_finite/evidence.json","7bdd78482e3c88bb25990b23a5a967b3ade9666619695819ac547dbc1a957f07"))
observed = json.loads(raw(Q/"reserve_portability/observed.json","5904c6805cf2f32ca22946a75f0e42fefc517128b24f621ca8db49df20fd0d5f"))
history = (Q/"reserve_portability/README.md").read_text(encoding="utf-8")
require(all(str(v) in history for v in (observed["workflow_run"],52081182508,52081801232,"Haswell")), "Diễn tập")
jobs = {os:r["records"] for os,r in observed["jobs"].items()}
require(all(len(t)==10 for t in jobs.values()), "Diễn tập")
case = max(jobs["Ubuntu"],key=lambda x:x["detail"]["max_score_diff_k"])
checks = json.loads(raw(HERE/"checks.json","03ea03053cd32aebc07dad1aa189a69bc0d2d8cf40c2eab060c3380fbc9450a8"))
execution = [json.loads(r) for r in raw(E/"reserve-execution.jsonl","0c00b7f98f1e4dbc8395f28c53ebb1e6e25c8a68a3f24d2414a514cbb5b44cb7").splitlines()]
require(all(type(i) is int and 100000000 <= i < 2100000000 for i in plan), "Miền mã")
require(set(checks)=={"origin","proof","strict"} and len({x["start"][:19] for x in checks.values()})==1, "Mốc kiểm")
cursor = 0
for batch in execution:
    require(batch["before"]==cursor and batch["committed"]==cursor+len(batch["seed_times_s"])
            and batch["complete"]==(batch["committed"]==N) and batch["mode"]=="trial","Nhật ký đứt")
    cursor = batch["committed"]
require(cursor==N and batch["tail_sha256"]==S["tail_sha256"] and batch["summary_sha256"]==SUMMARY,"Đuôi")
for name,obj in checks.items():
    rec = obj["report"]
    require(obj["exit"]==0 and rec["tail_sha256"]==S["tail_sha256"] and rec["disclaimer"]==NOTICE
            and rec.get("summary_sha256",rec.get("summary_file_sha256"))==SUMMARY
            and datetime.fromisoformat(obj["start"][:19])>datetime.fromisoformat(batch["captured"][:19]), name)
proof,origin,strict = [checks[n]["report"] for n in ("proof","origin","strict")]
require(proof["csv_sha256"]==CSV and proof["count_plans"]==origin["ladder_checks"]==43*N
        and origin["historical_checks"]==5*N and strict["replay"] and strict["n"]==proof["records"]==N
        and proof["ledgers"]==90*N and proof["outward"] and proof["gates"]["passed"],"Ba biên bản")
rows = {name:[] for name in M}
for r in csv.DictReader(io.StringIO(raw(E/"scores.csv",CSV).decode("utf8"))):
    name, i = r.pop("method"), int(r.pop("index"))
    require(i==len(rows[name])+1 and int(r.pop("seed"))==plan[i-1] and r.pop("disclaimer")==NOTICE
            and set(r)==set(M[name]), "Sai cặp")
    row = {k:float(v) for k,v in r.items()}
    require(all(map(math.isfinite,row.values())) and row["event"] in (0,1) and row["fallback"] in (0,1)
            and row["reviews_count"]<=60 and row["plan_el_k"]<=15000+1e-7
            and row["plan_capital_k"]<=165000+1e-7, "Vi phạm sổ")
    near(row["reserve_pct"],100*(1-row["plan_capital_k"]/165000))
    near(row["fee_k"],.02*(165000-row["plan_capital_k"]))
    for k in SCENES:
        near(row[k],row[k+"_net_k"]-row["fee_k"]-row[k+"_shortfall_k"])
    near(row["score"],fmean(row[k] for k in SCENES))
    near(row["score"],row["avg_net_k"]-row["fee_k"]-row["avg_shortfall_k"])
    near(row["wide_score"],fmean(row[k+"_wide"] for k in SCENES))
    near(row["weight0"],(row["base"]+row["reversal"])/2)
    near(row["weight50"],(row["weight0"]+row["shift"])/2)
    near(row["penalty0"],row["score"]+row["avg_shortfall_k"])
    near(row["penalty2"],row["score"]-row["avg_shortfall_k"])
    rows[name].append(row)
require(len(M)*N==proof["csv_rows"],"Kích thước CSV")
for name,items in rows.items():
    require(len(items)==N,"Thiếu phương pháp")
    for k,v in M[name].items():
        near(fmean(r[k] for r in items),v)


def pair(k):
    return [b[k]-a[k] for a,b in zip(rows[A], rows[B], strict=True)]


for k,v in D.items():
    diff = pair(k) if k!="avoided_shortfall_k" else [-x for x in pair("avg_shortfall_k")]
    near(fmean(diff),v["mean"])
    near(stdev(diff)/math.sqrt(N),v["se"])
U = pair("score")
tail_diff = pair("aux_es95_k")
joint = sum(u>1e-8 and e>1e-8 for u,e in zip(U,tail_diff,strict=True))
ranking = sorted(range(N),key=lambda j:(-abs(U[j]),j))
require([i+1 for i in ranking[:N//100]]==P["removed_positions"],"Thứ tự bỏ đuôi")
for value,key in [(median(U),"median"),(fmean(U),"mean"),(stdev(U),"sd"),(stdev(U)/math.sqrt(N),"se"),
                  (sum(u>1e-8 for u in U),"wins"),(sum(u< -1e-8 for u in U),"losses"),
                  (fmean(U[i] for i in ranking[N//100:]),"trimmed_mean")]:
    near(value,P[key])
j,t = divmod((N-1)*.1,1)
near((1-t)*sorted(U)[int(j)]+t*sorted(U)[int(j)+1],P["p10"])
require(P["ties"]==N-P["wins"]-P["losses"],"Hòa")
risk = G["risk"]["arms"]
cut = finite["sweep"]["binomial_cutoff"]
require(finite["sweep"]["hypergeometric_cutoff"]==cut==38 and finite["sweep"]["disagreements"]==0
        and tail(cut,N,.05)<=.05<tail(cut+1,N,.05) and tail(37,1024,.05)<=.025<tail(38,1024,.05),"Ngưỡng")
# Check the two hypothetical boundaries directly from the population size.
population, flagged = 2_000_000_000, 100_000_000
for ex in finite["examples"]:
    k = ex["hypothetical_count"]
    near(tail(k,N,.05),float(ex["protocol_binomial"]["left_at_five_percent"]))
    term = math.prod((population-flagged-i)/(population-i) for i in range(N))
    prob = term
    for i in range(k):
        term *= (flagged-i)*(N-i)/((i+1)*(population-flagged-N+i+1))
        prob += term
    near(prob,float(ex["finite_hypergeometric"]["left_at_five_percent"]))
    require((prob<=.05)==ex["protocol_binomial"]["at_most_alpha"]==(k<=cut), "Biên hữu hạn")
for name, arm in risk.items():
    near(sum(x["fallback"] for x in rows[name]),S["fallback_counts"][name])
    count = sum(int(x["event"]) for x in rows[name])
    require(count==arm["events"]<=cut and arm["threshold_met"],name)
    near(tail(count,N,.05),arm["p"])
    near(tail(count,N,arm["upper95"]),.05)
    near(proof["gates"]["risk"]["arms"][name]["upper95"],arm["upper95"])
L = G["economic"]["lower95"]
require(G["passed"] and G["economic"]["status"]==G["risk"]["status"]=="PASS" and L>0,"Cổng")
near(tcdf((P["mean"]-L)/P["se"],N-1),.95)
near(proof["gates"]["economic"]["lower95"],L)
events = Counter((int(a["event"]),int(b["event"])) for a,b in zip(rows[A],rows[B],strict=True))
bad = max((i for i in range(N) if U[i]>0 and rows[A][i]["event"]==0 and rows[B][i]["event"]==1),
          key=tail_diff.__getitem__)
worst = min(range(N),key=U.__getitem__)
require(rows[B][worst]["fallback"]==1 and rows[B][worst]["event"]==rows[A][worst]["event"]==0,"Ca lùi")
