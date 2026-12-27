"""Read-only numerical checks. Never generate a case or run a planner here."""
import csv
import json
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from quality.scheduling_release import compare, digest
from quality.scheduling_release.report import build
from reports.dispatch.word.layout import DISCLAIMER, ROOT, read, require

PINS = {
    "quality/scheduling_cli_review/evidence.json": "5a153ad59a6244c88cdf4b978710b74d6f029088d623050b62e333c7d7e925f2",
    "quality/certificate_review/review.json": "eeb0f09f6ae4ed61d71abbbeb37b218b124293e28979dc2d5391ae2b5492d94f",
    "research/certificate_engine/followup/timings.json": "bcf1eb7c66d09eaa2a99fe2816583abfe46d7285d06b2a46759bd1f4f449e885",
    "research/certificate_engine/example/problem.json": "410c4efb13a792cd66199c0947d6adcf3fc913833433c9f2a9cd860375ca01bc",
}
for path, sig in PINS.items():
    require(digest(ROOT/path) == sig, path)
for path, raw in build().items():
    compare(path, raw)
with (ROOT/"quality/scheduling_release/comparison.csv").open(encoding="utf8", newline="") as f:
    rows = list(csv.DictReader(f))
panels = read("quality/scheduling_release/summary.json")
cli = read("quality/scheduling_cli_review/evidence.json")
g = cli["generated"]
stats = read("quality/certificate_review/review.json")["followup"]
time_rows = read("research/certificate_engine/followup/timings.json")["rows"]
samples = json.loads((ROOT/"docs/scheduling/cases.js").read_text("utf8").split(" = ",1)[1].strip().rstrip(";"))
examples = cli["examples"]
titles = {"exchange":"Đổi một lấy hai", "combined":"Ca trực thiếu người", "open":"Khi cận còn mở"}
versions = ("v0", "v1", "v2", "v3")
modes = ("ordinary", "screen0", "screen1", "screen30")


def panel_checks():
    require(len(rows)==len({r["problem_sha256"] for r in rows})==63, "63 distinct rows")
    for k,n,hits in (("campaign",30,[26,28,28,28]), ("constructed",33,[11,10,12,33])):
        group = [r for r in rows if r["panel"]==k]
        actual = [sum(r["score_"+v]==r["exact_score"] for r in group) for v in versions]
        require(len(group)==n and actual==hits==[panels[k]["hits"][v] for v in versions], k)
        for v in ("v0","v2","v3"):
            require(abs(sum(float(r["seconds_"+v]) for r in group)-panels[k]["seconds"][v])<1e-6, v)
        if k=="campaign":
            require(all(r["score_v2"]==r["score_v3"] and float(r["seconds_v2"]) < float(r["seconds_v3"])
                        for r in group), "paired campaigns")
            require([(r["seed"],r["case"],int(r["score_v3"])-int(r["score_v0"])) for r in group
                     if r["score_v0"]!=r["score_v3"]]==[("7502","initial",1),("7505","initial",1)],"v0")
        else:
            require(sum(int(r["score_v3"])>int(r["score_v2"]) for r in group)==21,"constructed")
    require(Counter(r["proof_v3"] for r in rows)==dict(open=16,portfolio=25,separation=22),"partition")
    for r in rows:
        L,opt,U,price = [int(r[key]) for key in ("score_v3","exact_score","upper_v3","ceiling_v3")]
        require(L<=opt<=U<=price and r["status_v3"]=="FEASIBLE" and price>L, "bounds")
    require([(r["source_row"],r["loss_v3"],r["changed_clients"]) for r in rows if r["loss_v3"]!="0"]
            ==[("24","2","6"),("27","2","7")],"exceptions")
    require((rows[31]["case"],rows[31]["clients"],rows[31]["score_v2"],rows[31]["score_v3"])
            ==("phone","602","5200001","10075000"),"phone")


def timing_checks():
    require(len(time_rows)==60 and stats["timings_count"]==240,"timings")
    for k in modes:
        m=[r["modes"][k] for r in time_rows]
        review=stats["methods"][k]
        require(sum(t["score"]==t["upper"] for t in m)==review["certified"],"closed")
        require(sum(t["gain"]>0 for t in m)==review["beaten"],"gain")
        require(abs(sum(t["proof_s"]+t["verify_s"] for t in m)-review["total_s"])<1e-6,"time")
    is_open=lambda r: r["modes"]["ordinary"]["score"]<r["modes"]["ordinary"]["upper"]
    hard=[r for r in time_rows if is_open(r)]
    require({(r["seed"],r["planner"],r["phase"],r["profile"]) for r in hard}==
            {(s,v,"initial","standard") for s in (7501,7503) for v in ("v0","v3")},"posthoc")
    for group,subset in (("all",time_rows),("open",hard),
                         ("previously_closed",[r for r in time_rows if not is_open(r)]),
                         ("standard",[r for r in time_rows if r["profile"]=="standard"])):
        saved=stats["sensitivity"][group]
        a,b=([r["modes"][k]["proof_s"]+r["modes"][k]["verify_s"] for r in subset]
             for k in ("ordinary","screen30"))
        require(len(a)==saved["n"] and sum(x>y for x,y in zip(a,b))==saved["faster"],group)
        require(max(abs(sum(a)-saved["ordinary_s"]),abs(sum(b)-saved["screen30_s"]),
                    abs(sum(a)-sum(b)-saved["saved_s"]))<1e-6,group)
    require(sum(r["modes"]["ordinary"]["gain"]>0 for r in time_rows)==6 and
            len({(r["seed"],r["phase"],r["profile"]) for r in time_rows if r["modes"]["ordinary"]["gain"]})==4,
            "distinct improvements")


def variants():
    """Enumerate singles and pairs on the exact same 1,000-client problem."""
    p=samples["exchange"]["problem"]
    offers=p["offers"]
    sms=[(r["reserve"],r["gain"]) for r in offers if r["channel"]==1]
    require(p["n"]==len(offers)==len({o["client"] for o in offers})==1000 and
            len(sms)==999 and p["capacity"]==[1,999,0] and p["budget"]==101000000 and
            not p["prior"] and not p["blocked"],"exchange shape")
    call=offers[-1]
    require((call["channel"],call["gain"],call["reserve"],call["minutes"])==(0,1,0,12)
            and min(r for r,_ in sms)==50000000,"at most two messages")
    for cash,slots in ((100,100),(99,100),(100,99)):
        budget=p["budget"]*cash//100
        value=max(v for r,v in sms if r<=budget)
        for (a,x),(b,y) in combinations(sms,2):
            if a+b<=budget and x+y>value:
                value=x+y
        yield budget, slots//100, 999*slots//100, value+slots//100


def sample_checks():
    require(set(titles)==set(examples)==set(samples), "UI samples")
    for path, sig in cli["files"].items():
        require(digest(ROOT/path)==sig,path)
    for key,ex in examples.items():
        ui=samples[key]
        doc=read(f"scheduling_app/examples/{key}/result.json")
        summary=read(f"scheduling_app/examples/{key}/summary.json")
        fingerprint=sha256(json.dumps(ui["problem"],sort_keys=True,ensure_ascii=False,
                                       separators=(",",":")).encode()).hexdigest()
        require(fingerprint==summary["problem_sha256"]==ex["problem_sha256"],key)
        require(doc["summary"]==summary==ui["summary"] and summary["disclaimer"]==DISCLAIMER,key)
        require(ex["code"]==summary["exit_code"] and
                ex["score"]==summary["decision"]["score"]==ex["posthoc"]["direct_optimum"],key)
        require(summary["decision"]["upper"]==ex["upper"] and
                summary["decision"]["gap"]==ex["upper"]-ex["score"]==ex["gap"],key)
        for v,plan in ui["plans"].items():
            p=ui["problem"]
            pick={p["offers"][i]["client"]:(i,w) for i,w in plan}
            require(len(pick)==len(plan) and not set(pick).intersection(p["blocked"]),key)
            gross=sum(p["offers"][i]["gain"] for i,_ in plan)
            held=sum(p["offers"][i]["reserve"] for i,_ in plan)
            fee=0
            for i,w in p["prior"]:
                c=p["offers"][i]["client"]
                if c not in p["blocked"]:
                    fee+=600 if c not in pick else 200 if pick[c][0]!=i else 50 if pick[c][1]!=w else 0
            rec=summary["methods"][v]
            require(held==rec["reserve"]<=p["budget"] and fee==rec["penalty"]
                    and gross==rec["gross"] and gross-fee==rec["score"],"ledger "+v)
    require([r[-1] for r in exchange]==[10075000,5200001,10074999] and
            g["no_pair"]["score"]==exchange[1][-1] and examples["exchange"]["score"]==exchange[0][-1],
            "exchange")
    a,b=examples["open"],g["closed"]
    require(a["problem_sha256"]==b["problem_sha256"] and a["score"]==b["score"]==1400954 and
            a["recipe"]==dict(b["recipe"],seconds=0) and b["recipe"]["seconds"]==5 and
            (a["code"],a["gap"],b["code"],b["gap"])==(3,141,0,0),"13603")
    require(examples["combined"]["score"]==133579-2*200 and g["zero_cash"]["score"]==-15*600,"combined")
    small=read("research/certificate_engine/example/problem.json")
    x,y,z=[o["gain"] for o in small["offers"]]
    require(max(x-1900,y-200,-600)+max(z-1900,0)+1900==y+z-200==7900,"hand bound")


exchange=list(variants())
panel_checks()
timing_checks()
sample_checks()
