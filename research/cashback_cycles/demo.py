"""Vietnamese read-only terminal demo for one development market."""

import argparse
import sys

import lab
from .api import run, audit
from .legacy import compare_v1
from .spec import CASES, DISCLAIMER
from .study import SEEDS


def money(x):
    return f"{x:,}".replace(",", " ")


def show(r):
    errors = audit(r)
    if errors:
        raise ValueError(errors)
    old = compare_v1(r["seed"])
    print(DISCLAIMER)
    print(f"P06 • hạt {r['seed']} • {r['scenario']} • {r['n']} thẻ • đơn vị VND")
    print("V1 một kỳ • lợi nhuận thực hiện")
    for k in ("baseline","reference","v1"):
        print(f"  {k:12}  {money(old[k]['score_vnd']):>15}   {old[k]['rule']}")
    print("Nhiều kỳ • quyết định của candidate, tín hiệu chỉ tới sau kỳ")
    print("Kỳ       Ngưỡng    bp      Trần    Giữ quỹ lũy kế    Dồn sớm   Trừ dồn   Tín hiệu cuối")
    used = 0
    for t,(j,p,s) in enumerate(zip(r["decisions"]["candidate"], r["statements"]["candidate"],
                                   r["signals"], strict=True), start=1):
        threshold, bp, cap = r["menu"][j]
        used += p["committed_vnd"]
        print(f"{t:2} {money(threshold):>13} {bp:5} {money(cap):>9} {money(used):>17} "
              f"{p['moved_out_count']:10} {p['moved_in_count']:9}   "
              f"{('mạnh','yếu','hoàn đơn')[s]}")
    print("Ngưỡng, bp và trần cùng bằng 0 là không hứa mới.")
    print("Thu hồi tại các mốc 1–5    " + " | ".join(map(money,r["recoveries"]["candidate"])))
    print("Lịch              Lãi ròng          Chi gộp     Thu hồi      Phí vận hành   Số GD tăng")
    for k,m in r["methods"].items():
        print(f"{k:12} {money(m['score']):>14} {money(m['paid_vnd']):>15} "
              f"{money(m['recovered_vnd']):>12} {money(m['operations_vnd']):>15} "
              f"{money(m['transfer_count']):>12}")
    c = r["methods"]["candidate"]
    print("Ứng viên • quyết toán cả bốn kỳ")
    print(f"Lãi tạm trước hủy muộn            {money(c['interim_profit_vnd'])}")
    print(f"Số GD chuyển ví bị hủy muộn       {money(c['switched_late_count'])}")
    print(f"Thưởng không thu lại được         {money(c['written_off_vnd'])}")
    print(f"Lãi ròng sau quyết toán           {money(c['score'])}")
    print(f"Giá trị chuyển ví còn hiệu lực    {money(c['transfer_vnd'])}")
    print(f"Dồn rồi trừ ở kỳ sau              {money(c['moved_out_vnd'])}")
    print(f"Dư quỹ khi tất cả cùng đạt trần   {money(c['budget_slack_vnd'])}")
    print(f"Lãi sau điều chỉnh trừ best_flat  {money(c['score']-r['methods']['reference']['score'])}")
    print("Sổ khớp, đủ quỹ cho mọi nhánh tín hiệu.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed",type=int,choices=SEEDS,default=5107)
    p.add_argument("--scenario",choices=CASES,default="reversal")
    args = p.parse_args()
    try:
        show(run(args.seed,args.scenario))
        return 0
    except (ValueError, RuntimeError, ArithmeticError) as exc:
        print(DISCLAIMER,str(exc),file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

