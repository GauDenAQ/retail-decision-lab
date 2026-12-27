"""Independent audit command, no numerical libraries required."""
import argparse
import json
import sys

from . import NOTICE
from .verify import verify


def display(data):
    g = data["gates"]
    p = data["primary"]
    h = data["post_hoc"]
    t = h["tradeoffs"]
    leg = next(r for r in h["es_price_sensitivity"] if r["price"] == .3)
    print(NOTICE)
    print(f'P04 | {data["portfolios"]} danh mục | {data["execution"]["batches"]} lô'
          f' | {data["methods"]} phương án | {data["rows"]} dòng đã kiểm')
    print("ĐĂNG KÝ  |  conditional − scalar  |  nghìn đồng / 3.000 hồ sơ / 12 tháng")
    print("Rủi ro", g["risk"]["status"])
    for name, r in g["risk"]["arms"].items():
        print(f'  {name:<12} {r["events"]}/1000  p={r["p"]:.8g}  cận trên 95%={r["upper95"]:.6%}')
    e = g["economic"]
    print(f'Kinh tế {e["status"]}  Δ={p["mean"]:.6f}  cận dưới 95%={e["lower95"]:.6f}'
          f'  p={e["p"]:.8g}  thắng/hòa/thua={p["wins"]}/{p["ties"]}/{p["losses"]}')
    print("HẬU KIỂM  |  chỉ mô tả, không thay hai cổng")
    print(f'  {t["wins_higher_es"]}/{p["wins"]} lần thắng có ES95 phụ cao hơn,'
          f' {t["wins_higher_frequency"]}/{p["wins"]} có tần suất thiếu phụ cao hơn.')
    print(f'  ΔES95={data["paired"]["aux_es95_k"]["mean"]:.6f}  λ hòa vốn={h["es_break_even"]:.8f}')
    print(f'  λ=0.30  Δ sau phí={leg["mean"]:.6f}  SE={leg["se"]:.6f}  thắng={leg["wins"]}')
    for name, r in h["conditional_groups"].items():
        print(f'  {name:<10} n={r["n"]}  Δ={r["mean"]:.6f}  đóng góp={r["contribution"]:.6f}')
    print("Đã đối chiếu 5 tệp công khai. Chưa dựng lại nghiệm từ hồ sơ gốc bằng lệnh này.")


def main():
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", help="Kiểm đủ 5 tệp, cũng là mặc định")
    parser.add_argument("--json", action="store_true", help="In báo cáo dạng JSON")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        data = verify()
    except Exception as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, error=f"{type(exc).__name__} {exc}"),
                         ensure_ascii=False))
        return 1
    if args.json:
        print(json.dumps(data, allow_nan=False, ensure_ascii=False))
    else:
        display(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
