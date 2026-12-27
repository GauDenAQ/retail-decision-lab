"""Recompute the management brief's figures from public, synthetic records with stdlib.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import fmean, stdev

from quality.reserve_results.inference import critical, event

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
DATA = {
    "portfolio": "runs/summary.csv",
    "core": "reports/evaluation.json",
    **{f"P{i}": f"reports/extended/P{i}.json" for i in range(13,17)},
    "incident": "reports/appointment/incident/README.md",
    "appointments": "reports/appointment/trial/observations.csv",
    "shift_review": "reports/appointment/trial/independent.json",
    "shifts": "reports/appointment/trial/summary.json",
    "rule": "research/appointment_trial/PROTOCOL.md",
    "shift_guide": "reports/appointment/README.md",
    "scale": "quality/scale_claims/extended_cases.csv",
    "campaign": "reports/scale_study/scale-10m.json",
    "scale_review": "reports/scale_study/10m-independent.json",
    "scale_guide": "reports/scale_study/README.md",
    "atm": "atm_view/sample.json",
    "network": "quality/contingent_review/findings.json",
    "policy": "research/contingent_refill/PILOT.md",
    "refill": "reports/refill/README.md",
    "capital": "reports/reserve/evidence/scores.csv",
    "risk": "reports/reserve/evidence/summary.json",
    "reserve": "reports/reserve/README.md",
    "sensitivity": "quality/reserve_results/README.md",
    "t_test": "quality/reserve_results/inference.py",
    "demo": "quality/appointment_cost/README.md",
}
VALID = {"OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"}


def need(ok, note):
    if not ok:
        raise ValueError(note)


def close(a, b, msg):
    need(isclose(a, b, rel_tol=1e-12, abs_tol=1e-10), msg)


def raw(name):
    path = ROOT/DATA[name]
    need(path.is_file() and not path.is_symlink(), name)
    return path.read_bytes().replace(b"\r\n", b"\n")


def hashes():
    return {v: sha256(raw(k)).hexdigest() for k,v in DATA.items()}


def unique(pairs):
    need(len(dict(pairs)) == len(pairs), "Khóa JSON lặp")
    return dict(pairs)


def get(name):
    return json.loads(raw(name), object_pairs_hook=unique)


def rows(name):
    table = csv.DictReader(StringIO(raw(name).decode("utf-8-sig")), strict=True)
    need(len(table.fieldnames)==len(set(table.fieldnames)), name)
    data = list(table)
    need(data and all(None not in r and r.get("notice", r.get("disclaimer")) == NOTICE
                      for r in data), name)
    return data


def portfolio():
    base = get("core")
    need(base["state"]=="VERIFIED" and base["notice"]==NOTICE, "P01–12")
    book = rows("portfolio")
    need([r["project"] for r in book] == [f"P{i:02d}" for i in range(1,17)], "Danh mục")
    tally = [[0]*3 for _ in range(3)]
    results, total = {}, 0
    for i,r in enumerate(book,1):
        pid = r["project"]
        group = base["projects"][pid] if i<=12 else get(pid)
        runs = group["runs"]
        need(group["state"]=="VERIFIED" and group["profile"]=="standard"
             and group["project"]==pid and group["code_hash"]==r["version"]
             and group["evidence"]==r["run"] and r["technical"]=="PASS"
             and r["validation"]=="INDEPENDENT_PASS" and r["violations"]=="0", pid)
        n = 10 if i<5 else 5
        need(n==len(runs)==int(r["pairs"])==len(group["seeds"]), pid)
        matrix = []
        for q, seed in zip(runs, group["seeds"]):
            meta = q if i<=12 else q["meta"]
            methods = q["details" if i<=12 else "methods"]
            need(meta["seed"]==seed and type(q["violations"]) is int and q["violations"]==0, pid)
            need(all(v["status"] in VALID and isfinite(v["kpi"]) for v in methods.values()), pid)
            scores = {k:v["kpi"] for k,v in methods.items()}
            if i<=12:
                need(scores==q["scores"], pid)
            else:
                need(meta["state"]=="VERIFIED" and meta["exit_code"]==0, pid)
            matrix.append(scores)
        choices = [k for k in matrix[0] if k!="solve"]
        best = max(sorted(choices) if i<=12 else choices, key=lambda k:fmean(q[k] for q in matrix))
        need(best==r["comparator"],pid)
        diffs = [[q["solve"] - q[key] for q in matrix] for key in ("baseline",best)]
        diffs.append([q["solve"] - max(q[k] for k in choices) for q in matrix])
        deltas = list(map(fmean,diffs))
        need(deltas[:2]==[float(r["delta_baseline"]),float(r["delta"])],pid)
        for v,counts in zip(deltas,tally):
            counts[0 if v>1e-8 else 2 if v< -1e-8 else 1]+=1
        total += n
        if pid=="P13":
            need(all(x>0 for x in diffs[0]) and all(x<0 for x in diffs[1]),pid)
            j = group["seeds"].index(9001)
            costs = {k:-v for k,v in matrix[j].items()}
            results["costs"] = [costs[k] for k in ("baseline","solve","buffered")]
            results["change"] = deltas[:2]
        if pid=="P04":
            excess = [q["details"]["solve"]["excess_capital"] for q in runs]
            results["capital"] = [sum(x>1e-7 for x in excess),max(excess)]
        results[pid] = deltas[1]
    need(total==100 and tally==[[15,0,1],[11,2,3],[10,3,3]], "Bảng đối chứng")
    need([p for p in (r["project"] for r in book) if results[p]< -1e-8]==["P08","P09","P13"],
         "Bộ ba kết quả thấp")
    need(results["costs"]==[53611,48557,47668] and results["change"]==[4383.4,-1822.8],
         "Chi phí P13")
    need(results["capital"][0]==6, "Số lần vượt trần vốn")
    return dict(tally=tally, count=total, **results)


def shifts():
    series, summary, review = rows("appointments"), get("shifts"), get("shift_review")
    for k in ("count","plan_sha256","code_sha256","seal","primary"):
        need(summary[k]==review[k], "P07 · "+k)
    need(summary["count"]==1024 and len(series)==4096 and review["verified"] is True
         and review["audited"]["jobs"]==1024*144, "Kích thước P07")
    need(review["audited"]["status4_regions"]==1 and review["status4"][0]["index"]==528,
         "P07 · dừng sớm")
    incident = raw("incident").decode("utf8")
    need(all(s in incident for s in ["issues/31","330 bản ghi","**0** bản ghi","1.024 hạt"]), "Đợt #31")
    need(all(s in raw("demo").decode("utf8") for s in ("19710","4.548","4.549","955.886.885 / 210.147")),
         "Ranh giới trên ca phát triển")
    need(4548 * 210147 < 955886885 < 4549 * 210147, "Ngưỡng chuyển lịch")
    chosen, groups, table = Counter(), set(), [[0]*3 for _ in range(3)]
    total = Counter()
    d, y = [], []
    for i in range(1024):
        block = series[i*4:i*4+4]
        need([r["policy"] for r in block]==["R30","candidate","R0","R60"]
             and all(int(r["index"])==i and r["seed"]==block[0]["seed"] for r in block), "Thứ tự P07")
        r = block[0]
        groups.add(r["seed"])
        chosen[r["selected"]]+=1
        x = {k:int(v) for k,v in r.items() if k not in ("policy","selected","notice")}
        need(x["fee"]==14000 and x["delay"]==30, "Luật R30")
        for p in ("","ref_"):
            need(x[p+"bad"]==x[p+"cancelled"]+x[p+"delayed"]<=x["cohort"]
                 and min(x[p+"cancelled"],x[p+"delayed"])>=0, "Số hẹn")
            need(x[p+"utility"]==x[p+"score"]-14000*x[p+"bad"], "Điểm quy đổi")
        for k in ("bad","score","utility"):
            need(x["d_"+k]==x[k]-x["ref_"+k], "Hiệu P07")
        total.update(x)
        d.append(x["d_utility"])
        y.append(x["d_bad"])
        table[0 if d[-1]>0 else 1 if d[-1]==0 else 2][0 if y[-1]<0 else 1 if y[-1]==0 else 2]+=1
        if i==824:
            example = x
    need(len(groups)==1024,"Trùng ca P07")
    s, prm = summary["policies"]["R30"],summary["primary"]
    need(dict(chosen)=={k:n for k,n in s["selected"].items() if n>0},"Lịch được chọn")
    for side,p in (("chosen",""),("reference","ref_")):
        need(total["cohort"]==s[side]["cohort"],"Số hẹn đầu kỳ")
        for key,q in s[side]["totals"].items():
            need(total[p+key]==q,"Cộng lại P07")
    need(table[0][2]==s["gain_but_more_bad"]==54 and sum(y)==-221,"Đánh đổi P07")
    need(total["cohort"]==66070 and [sum(v) for v in table]==[313,546,165]
         and table[0]==[218,41,54] and sum(row[2] for row in table)==155
         and total["ref_delayed"]-total["delayed"]==153
         and total["ref_cancelled"]-total["cancelled"]==68 and chosen["reference"]==521,
         "Mốc trình bày P07")
    for values,goal in ((d,1),(y,-1)):
        metric = s["d_utility" if goal==1 else "d_bad"]
        need([sum(q*goal>0 for q in values),values.count(0),sum(q*goal<0 for q in values)]
             == [metric[k] for k in ("wins","ties","losses")],"Thắng hòa thua P07")
    need(prm["policy"]=="R30" and prm["df"]==1023 and prm["critical"]==1.6463444953385555,
         "Phép kiểm đăng ký trước")
    lower = fmean(d)-prm["critical"]*stdev(d)/32
    upper = fmean(y)+prm["critical"]*stdev(y)/32
    close(lower,prm["lower_utility"],"Cận dưới")
    close(upper,prm["upper_bad"],"Cận trên")
    need(lower>0 and upper<=0 and prm["promising"] is True, "Tiêu chí R30")
    need([example[k] for k in ("ref_cancelled","cancelled","ref_delayed","delayed","d_utility")]
         ==[14,14,4,8,46153] and example["d_score"]==102153,"Ca 824")
    return dict(selected=dict(chosen), table=table, cohort=total["cohort"], example=example,
                total={k:total[k] for k in ("ref_bad","bad","ref_delayed","delayed","ref_cancelled","cancelled")},
                utility=fmean(d), low=lower, bad=fmean(y), high=upper)


def scale():
    book, records, check = rows("scale"), get("campaign"), get("scale_review")
    need(check["verified"] and len(book)==len(records["cases"])==len(check["cases"])==34,
         "Số ca P01")
    need([r["stage"] for r in book]==["100k"]*30+["1m"]*3+["10m"], "Thứ tự tải")
    hits = 0
    for r,q,z in zip(book,records["cases"],check["cases"]):
        stage = r["stage"]
        n = int(r["n"])
        need(n==q["n"]==z["n"]==int(r["blocks"])*10000, "Quy mô")
        need(stage==q["stage"]==z["stage"] and z["index"]==q["index"]==int(r["position"])-1, stage)
        need(int(r["edges"])==z["edges"]==q["metrics"]["edges"],stage)
        need(int(r["required_violations"])==q["required_limit_violations"]==0,stage)
        a,b,c,d = [int(r[k+"_vnd"]) for k in ("L0","U0","Lpooled","Unested")]
        g0,g1 = b-a,d-c
        need(0<=g1<=g0 and g0==z["g0"]==q["metrics"]["g0"]==int(r["G0_vnd"])
             and g1==z["g1"]==q["metrics"]["g1"]==int(r["G1_vnd"]), stage)
        need(c-a==q["gain_pooled_vnd"]==int(r["lower_gain_vnd"])
             and b-d==int(r["upper_drop_vnd"]),stage)
        need(g0-g1==q["gap_saved_vnd"]==int(r["gap_reduction_vnd"]),stage)
        if stage=="100k":
            hits+=int(g0>0 and c>=a and 5*(g0-g1)>=g0)
    need(hits==check["primary"]["hits"]==30 and check["primary"]["confirmed"] is True
         and n==10_000_000 and [c-a,b-d,g0-g1,g1]==[905026,25916,930942,58577],
         "Phép thử chính P01 và mốc tải")
    need(int(r["free_over_blocks"])==q["over_prefix_blocks"]["free"]==392
         and q["over_prefix_blocks"]["pooled"]==0, "Quỹ theo khối")
    need(int(r["free_max_cash_vnd"])==q["metrics"]["free_max"][3]==6624350, "Quỹ tối đa")
    free = int(r["Lfree_vnd"])
    need(q["metrics"]["prefix"]["lower_vnd"]==c and free-c==9346, "Mức tăng kèm vi phạm")
    close(float(r["seconds_charged"]),q["resources"]["charged_s"],"Thời gian")
    close(float(r["peak_mib"]),q["resources"]["checked"]["peak_mib"],"Bộ nhớ")
    return dict(initial=a, upper_old=b, plan=c, upper=d, initial_gap=g0, gap=g1, gain=c-a,
                drop=b-d, saved=g0-g1,pct=100*(c-a)/a,gap_pct=100*(g0-g1)/g0, free=free-c,
                seconds=float(r["seconds_charged"]), memory=float(r["peak_mib"]))


def refill():
    ledger, summary = get("atm"),get("network")
    need(ledger["hash"]==summary["archive_sha256"] and summary["method"]=="p180-w75-c1-s1"
         and ledger["position"]==1 and ledger["scene"]=="reversal" and ledger["machine"]==65,
         "Định danh máy 65")
    case = ledger["cases"][summary["method"]]
    need(ledger["day_columns"]==["target","opening","loaded","available","demand","served","lost","closing"],
         "Cột dữ liệu theo ngày")
    need(len(case["days"])==14 and case["machine"]==65, "Kỳ P13")
    start = case["opening"]
    for _,opening,add,available,demand,served,lost,end in case["days"]:
        need(opening==start and available==opening+add<=case["capacity"]
             and served==min(available,demand) and served+lost==demand
             and available-served==end>=0, "Tồn, nạp, giao")
        start = end
    for i,k in enumerate(("demand","served","lost"),4):
        need(sum(day[i] for day in case["days"])==case[k], k)
    delivered, asked = case["network_served"],case["network_demand"]
    need((delivered,asked,case["served"],case["demand"])==(11453,11683,57,77),"Mức phục vụ")
    need(case["days_short"]==2 and [d[6] for d in case["days"][-2:]]==[13,7],"Hai ngày hụt")
    panel = summary["panel_totals"]
    passes = [panel[x]["passed"] for x in ("base","reversal","shift")]
    prior = [panel[x]["prior_passed"] for x in ("base","reversal","shift")]
    need(prior==[20,20,32] and panel["reversal"]["cost_delta_k"]/32==2647,"Đối chứng P13")
    need(passes==[26,23,32] and panel["reversal"]["pass_with_weak_machines"]==23
         and not summary["at_least_29_everywhere"] and summary["methods"]==23
         and summary["periods"]==32, "Ngưỡng diễn tập")
    return dict(network=100*delivered/asked,local=100*case["served"]/case["demand"],
                prior=prior, passes=passes,days=[(i,*r[1:3],*r[4:]) for i,r in enumerate(case["days"]) if i>=9])


def reserve():
    rows_all, summary = rows("capital"), get("risk")
    methods = ["scalar","conditional"]
    by_key = {(int(r["index"]),r["method"]):r for r in rows_all}
    need(len(by_key)==len(rows_all)==15000 and event(38)["threshold_met"]
         and not event(39)["threshold_met"],"Hồ sơ vốn")
    scores, tail, stats = [],[],[]
    for name in methods:
        group = [by_key[i,name] for i in range(1,1001)]
        values = [float(r["score"]) for r in group]
        severity = [float(r["aux_es95_k"]) for r in group]
        for r,score in zip(group,values):
            close(fmean(float(r[k]) for k in ("base","shift","reversal")),score,"Điểm P04")
            need(r["event"] in ("0","1") and r["seed"]==by_key[int(r["index"]),"scalar"]["seed"],
                 "Ghép cặp P04")
        risk = summary["gates"]["risk"]["arms"][name]
        events = sum(int(r["event"]) for r in group)
        need(events==risk["events"]<=38 and risk["threshold_met"] and risk["upper95"]<.05,"Cổng vốn")
        close(event(events)["upper95"], risk["upper95"], "Cận nhị thức")
        close(fmean(values),summary["methods"][name]["score"],"Điểm bình quân")
        close(fmean(severity),summary["methods"][name]["aux_es95_k"],"Mức thiếu đuôi")
        scores.append(values)
        tail.append(severity)
        stats.append([events,100*risk["upper95"],fmean(values),fmean(severity)])
    delta = [b-a for a,b in zip(*scores)]
    extra = [b-a for a,b in zip(*tail)]
    wins = sum(x>1e-8 for x in delta)
    harmed = sum(x>1e-8 and y>1e-8 for x,y in zip(delta,extra))
    need(wins==summary["primary"]["wins"]==679 and harmed==619,"Đổi điểm lấy rủi ro")
    close(fmean(delta),summary["primary"]["mean"],"Phép thử điểm")
    close(fmean(extra),summary["paired"]["aux_es95_k"]["mean"],"Mức thiếu ở đuôi")
    lower = fmean(delta)-critical()*stdev(delta)/sqrt(1000)
    close(lower,summary["gates"]["economic"]["lower95"], "Cận P04")
    need(summary["gates"]["passed"] is True and lower>0, "Cổng điểm P04")
    return dict(stats=stats,delta=fmean(delta),extra=fmean(extra),lower=lower,
                sensitivity=fmean(delta)-.30*fmean(extra))


def collect():
    return dict(portfolio=portfolio(),shifts=shifts(),scale=scale(),refill=refill(),reserve=reserve())


if __name__=="__main__":
    result = collect()
    print(NOTICE)
    print(json.dumps(result,indent=2,allow_nan=False))
