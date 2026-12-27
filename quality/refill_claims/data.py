"""Recompute published P13 claims without importing either generator or any optimizer."""
import csv
import gzip
import json
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "research/contingent_refill"
Q = ROOT / "quality/contingent_review"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("base", "reversal", "shift")
B, H, L = SCENES
X, Y, Z, W = ("p180-w75-c"+s for s in ("0-s0","0-s1","1-s0","1-s1"))
LOCK, MENU, JOINT = "locked-72-150", "menu-72-150", "joint-180-150"
T = (0, 4, 7, 10, 14)
CUTS = tuple(zip(T, T[1:]))
COST, LOST = "operating_k", "shortage_bundles"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def fmt(x, digits=2, signed=False):
    y = Decimal(str(x)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    return ("+" if signed and y > 0 else "") + format(y, f",.{digits}f").translate(str.maketrans(",.-", ".,−"))


def digest(obj):
    return sha256(json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def replay(case, record):
    """Reconstruct all 180 balances for the first rebound, starting with requests and booked targets."""
    need(case["notice"] == NOTICE and case["scene"] == H and case["position"] == 1, "Mẫu")
    need(digest(case["demand"]) == record["path_hash"][H], "Cầu kỳ 1")
    saved = record["panels"][W][H]
    visits = record["schedules"][saved["decision_hash"]]
    calendar = {(i,t): target for i,t,target in visits}
    need(len(calendar) == len(visits) <= 604, "Lịch kỳ 1")
    histories, rates = [], {}
    for i,(initial,requests) in enumerate(zip(case["initial"],case["demand"],strict=True)):
        v, history = initial, []
        for t,demand in enumerate(requests):
            available = max(v, calendar.get((i,t),0))
            paid = min(demand,available)
            history.append((v,available-v,demand,paid,demand-paid,available-paid))
            v = available-paid
        histories.append(history)
        if sum(requests):
            rates[i] = sum(r[3] for r in history)/sum(requests)
    need(len(histories) == 180 and min(rates,key=rates.get) == 65, "Máy yếu nhất")
    need(rates[65] == saved["worst_machine"] and sum(x<.9 for x in rates.values()) == saved["below90"]
         and sum(sum(r[4]>0 for r in m)>=3 for m in histories) == saved["machines_short3"], "Đuôi máy")
    for col,key in enumerate(("opening","loaded",None,"served","lost","closing")):
        if key:
            need([sum(m[t][col] for m in histories) for t in range(14)] == saved["daily"][key],key)
    floor = sum(max(0,u-m[-1][-1]) for u,m in zip(case["terminal"],histories,strict=True))
    need(12*floor == saved["terminal_cost_k"],"Hụt sàn")
    return histories[65]


class Facts:
    def __init__(self):
        raw = gzip.decompress((R/"development.json.gz").read_bytes())
        self.review = json.loads((Q/"findings.json").read_bytes())
        self.dia = json.loads((R/"diagnostics.json").read_bytes())
        need(sha256(raw).hexdigest() == self.review["archive_sha256"] == self.dia["source_sha256"] ==
             "2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9","Kho P13")
        archive = json.loads(raw)
        self.records = archive["records"]
        self.methods = archive["controls"] + archive["rules"]
        need(len(self.records)==32 and len(set(self.methods))==23 and len(archive["rules"])==9
             and self.review["method"]==W and self.review["comparator"]==X,"Phạm vi")
        need(archive["phase"]=="development" and self.dia["phase"]=="development_posthoc"
             and self.dia["epochs"]==list(T), "Hậu kiểm")
        case = Path(__file__).with_name("case1.json").read_bytes().replace(b"\r\n",b"\n")
        need(sha256(case).hexdigest()=="1a84f18a725bc814fbef4f165735bb345e7bee7003e55c604fc1d01454417b4f","Bản trích")
        self.machine = replay(json.loads(case), self.records[0])
        self.cards = {}
        for m in self.methods:
            for k in SCENES:
                group = self.cards[k,m] = [rec["panels"][m][k] for rec in self.records]
                for c in group:
                    day = c["daily"]
                    trips, lost, paid = (sum(day[a]) for a in ("visits","lost","served"))
                    need(day["closing"][:-1]==day["opening"][1:] and all(
                        a+b==u+v for a,b,u,v in zip(*(day[key] for key in
                        ("opening","loaded","served","closing")),strict=True)), "Cân tồn")
                    parts = (25*trips,sum(day["closing"]),12*lost,0 if m=="reference" else 300)
                    need(trips==c["trips"]<=604 and lost==c[LOST] and paid==c["served_bundles"]
                         and paid+lost==c["demand_bundles"] and c["met"]==(49*lost<=paid)
                         and paid/(paid+lost)==c["fill_rate"],"Dịch vụ")
                    need(tuple(c[key] for key in ("transport_k","holding_k","shortage_cost_k","revision_k"))==parts
                         and c[COST]==sum(parts) and c["full_k"]==sum(parts)+c["terminal_cost_k"],"Chi phí")
        self.match_csv(R/"observations.csv", self.methods)
        self.match_csv(ROOT/"research/early_service/observations.csv", archive["controls"])
        self.days = {k:[] for k in SCENES}
        for row in rows(Q/"days.csv"):
            k,t = row["scene"],int(row["day"])
            need(row["new"]==W and row["comparator"]==X and row["n"]=="32" and t==len(self.days[k]),"Cặp ngày")
            v = [sum(b["daily"][key][t]-a["daily"][key][t] for a,b in self.pairs(k))
                 for key in ("visits","closing","lost")]
            v.append(25*v[0]+v[1]+12*v[2])
            need(v==[int(row[x]) for x in ("visits","closing","lost",COST)],"Hiệu ngày")
            self.days[k].append(v)
        self.possible = {}
        for k in SCENES:
            need(len(self.days[k])==14 and sum(v[3] for v in self.days[k])==32*self.delta(k),"Phí ngày")
            need(not any(a["met"] and not b["met"] for a,b in self.pairs(k)), "Kỳ mất")
            need(self.count(k,X,4)==self.count(k,W,4)==4, "Bốn kỳ đầu")
            possible = [0]*5
            for j,(r,d) in enumerate(zip(self.cards[k,W],self.dia["records"],strict=True)):
                b = d["observations"][k][W]
                need(d["seed"]==self.records[j]["seed"] and d["position"]==j+1
                     and b["minimum_lost"]==sorted(b["minimum_lost"]) and b["minimum_lost"][4]==r[LOST]
                     and b["required_loss_at_most"]==r["demand_bundles"]//50,"Biên khả thi")
                for loss,minimum in zip(b["minimum_lost"][:4],b["least_total_visits"],strict=True):
                    need((loss<=b["required_loss_at_most"])==(minimum is not None and minimum<=604),"Cận chuyến")
                for i,loss in enumerate(b["minimum_lost"]):
                    possible[i] += loss <= r["demand_bundles"]//50
            need(possible==self.dia["counts"][k][W]["remaining_possible"],"Cận")
            self.possible[k] = possible
        self.top = min(self.methods,key=self.order)
        need(self.top=="p360-w50-c1-s1" and self.top==self.review["top"] and sorted(self.methods,key=self.order)[2]==W
             and all(min(self.count(k,m) for k in SCENES)<29 for m in self.methods),"Hạng và cổng")
        need("1.984 bài phân biệt" in (Q/"README.md").read_text(encoding="utf-8"),"Biên bản bộ kiểm")
        need(all(r["empty_trips"]==sum(r["daily"]["empty"])
                 for group in self.cards.values() for r in group),"Chuyến trống")
        self.segments = 0
        for r in self.records:
            for m in archive["rules"]:
                lines = [r["traces"][r["panels"][m][k]["trace"]] for k in SCENES]
                need(all([v["day"] for v in line]==list(T[:-1]) for line in lines),"Mốc")
                need(len({line[0]["committed"] for line in lines})==1 and
                     all(a["committed"]==b["committed"] for a,b in zip(lines[1][:3],lines[2][:3])),"Chốt")
                self.segments += sum(map(len,lines))
                for k,line in zip(SCENES,lines):
                    item = r["panels"][m][k]
                    plan = r["schedules"][item["decision_hash"]]
                    need(digest(plan)==item["decision_hash"] and digest(line)==item["trace"],"Dấu lịch")
                    for t,step in enumerate(line):
                        wave = [dict(id=i,day=j,target=u) for i,j,u in plan if T[t]<=j<T[t+1]]
                        need(step["remaining"]==604-sum(item["daily"]["visits"][:T[t]]) and
                             len(wave)==sum(item["daily"]["visits"][T[t]:T[t+1]])<=step["quota"]
                             and digest(wave)==step["committed"],"Chuyến tại mốc")
        self.network = self.cards[H,W][0]
        self.steps = {k:self.records[0]["traces"][self.cards[k,W][0]["trace"]] for k in (H,L)}

    def match_csv(self,path,methods):
        seen = set()
        for row in rows(path):
            i,k,m = int(row["position"])-1,row["scene"],row["method"]
            if m not in methods:
                continue
            need(0<=i<32 and (i,k,m) not in seen and int(row["seed"])==self.records[i]["seed"],"Khóa CSV")
            seen.add((i,k,m))
            c = self.cards[k,m][i]
            for key in ("met","decision_hash",COST,"full_k",LOST,"below90","trips","served_bundles"):
                need(str(c[key])==row[key],f"CSV {key}")
        need(len(seen)==len(methods)*32*3,"Thiếu CSV")

    def pairs(self,k):
        return zip(self.cards[k,X],self.cards[k,W],strict=True)

    def order(self,m):
        return (-min(self.count(B,m),self.count(H,m)),
                -(self.avg(B,m,"fill_rate")+self.avg(H,m,"fill_rate"))/2,
                sum(self.avg(k,m) for k in SCENES)/3,
                sum(self.avg(k,m,"empty_trips") for k in SCENES),m)

    def count(self,k,m=W,stop=32):
        return sum(r["met"] for r in self.cards[k,m][:stop])

    def avg(self,k,m=W,key=COST):
        return sum(r[key] for r in self.cards[k,m])/32

    def delta(self,k,key=COST,old=X,new=W):
        return self.avg(k,new,key)-self.avg(k,old,key)

    def weak(self,k,key):
        return sum(r["met"] and r[key]>0 for r in self.cards[k,W])

    def trips(self,k,i,j):
        return sum(self.cards[k,W][0]["daily"]["visits"][i:j])

    def bound(self,i):
        return self.dia["records"][i-1]["observations"][H][W]
