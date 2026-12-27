"""Small deterministic checks of teaching examples, published scores and local references."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal, ROUND_CEILING
from fractions import Fraction as F
from itertools import product
from math import ceil
from pathlib import Path
import re
import sys
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
CODES = tuple(f"P{i:02d}" for i in range(1, 17))


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def parse_number(s):
    return Decimal(s.strip().replace("−", "-").replace(".", "").replace(",", ".").strip("*%"))


def rows(name):
    return [[c.strip() for c in s.strip("|").split("|")] for s in read(name).splitlines()
            if s.startswith("|") and "---" not in s]


def csv_rows(name):
    return list(csv.DictReader(read(name).splitlines()))


def profile(code):
    return f"projects/{code}/README.md"


def lesson(code):
    return f"training/labs/{code.lower()}/answers/README.md"


def audit_docs():
    docs = [profile(k) for k in CODES]
    docs.extend(p.relative_to(ROOT).as_posix() for p in (ROOT/"training").rglob("*.md"))
    docs.extend(["commercial/README.md", "commercial/COSTS.md", "commercial/DEMO.md",
                 "research/CHALLENGE.md"])
    for name in docs:
        page = read(name)
        for ref in re.findall(r"\]\(([^)]+)\)", page):
            if ref.startswith(("https://", "http://", "#")):
                continue
            dest = ((ROOT / name).parent / ref.split("#")[0]).resolve()
            if not dest.is_relative_to(ROOT) or not dest.exists():
                raise ValueError(f"Broken link {name}: {ref}")
    # Structural presence is a necessary condition, not a grade for the content.
    for code in CODES:
        page = read(profile(code))
        heads = [h for h in re.finditer(r"^## (.+)", page, flags=re.M)
                 if not h.group(1).startswith(("Mô hình toán", "Mở rộng theo khối"))]
        titles = [m.group(1) for m in heads[:5]]
        required = ("Kiến thức", "Đề bài", "Bài giải", ("Thực hành", "Thí nghiệm"),
                    ("Thực tế", "Triển khai"))
        prefix = page[:heads[0].start()]
        cli = "lab" if int(code[1:]) < 13 else "extended"
        if (len(titles) != 5 or not all(t.startswith(p) for t, p in zip(titles, required))
                or "?" not in page.splitlines()[0] or NOTICE not in prefix
                or f"{cli}.py run {code} --profile small --seed 42" not in prefix):
            raise ValueError(f"Heading or CLI drift {code}")
        solution = page[heads[2].end():heads[3].start()]
        for target in ("model.py", "audit.py", f"test_{code.lower()}.py"):
            if f"]({target})" not in solution:
                raise ValueError(f"Missing solution reference {code}: {target}")
    return len(docs)


def contact(values, caps):
    return max(sum(row[j] for row,j in zip(values, plan) if j >= 0)
               for plan in product([-1,0,1], repeat=len(values))
               if all(plan.count(k)<=caps[k] for k in (0,1)))


def examples():
    """Recalculate the 16 opening examples without calling the project solvers."""
    checks = {}
    # Tie each computed illustration to its actual position in the guide.
    def check(code, actual, expected, *tokens):
        page = read(profile(code)).split("## Đề bài")[0]
        if actual != expected or not all(t in page for t in tokens):
            raise ValueError(f"Opening example {code}: {actual!r}, reread its source")
        checks[code] = actual

    values = [[int(x),int(y)] for k,x,y in rows(profile("P01"))[1:4]]
    check("P01", (contact(values,(1,2)), contact(values,(0,2))), (225,135), "225","150","170","135")
    check("P02", F(12+10+14,5)-F(12,3), F(32,10), "7,2","3,2","1,5","2,5")
    net = F((8000*200-60000*10)*90,365*10000)
    check("P03", round(float(net),2), 24.66, "39,45","14,79","24,66")
    check("P04", 500*F(8,100)-600*F(12,1000)-5-600*F(2,100)*F(1,2),
          F(218,10),"21,8","EAD 600")
    check("P05", (F(7,10)-F(4,10))*F(6,10), F(18,100), "0,18")
    check("P06", [min(15000,n//100) if n>=10**6 else 0 for n in [10**6,999999]],
          [10000,0],"999.999","10.000","15.000")
    check("P07", contact([[90,90],[80,-1]],(1,1)),170,"90","80","170")
    check("P08", (10+F(4,2))/F(3,2),8,"0,625","1,5 = 8")
    checks9=[]
    for order in ((0,1),(1,0)):
        finish=served=0
        for k in order:
            finish += (20,10)[k]
            served += finish <= (60,15)[k]
        checks9.append(served)
    check("P09", checks9, [1,2],"20 phút","phút 60","10 phút","phút 15")
    check("P10", [(6-5)-5,(60-50)-5],[-4,5],"−4","+5","9 nghìn")
    check("P11", (100-60)*(1+F(3,4)),70,"70 nghìn-ngày","35")
    check("P12", round(100*(1-.95**6),2),26.49,"26{,}49","0{,}05/6")
    # Enumerate all precommitted refill choices, even paid empty trips.
    def cost(plan):
        stock,total=2,0
        for target,demand in zip(plan,(1,4)):
            if target is not None:
                stock=max(stock,target)
                total+=3
            total+=6*max(0,demand-stock)
            stock=max(stock-demand,0)
            total+=stock
        return total
    check("P13",[cost((None,None)),cost((5,None)),min(map(cost,product([None,*range(6)],repeat=2)))],
          [19,7,4],"= 19","= 7","= 4")
    def cover(sites):
        candidates=[]
        for plan in product([None,*sites],repeat=3):
            distances=[abs(i-j) for i,j in zip((0,1,20), plan) if j is not None]
            if max(distances,default=0)<=1 and all(plan.count(s)<=2 for s in sites):
                candidates.append((len(distances),-sum(distances)))
        return max(candidates)
    check("P14",[cover((0,1)),cover((0,20))],[(2,0),(3,-1)],"0 và 20","1 mét")
    check("P15",[[-40,-5,0,100,120][ceil(5*q)-1] for q in (.3,.5)],[-5,0],"30%","50%")
    check("P16",[5*5-5,4*15-10],[20,50],"lời 20","= 50")
    return checks


def compare(code, cells, numbers):
    for cell,n in zip(cells, numbers, strict=True):
        decimals = len(cell.partition(",")[2].strip("*%"))
        q = f"{n:.{decimals}f}"
        if parse_number(cell) != Decimal(q):
            yield f"{code} {cell} -> {q}"


def tables():
    """Compare using the decimal places printed for each Markdown cell."""
    groups = [
        ("P01", "mode", ("milp","top1","top3","dual","unpriced"),
         ("variables","solve_s","forecast","kpi"), "42"),
        ("P02", "variant", ("fixed","isolated","coordinate","uncached","joint"),
         ("estimated","actual","solve_ms"), None),
        ("P03", "scenario", ("tight","default","wide","low_spread"),
         ("forecast","kpi","baseline"), "17"),
    ]
    for code, mode, keys, cols, seed in groups:
        data = csv_rows(f"projects/{code}/study.csv")
        body = rows(profile(code))[-len(keys):]
        for key, cells in zip(keys,body,strict=True):
            sub = [r for r in data if r[mode]==key and (seed is None or r["seed"]==seed)]
            yield from compare(code+" "+key,cells[1:], [mean(float(x[c]) for x in sub) for c in cols])

    grouped = {}
    studies = csv_rows("projects/P13/development.csv")
    for line in studies:
        grouped.setdefault(line["case"],{}).setdefault(line["seed"],{})[line["method"]] = line
    if len(studies)!=105 or len(grouped)!=7:
        raise ValueError("P13 scenario grid")
    cells = rows(profile("P13"))
    for key,row in zip(("baseline","solve","buffered"),cells[1:4],strict=True):
        entries = [v[key] for v in grouped["default"].values()]
        stats = [mean(float(x[c]) for x in entries)*m for c,m in (
            ("trips",1),("shortage_bundles",1),("fill_rate",100),
            ("average_idle_k",1),("transport_k",1),("kpi",-1))]
        yield from compare("P13 "+key,row[1:],stats)
    for (name,sample),row in zip(grouped.items(),cells[5:],strict=True):
        delta = [float(x["solve"]["kpi"])-float(x["baseline"]["kpi"]) for x in sample.values()]
        yield from compare("P13 "+name,row[1:4],[mean(delta),stdev(delta),min(delta)])
        if row[-1] != f"{sum(d>0 for d in delta)}/5":
            yield "P13 number of wins"
    studied=csv_rows("projects/P16/study.csv")
    paper=read(profile("P16"))
    for key in ("standard","cut_half","cut_all","dev_half","no_time"):
        net=mean(float(r["kpi"]) for r in studied if r["variant"]==key and r["policy"]=="solve")
        vn=f"{net:,.2f}".translate(str.maketrans(",.",".,"))
        if vn not in paper:
            yield f"P16 {key} {vn}"


def price_review():
    estimates = csv_rows("commercial/estimate.csv")
    costs = rows("commercial/COSTS.md")
    roles = ("product","data","optimization","engineering","qa")
    for r in estimates:
        days = sum(int(r[k+"_days"]) for k in roles)
        base = sum(int(r[k+"_days"])*int(r[k+"_vnd_per_day"]) for k in roles)
        base += sum(int(r[k+"_vnd"]) for k in ("hosting","licenses","extra_testing","warranty"))
        net = base*(1+Decimal(r["contingency"]))/(1-Decimal(r["margin"]))
        rounded = int(net.to_integral_value(rounding=ROUND_CEILING))
        fee = next(x for x in costs if x[0].startswith(r["project"]))
        column = ("Thấp","Cơ sở","Cao").index(r["scenario"])+1
        if (days!=int(r["person_days"]) or rounded!=int(r["pretax_vnd"])
                or rounded!=parse_number(fee[column])):
            raise ValueError(f"Pricing discrepancy {r['project']}")
    return len(estimates)


def main():
    global ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Read docs and CSVs from this source tree")
    ROOT = parser.parse_args().root.resolve()
    print(NOTICE)
    print("Document inventory:", audit_docs(), "Hand examples:",len(examples()),
          "Quotes:",price_review())
    issues = list(tables())
    for issue in issues:
        print(issue)
    print("Displayed table deviations:",len(issues))
    return int(bool(issues))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
