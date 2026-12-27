"""Bản tập viết. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận.

Chỉ tự chạy bản do bạn kiểm soát, sau khi hoàn thiện các hàm TODO.
Bộ chấm của bài chỉ đọc JSON, không gọi tệp này.
"""

import json
from pathlib import Path
import sys


def diagnose(row, design):
    # TODO: trả một chuỗi cho từng mẫu lỗi riêng. Không cộng vào các lô.
    return None


def estimate(rows, fees):
    # TODO: trả 5 giá trị changed, cost_R_k, cost_T_k, ipw_k, aipw_k.
    # Ví dụ đọc lựa chọn đã chốt của một người qua row["R"], row["T"].
    answer = dict(changed=None, cost_R_k=None, cost_T_k=None, ipw_k=None, aipw_k=None)
    return answer


def summarize(lots, t975):
    # TODO: tính từ tám TỔNG hiệu, dùng phương sai mẫu với mẫu số 7.
    return dict(mean_ipw_k=None, mean_aipw_k=None, se_k=None,
                low_k=None, high_k=None, verdict=None)


def main(name):
    root = Path(__file__).resolve().parent
    if not name.isascii() or not name.isalnum():
        raise SystemExit("Chọn mã lần thử gồm chữ Latin và chữ số, ví dụ try1.")
    case = json.loads((root / "case.json").read_text(encoding="utf8"))
    out = json.loads((root / "submission.json").read_text(encoding="utf8"))
    out["checks"] = [diagnose(row, case["design_pct"]) for row in case["probes"]]
    for lot, answer in zip(case["lots"], out["lots"], strict=True):
        answer.update(estimate(lot["rows"], case["fees_k"]))
    out["summary"] = summarize(out["lots"], case["t975"])
    text = json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False)
    with (root / (name + ".json")).open("x", encoding="utf8") as dst:
        dst.write(text + "\n")
    print(out["disclaimer"])
    print(name + ".json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else "try1")
