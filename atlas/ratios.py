"""Đối chiếu số học trong bài VietinBank. Python từ 3.10, chỉ thư viện chuẩn.

    python -B -S -X utf8 atlas/ratios.py
    python -B -S -X utf8 atlas/ratios.py --check
    python -B -S -X utf8 atlas/ratios.py --json

Nguồn và vị trí trong các PDF xem [mục 1](VIETINBANK.md#1-đọc-đúng-quy-mô-và-mẫu-số).
Thanh toán trong nước xem [mục 2](VIETINBANK.md#2-những-năng-lực-ngân-hàng-đã-mô-tả-công-khai).
Số đầu vào được chép tay. Không tải PDF. Khớp phép tính chưa xác nhận khâu
chép số, tính chính xác của báo cáo hoặc công thức nội bộ của ngân hàng.
"""
import argparse
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
import json
import sys

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SOURCE = "VIETINBANK.md#1-đọc-đúng-quy-mô-và-mẫu-số"
PAY_SOURCE = "VIETINBANK.md#2-những-năng-lực-ngân-hàng-đã-mô-tả-công-khai"

# Triệu đồng. Số dư 31/12/2025 và 30/09/2026. BCTC hợp nhất quý III/2026,
# PDF 3–4 và thuyết minh 9 (PDF 42). Đối chiếu 2025 ở BCTC kiểm toán PDF 8–9.
BALANCE = {
    "assets": (2767699300, 2951844765),
    "liabilities": (2588044295, 2744379208),
    "equity": (179655005, 207465557),
    "loans": (1992272868, 2141457799),
    "allowance": (34810365, 41352565),
    "net_loans": (1957462503, 2100105234),
    "demand": (445508702, 440840324),
    "term": (1335632038, 1489746730),
    "special": (5787395, 5248573),
    "escrow": (6803922, 8465392),
    "deposits": (1793732057, 1944301019),
}

# Triệu đồng. Lũy kế 9 tháng 2025 và 9 tháng 2026. BCTC hợp nhất quý III/2026,
# PDF 6 dòng I–XI và thuyết minh 14 (PDF 45). Chi phí lấy theo độ lớn.
INCOME = {
    "interest_income": (104550323, 140003055),
    "interest_cost": (56056774, 78071632),
    "net_interest": (48493549, 61931423),
    "service_income": (9131953, 12098943),
    "service_cost": (4499944, 5496775),
    "net_service": (4632009, 6602168),
    "fx": (2565167, 3179638),
    "trading": (667444, 25551),
    "investment": (135812, 444608),
    "other": (7007203, 7704729),
    "dividends": (369023, 252150),
    "operating_cost": (17388328, 19802300),
    "before_provisions": (46481879, 60337967),
    "credit_cost": (16947139, 20781334),
    "pretax": (29534740, 39556633),
    "guarantees": (1380857, 1826040),
}

# Bảng thanh toán trong nước. Hồ sơ công bố 25/11/2026, PDF 44 mục b(i).
# Hai cột là 6 và 9 tháng 2026. Tỷ lệ tăng so với 9 tháng 2025 đã làm tròn.
PAYMENTS = {
    "count_million": ("2559.99", "3983.80"),
    "value_trillion_vnd": ("43584.17", "64107.72"),
    "count_yoy_pct": "24.78",
    "value_yoy_pct": "17.51",
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pct(x, y):
    require(y > 0, "Mẫu số phải dương")
    return D(100) * D(x) / D(y)


def growth(before, after):
    return pct(after-before, before)


def rounded(x, places):
    return D(x).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def calculate(balance, income, payments):
    result = {}
    for i, (day, period) in enumerate((("2025-12-31", "9M2025"), ("2026-09-30", "9M2026"))):
        b = {k: pair[i] for k, pair in balance.items()}
        require(b["assets"] == b["liabilities"]+b["equity"], "Hai phía bảng cân đối")
        require(b["loans"]-b["allowance"] == b["net_loans"], "Dự phòng cho vay")
        # Phép đối chiếu gần đúng với biểu đồ CASA, không định nghĩa CASA nội bộ.
        residual = b["demand"] + b["special"] + b["escrow"]
        require(residual+b["term"] == b["deposits"], "Bốn dòng tiền gửi")
        result[day] = {
            "residual_million_vnd": residual,
            "residual_pct": pct(residual, b["deposits"]),
            "demand_only_pct": pct(b["demand"], b["deposits"]),
        }
        p = {k: pair[i] for k, pair in income.items()}
        require(p["interest_income"]-p["interest_cost"] == p["net_interest"], "Lãi thuần")
        require(p["service_income"]-p["service_cost"] == p["net_service"], "Dịch vụ thuần")
        adj_i = p["net_interest"] - p["guarantees"]
        adj_s = p["net_service"] + p["guarantees"]
        pair_total = p["net_interest"] + p["net_service"]
        require(adj_i+adj_s == pair_total, "Chuyển nhóm phí bảo lãnh")
        total = pair_total + sum(p[k] for k in ("fx", "trading", "investment", "other", "dividends"))
        require(total-p["operating_cost"] == p["before_provisions"], "Tổng thu nhập trừ chi phí")
        require(p["before_provisions"]-p["credit_cost"] == p["pretax"], "Lợi nhuận trước thuế")
        result[period] = {
            "interest_ex_guarantees_million_vnd": adj_i,
            "service_incl_guarantees_million_vnd": adj_s,
            "sum_interest_service_million_vnd": pair_total,
            "income_million_vnd": total,
            "cir_pct": pct(p["operating_cost"], total),
        }

    def change(key):
        return balance[key][1] - balance[key][0]

    first, last = result["2025-12-31"], result["2026-09-30"]
    change_residual = last["residual_million_vnd"]-first["residual_million_vnd"]
    require(change("term")+change_residual == change("deposits"), "Biến động số dư")
    key = "service_incl_guarantees_million_vnd"
    result["comparison"] = {
        "assets_ytd_pct": growth(*balance["assets"]),
        "loans_ytd_pct": growth(*balance["loans"]),
        "deposits_ytd_pct": growth(*balance["deposits"]),
        "deposits_delta_million_vnd": change("deposits"),
        "term_delta_million_vnd": change("term"),
        "residual_delta_million_vnd": change_residual,
        "residual_delta_pp": last["residual_pct"]-first["residual_pct"],
        "simple_loan_deposit_pct_not_ldr": pct(balance["loans"][1], balance["deposits"][1]),
        "pretax_yoy_pct": growth(*income["pretax"]),
        "service_yoy_pct": growth(*income["net_service"]),
        "service_incl_guarantees_yoy_pct": growth(result["9M2025"][key], result["9M2026"][key]),
    }
    n6, n9 = map(D, payments["count_million"])
    v6, v9 = map(D, payments["value_trillion_vnd"])
    require(n9 >= n6 > 0 and v9 >= v6 > 0, "Lũy kế thanh toán")
    result["domestic_payments"] = {
        "q3_count_million": n9-n6,
        "q3_value_trillion_vnd": v9-v6,
        "nine_month_mean_million_vnd": v9/n9,
        "mean_yoy_pct_approx": growth(100+D(payments["count_yoy_pct"]),
                                       100+D(payments["value_yoy_pct"])),
    }
    return result



def verify(result):
    # Mốc đối chiếu theo đơn vị trong tên trường, làm tròn duy nhất ở cuối.
    expected = {
        "2025-12-31": {"residual_million_vnd": "458100019", "residual_pct": "25.539",
                       "demand_only_pct": "24.837"},
        "2026-09-30": {"residual_million_vnd": "454554289", "residual_pct": "23.379",
                       "demand_only_pct": "22.673"},
        "9M2025": {"interest_ex_guarantees_million_vnd": "47112692",
                   "service_incl_guarantees_million_vnd": "6012866",
                   "sum_interest_service_million_vnd": "53125558",
                   "income_million_vnd": "63870207", "cir_pct": "27.22"},
        "9M2026": {"interest_ex_guarantees_million_vnd": "60105383",
                   "service_incl_guarantees_million_vnd": "8428208",
                   "sum_interest_service_million_vnd": "68533591",
                   "income_million_vnd": "80140267", "cir_pct": "24.71"},
        "comparison": {
            "assets_ytd_pct": "6.65", "loans_ytd_pct": "7.49", "deposits_ytd_pct": "8.39",
            "deposits_delta_million_vnd": "150568962", "term_delta_million_vnd": "154114692",
            "residual_delta_million_vnd": "-3545730", "residual_delta_pp": "-2.16",
            "simple_loan_deposit_pct_not_ldr": "110.14", "pretax_yoy_pct": "33.93",
            "service_yoy_pct": "42.53", "service_incl_guarantees_yoy_pct": "40.17",
        },
        "domestic_payments": {
            "q3_count_million": "1423.81", "q3_value_trillion_vnd": "20523.55",
            "nine_month_mean_million_vnd": "16.09", "mean_yoy_pct_approx": "-5.83",
        },
    }
    require(result.keys() == expected.keys(), "Thiếu hoặc thừa kỳ")
    for period, targets in expected.items():
        require(result[period].keys() == targets.keys(), period)
        for field, value in targets.items():
            ref = D(value)
            actual = result[period][field]
            require(rounded(actual, -ref.as_tuple().exponent) == ref, period+" / "+field)
    return sum(map(len, expected.values()))


def vn(x):
    return f"{rounded(x, 2):,.2f}".translate(str.maketrans(".,", ",."))


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Chỉ in trạng thái đối chiếu")
    mode.add_argument("--json", action="store_true", help="Xuất kết quả, số thập phân dạng chuỗi")
    args = cli.parse_args()
    with localcontext() as ctx:
        ctx.prec = 40
        r = calculate(BALANCE, INCOME, PAYMENTS)
        n = verify(r)
    if args.json:
        print(json.dumps({"notice": NOTICE, "source": SOURCE, "payments_source": PAY_SOURCE,
                          "checked": n, "values": r}, ensure_ascii=False, indent=2,
                         default=lambda x: str(rounded(x, 6))))
        return
    print(NOTICE)
    print(f"Khớp {n} mốc số học từ số liệu công khai chép tay. Nguồn {SOURCE} và {PAY_SOURCE}")
    if not args.check:
        c = r["comparison"]
        p = r["domestic_payments"]
        print("30/09/2026 so với 31/12/2025")
        print(f"Tài sản +{vn(c['assets_ytd_pct'])}%, cho vay trước dự phòng +{vn(c['loans_ytd_pct'])}%, "
              f"tiền gửi khách hàng +{vn(c['deposits_ytd_pct'])}%.")
        print(f"Tỷ trọng tiền gửi ngoài phần có kỳ hạn đổi {vn(c['residual_delta_pp'])} điểm phần trăm.")
        print("Chín tháng 2026 so với cùng kỳ")
        print(f"Lãi thuần dịch vụ +{vn(c['service_yoy_pct'])}%, "
              f"nếu chuyển phí bảo lãnh vào dịch vụ +{vn(c['service_incl_guarantees_yoy_pct'])}%.")
        print(f"Giá trị bình quân mỗi thanh toán trong nước {vn(p['nine_month_mean_million_vnd'])} "
              f"triệu đồng, thay đổi ước tính {vn(p['mean_yoy_pct_approx'])}%.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
