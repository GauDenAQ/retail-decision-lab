"""P13. Read only the published development panels, no optimization or sampling."""
import csv
import gzip
import json
from hashlib import sha256
from math import isclose
from pathlib import Path
from statistics import fmean

from quality.contingent_review.case import explain

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = "research/contingent_refill/"
Q = "quality/contingent_review/"
E = "research/early_service/"
V = "quality/early_review/"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
B = "reversal"
S = ("base","reversal","shift")
LABEL = ("Gốc","Bật tăng","Giảm kéo dài")
N = 32
X,Y,Z,W = ("p180-w75-c"+z for z in ("0-s0","0-s1","1-s0","1-s1"))
OLD, MENU, JOINT = "locked-72-150","menu-72-150","joint-180-150"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def near(a,b):
    need(isclose(a,b,rel_tol=0,abs_tol=2e-10),f"{a} khác {b}")


def read(key):
    return json.loads((ROOT/key).read_bytes())


def fingerprint(name):
    blob=(ROOT/name).read_bytes()
    return sha256(gzip.decompress(blob) if name.endswith(".gz") else blob.replace(b"\r\n",b"\n")).hexdigest()


s,diag,review,early,prior=[read(key) for key in (R+"summary.json",R+"diagnostics.json",
    Q+"findings.json",E+"summary.json",V+"findings.json")]
archive=R+"development.json.gz"
need(s["source_sha256"]==review["archive_sha256"]==diag["source_sha256"]==fingerprint(archive)
     =="2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9","Dấu kho")
raw=json.loads(gzip.decompress((ROOT/archive).read_bytes()))
records=raw["records"]
ranking=s["all32"]["ranking"]
top=ranking[0]
need(s["phase"]==raw["phase"]=="development" and diag["phase"]=="development_posthoc","Phạm vi")
need(early["focus"]==MENU and early["comparator"]==OLD and W==s["primary"]==review["method"]
     and X==s["paired"]==review["comparator"],"Cặp đối chứng")
need(len(records)==len(diag["records"])==review["periods"]==N and
     len(set(ranking))==review["methods"]==23 and len(raw["rules"])==9 and len(raw["controls"])==14
     and set(ranking)==set(raw["rules"]+raw["controls"]) and ranking.index(W)==2 and
     top==review["top"]=="p360-w50-c1-s1" and len(ranking)*3*N==review["schedules"],"Lưới")
need(all(obj["notice"]==NOTICE for obj in (s,review,prior,early,diag)), "Thông báo")
need(prior["schedules"]==3*N*len(early["all32"]["scenarios"]["base"]["means"]),"Lượt cũ")
need(diag["epochs"]==[0,4,7,10,14],"Mốc")
pilot=(ROOT/(R+"PILOT.md")).read_text(encoding="utf-8")
for phrase in ("29/32","604 chuyến","5 triệu","180 máy","14 ngày","100 × số bó giao","12 mỗi bó"):
    need(phrase in pilot,phrase)


def card(i,k,m=W):
    return records[i-1]["panels"][m][k]


def trace(i,k,m=W):
    return records[i-1]["traces"][card(i,k,m)["trace"]]


def score(k,m=W,part="all32"):
    return s[part]["scenes"][k]["scores"][m]


def passes(k,m=W,part="all32"):
    return score(k,m,part)["attained"]


def avg(k,m=W,key="operating_k"):
    return score(k,m)["metrics"][key]


def diff(k,key="operating_k",after=W,before=X):
    return avg(k,after,key)-avg(k,before,key)


def bound(i,k="reversal",m=W):
    return diag["records"][i-1]["observations"][k][m]


def possible(k):
    return diag["counts"][k][W]["remaining_possible"]


def verify_rows():
    seen=set()
    with (ROOT/(R+"observations.csv")).open(encoding="utf-8-sig",newline="") as fp:
        for row in csv.DictReader(fp):
            i,k,m=int(row["position"]),row["scene"],row["method"]
            need(1<=i<=N and (i,k,m) not in seen and k in S and m in ranking,"Khóa dòng")
            seen.add((i,k,m))
            r=card(i,k,m)
            need(row["notice"]==NOTICE and int(row["seed"])==records[i-1]["seed"],"Ghép kỳ")
            for key,v in r.items():
                if key!="daily":
                    need(row[key]==str(v),f"{i} {k} {m} {key}")
            a=r["daily"]
            need(all(len(v)==14 for v in a.values()),"Ngày")
            need(a["closing"][:-1]==a["opening"][1:],"Tồn chuyển")
            need(all(x+y==z+t for x,y,z,t in zip(*(a[c] for c in ("opening","loaded","served","closing")),strict=True)),"Bảo toàn")
            lost=sum(a["lost"])
            served=sum(a["served"])
            demand=served+lost
            need(demand==r["demand_bundles"]==card(i,k)["demand_bundles"] and lost==r["shortage_bundles"]
                 and served==r["served_bundles"] and (50*lost<=demand)==r["met"],"Phục vụ")
            near(served/demand,r["fill_rate"])
            need(sum(a["visits"])==r["trips"]<=604 and sum(a["empty"])==r["empty_trips"]
                 and 25*r["trips"]==r["transport_k"] and sum(a["closing"])==r["holding_k"]
                 and r["shortage_cost_k"]==12*lost and r["revision_k"]==(0 if m=="reference" else 300)
                 and r["operating_k"]==r["transport_k"]+r["holding_k"]+12*lost+r["revision_k"]
                 and r["full_k"]==r["operating_k"]+r["terminal_cost_k"],"Chi phí")
    need(len(seen)==review["schedules"],"Thiếu lượt")


verify_rows()
for k in S:
    for m in ranking:
        cases=[card(i,k,m) for i in range(1,N+1)]
        for part,seq in (("all32",cases),("first4",cases[:4]),("rest28",cases[4:])):
            t=score(k,m,part)
            need(t["attained"]==sum(x["met"] for x in seq) and t["total_empty"]==sum(x["empty_trips"] for x in seq)
                 and t["total_visits"]==sum(x["trips"] for x in seq),"Số kỳ hoặc chuyến")
            near(t["stock_after_day3"],fmean(x["daily"]["closing"][3] for x in seq))
            for col,value in t["metrics"].items():
                near(fmean(x[col] for x in seq),value)
        if m in raw["controls"]:
            old=early["all32"]["scenarios"][k]["means"][m]
            need(old["successes"]==passes(k,m),"Lịch cũ")
            for col in score(k,m)["metrics"].keys() & old.keys():
                near(old[col],avg(k,m,col))
        if m in (OLD,MENU):
            f=prior["across_periods"][k][m]
            need((f["achieved"],f["no_load"])==(passes(k,m),score(k,m)["total_empty"]),"Kiểm chéo cũ")
            near(f["cost_mean_k"],avg(k,m))
            near(f["cost_with_terminal_mean_k"],avg(k,m,"full_k"))
    t=review["panel_totals"][k]
    pairs=[(card(i,k,X),card(i,k,W)) for i in range(1,N+1)]
    need(t["prior_passed"]==passes(k,X) and t["passed"]==passes(k) and
         t["gained"]==sum(b["met"] and not a["met"] for a,b in pairs)
         and t["lost"]==sum(a["met"] and not b["met"] for a,b in pairs)==0,"Chuyển trạng thái")
    need(t["pass_with_weak_machines"]==sum(b["met"] and b["below90"]>0 for a,b in pairs)
         and t["pass_with_repeated_shortages"]==sum(b["met"] and b["machines_short3"]>0 for a,b in pairs)
         and t["count_better_service_higher_cost"]==sum(b["served_bundles"]>a["served_bundles"]
         and b["operating_k"]>a["operating_k"] for a,b in pairs),"Rủi ro cục bộ")
    for f,col in (("cost_delta_k","operating_k"),("terminal_adjusted_delta_k","full_k"),
                  ("lost_bundles_delta","shortage_bundles"),("empty_delta","empty_trips")):
        near(t[f],N*diff(k,col))
    for m in (X,Y,Z,W):
        bs=[bound(i,k,m) for i in range(1,N+1)]
        for i,b in enumerate(bs,1):
            c=card(i,k,m)
            need(diag["records"][i-1]["seed"]==records[i-1]["seed"] and
                 b["required_loss_at_most"]==c["demand_bundles"]//50 and
                 b["minimum_lost"]==sorted(b["minimum_lost"]) and b["minimum_lost"][-1]==c["shortage_bundles"]
                 and b["spent"]==[sum(c["daily"]["visits"][:j]) for j in (0,4,7,10)],"Cận kỳ")
        need(diag["counts"][k][m]["remaining_possible"]==[
            sum(b["minimum_lost"][j]<=b["required_loss_at_most"] for b in bs) for j in range(5)],"Cận lô")

need(review["at_least_29_everywhere"]==[m for m in ranking if min(passes(k,m) for k in S)>=29]==[],"Ngưỡng")
for i in range(1,N+1):
    for m in raw["rules"]:
        traces=[trace(i,k,m) for k in S]
        need(all([r["day"] for r in ts]==[0,4,7,10] for ts in traces),"Mốc sửa")
        need(len({ts[0]["committed"] for ts in traces})==1 and
             all(traces[1][t]["committed"]==traces[2][t]["committed"] for t in range(3)),"Chốt quá sớm")
    need(card(i,"base",Z)["decision_hash"]==card(i,"base",W)["decision_hash"],"Nhánh gốc")

days={k:[] for k in S}
with (ROOT/(Q+"days.csv")).open(encoding="utf-8-sig",newline="") as fp:
    for r in csv.DictReader(fp):
        k=r.pop("scene")
        need(r.pop("notice")==NOTICE and r.pop("new")==W and r.pop("comparator")==X,"Hiệu ngày")
        j=len(days[k])
        v={a:int(b) for a,b in r.items()}
        need(v["day"]==j and v["n"]==N,"Ngày")
        for key in ("opening","closing","served","lost","loaded","visits","empty"):
            need(v[key]==sum(card(i,k,W)["daily"][key][j]-card(i,k,X)["daily"][key][j]
                             for i in range(1,N+1)),key)
        need(v["operating_k"]==25*v["visits"]+v["closing"]+12*v["lost"] and
             v["full_k"]==v["operating_k"]+v["terminal_k"] and v["revision_k"]==0,"Phí ngày")
        days[k].append(v)
for k in S:
    need(len(days[k])==14 and sum(d["operating_k"] for d in days[k])==N*diff(k)
         and sum(d["full_k"] for d in days[k])==N*diff(k,"full_k"),"Tổng ngày")

case=explain()
machine=case["history"]
net=case["network"]
need(case["position"]==1 and case["scene"]=="reversal" and case["policy"]==W and case["machine"]==65,"Ca")
for key,val in net.items():
    near(card(1,"reversal")[key],val)
need(machine[0]["opening"]+sum(r["loaded"] for r in machine)==case["served"]+machine[-1]["closing"]
     and sum(r["requested"] for r in machine)==case["requested"] and
     all(m["opening"]+m["loaded"]==m["served"]+m["closing"] and m["requested"]==m["served"]+m["lost"]
     for m in machine),"Tồn máy")
near(case["served"]/case["requested"],case["fill"])
near(case["fill"],review["panel_totals"]["reversal"]["minimum_machine_on_pass"])
h=trace(1,"reversal")
q=trace(1,"shift")
need(h[2]["signals"]==q[2]["signals"] and h[2]["signals"][0]<.75 and
     h[3]["signals"][-1]>=1>q[3]["signals"][-1],"Tín hiệu")
for k in S[1:]:
    visits=card(1,k)["daily"]["visits"]
    for j,record in enumerate(trace(1,k)):
        need(record["remaining"]==604-sum(visits[:record["day"]]) and
             record["quota"]>=sum(visits[record["day"]:diag["epochs"][j+1]]),"Chuyến")
need(sum(card(1,"reversal")["daily"]["visits"][7:10])==h[2]["quota"],"Đoạn chung")
need(all(passes(k,m,"first4")==4 for k in S for m in (X,W)),"Bốn kỳ")
need("3.456 đoạn" in (ROOT/(Q+"README.md")).read_text(encoding="utf-8"),"Phạm vi tái giải")

for m in ranking:
    order=s["all32"]["ordering"][m]
    need(order["min_pass"]==min(passes(k,m) for k in S[:2]),"Ưu tiên số kỳ")
    near(order["service"],fmean(avg(k,m,"fill_rate") for k in S[:2]))
    near(order["charge_k"],fmean(avg(k,m) for k in S))
    need(order["empty"]==sum(score(k,m)["total_empty"] for k in S),"Chuyến trống")
need(sorted(ranking,key=lambda m:(-s["all32"]["ordering"][m]["min_pass"],
     -s["all32"]["ordering"][m]["service"],s["all32"]["ordering"][m]["charge_k"],
     s["all32"]["ordering"][m]["empty"],m))==ranking,"Thứ tự")
need("1.984 bài" in (ROOT/(Q+"README.md")).read_text(encoding="utf-8"),"Bài phân biệt")
need("137 lịch" in (ROOT/(E+"README.md")).read_text(encoding="utf-8"),"Ứng viên cũ")
need([passes(B,m) for m in (X,Y,Z,W)]==[20,19,23,23] and
     [passes("base",m) for m in (X,Y,Z,W)]==[20,20,26,26] and
     all(passes("shift",m)==N for m in (X,Y,Z,W)),"Tổ hợp")
need(score(B,X)["total_empty"]==score(B,W)["total_empty"]==5 and
     review["panel_totals"][B]["pass_with_weak_machines"]==passes(B)==23 and possible(B)[3]-passes(B)==8,"Nhận định")
need(all(card(i,k,m)["trips"]==604 for i in range(1,N+1) for k in S[:2] for m in (X,W)),"Tổng ghé")
need([(x["day"],x["target"]) for x in machine if x["target"]]==[(9,33)] and
     machine[12]["served"]==2 and machine[13]["served"]==0,"Máy 65")
