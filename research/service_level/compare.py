"""Offline reader for the locked trial. No policy is fit to a new threshold."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json

from . import ADAPTIVE, COHORT, METHODS, NOTICE, SCENES

ROOT = Path(__file__).resolve().parent
EVALUATION = "f447d435d0c73b38a9c35827fd7d846e145abc9d8434ee2cc2b01459dbea0160"


def verified_text(filename, expected):
    """Check and parse the same immutable bytes. Accept LF or checked-out CRLF."""
    data = (ROOT/filename).read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch in {filename}")
    return data.decode("utf-8")


def number(raw, maximum):
    try:
        a = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValueError("Expected a decimal number") from exc
    if not a.is_finite() or not 0<=a<=maximum or a.as_tuple().exponent < -10:
        raise ValueError("Number outside exploratory range")
    return Fraction(a)


def compare(scenario="shift", pct="98", fee="100", terminal="0"):
    """Reprice every observed period. Ratio and admissibility comparisons use integers."""
    if scenario not in SCENES:
        raise ValueError("Use a registered scenario")
    service = number(pct,100)/100
    charge = number(fee,2000)
    endprice = number(terminal,60)
    group = {m:[] for m in METHODS}
    cohort = json.loads(verified_text("cohort.json",COHORT))["evaluation"]
    with StringIO(verified_text("evaluation.csv",EVALUATION),newline="") as table:
        for data in csv.DictReader(table):
            if data["scene"]==scenario:
                group[data["method"]].append(data)
    results = {}
    for m,records in group.items():
        if [int(row["seed"]) for row in records] != cohort:
            raise ValueError("Invalid cohort or missing records")
        ratios, costs, gaps = [],[],[]
        for row in records:
            demand,paid = int(row["demand_bundles"]),int(row["served_bundles"])
            if not 0<=paid<=demand or row["notice"] != NOTICE:
                raise ValueError("Invalid quantities or metadata")
            f = Fraction(paid,demand) if demand else Fraction(1)
            ratios.append(f)
            gaps.append(max(Fraction(0),service-f))
            cost = int(row["transport_k"])+int(row["holding_k"])+12*(demand-paid)
            cost += (3 if m in ADAPTIVE else 0)*charge + int(row["terminal_shortfall_bundles"])*endprice
            costs.append(cost)
        n = len(records)
        limit = sorted(ratios)[4] # Order statistic 5 fixed before evaluation.
        results[m] = dict(num_pass=sum(r>=service for r in ratios),ceiling=limit,certified=limit>=service,
                          mean_cost_k=sum(costs)/n,miss_pp=sum(gaps)/n*100)
    return dict(sorted(results.items(),key=lambda pair: (pair[1]["mean_cost_k"],METHODS.index(pair[0]))))


def machine_details(seed,scenario,method):
    """Reconstruct a period for diagnostics after the fact; never pass latent data into a planner."""
    from .study import register
    from . import api
    register()
    if method not in METHODS:
        raise ValueError("Choose an existing policy")
    data = api.run(seed,scenario)
    machine = data["machine"][method]
    rows = []
    for i,(d,s,mask) in enumerate(zip(machine["demand"],machine["served"],machine["short_days_mask"])):
        if d==0:
            continue
        rows.append(dict(index=i,ratio=Fraction(s,d),served=s,demand=d,
                         failed_days=[j for j in range(14) if (mask>>j)&1]))
    rows.sort(key=lambda row:(row["ratio"],row["index"]))
    return data["methods"][method],rows


def main():
    cmd=argparse.ArgumentParser(description=NOTICE)
    cmd.add_argument("--scenario",choices=SCENES,default="shift")
    cmd.add_argument("--pct",default="98",help="Minimum volume fill rate in percent, 0..100")
    cmd.add_argument("--fee",default="100",help="Charge per revision, 0..2000 thousand VND")
    cmd.add_argument("--terminal",default="0",help="Terminal deficit price, 0..60 thousand VND")
    cmd.add_argument("--seed",type=int,help="Also inspect an assigned period")
    cmd.add_argument("--method",choices=METHODS,default="premium")
    args=cmd.parse_args()
    print(NOTICE)
    rows=compare(args.scenario,args.pct,args.fee,args.terminal)
    print(f"Đọc lại 150 kỳ đánh giá • {args.scenario} • tối thiểu {args.pct}% • nghìn đồng / 14 ngày")
    print(f"Phí mỗi lần sửa {args.fee} • giá hụt tồn cuối {args.terminal} • giữ nguyên lịch")
    print("Lịch         Chi trung bình    Kỳ đạt   Trần phục vụ   Hụt TB (đpt)   Đủ bằng chứng")
    for key,item in rows.items():
        print(f'{key:11} {float(item["mean_cost_k"]):14.2f}       {item["num_pass"]:3}       '
              f'{float(item["ceiling"]):9.5%}      {float(item["miss_pp"]):8.4f}       '
              f'{"Có" if item["certified"] else "Chưa"}')
    qualified = [m for m,v in rows.items() if v["certified"]]
    print("Rẻ nhất theo giá trị mẫu sau khi lọc", qualified[0] if qualified else "không có lịch đạt")
    print("Dùng để phân tích độ nhạy. Tỷ lệ tính bằng phân số trước khi làm tròn.")
    if args.seed is not None:
        summary,personal = machine_details(args.seed,args.scenario,args.method)
        print(f"Hậu kiểm riêng hạt {args.seed} • {args.method} • "
              f'{summary["machine_days_short"]} máy-ngày thiếu • hiển thị năm máy kém nhất')
        for item in personal[:5]:
            miss = ", ".join(map(str,item["failed_days"])) or "không"
            print(f'Chỉ số máy giả lập {item["index"]:3}   {item["served"]}/{item["demand"]} bó   '
                  f'{float(item["ratio"]):7.2%}    Ngày hụt {miss}')


if __name__=="__main__":
    main()
