"""Display the locked development tables. No external files or arguments supplying data."""
from __future__ import annotations

import argparse
import json
from statistics import fmean

from .experiment import NAMES, NOTICE, SAVE, SEEDS, REPS, sources
from .checks import require


def number(x, decimals=2):
    return f"{x:,.{decimals}f}".translate(str.maketrans(".,", ",."))


def render():
    d = json.loads(SAVE.read_text(encoding="utf-8"))
    require(d["sources"] == sources() and d["seeds"] == list(SEEDS) and d["trials_per_seed"] == REPS,
            "development provenance")
    require(d["disclaimer"] == NOTICE, "notice")
    lines = ["# Bảng đối chiếu P12 theo từng giả định", "", NOTICE, "",
             "[Diễn giải](README.md) · [Giao thức](PROTOCOL.md) · [Số liệu gốc](development.json)", "",
             "Mỗi ô tổng hợp 30 lịch với 10.000 lượt trên mỗi lịch. Tỷ lệ và công suất tính bằng %. "
             "Công suất để trống nếu không có nhóm dương. Báo nhầm là ít nhất một quyết định chọn "
             "nhóm không dương. Có hại chỉ tính nhóm âm. Khi không có nhóm tương ứng, xác suất "
             "biến cố bằng 0 theo định nghĩa. Mức 0 sau làm tròn không khẳng định bất khả xảy ra.", "",
             "## Quỹ và độ chính xác ở cỡ mẫu cuối", "",
             "Phương sai giả định dùng mọi cặp đã định, chưa tính chọn lọc do dừng. "
             "Đơn vị là bình phương nghìn đồng trên người. Cam kết là nghìn đồng.", "",
             "| Phương pháp | Cặp định trước | Cam kết trung bình | Cam kết lớn nhất | Phương sai |",
             "|---|---:|---:|---:|---:|"]
    def row(*vals):
        lines.append("| " + " | ".join(map(str, vals)) + " |")
    for name in NAMES:
        plans = [trace["plans"][name] for trace in d["traces"]]
        row(name, number(fmean(sum(p["pairs"]) for p in plans)),
            number(fmean(p["committed_k"] for p in plans)), max(p["committed_k"] for p in plans),
            number(fmean(p["variance"] for p in plans), 6))
    labels = dict(null="Mọi hiệu ứng bằng 0", benefit="Ba nhóm có lợi", mixed="Ba dấu khác nhau",
                  delayed="Ba dấu khác nhau, trễ bảy ngày", volatile="Mọi hiệu ứng bằng 0, độ lệch chuẩn tăng 50%")
    for mode, group in d["methods"].items():
        lines.extend(["", "## "+labels[mode]+" ("+mode+")", "",
                      "SE là sai số chuẩn Monte Carlo của tỷ lệ báo nhầm, tính theo điểm phần trăm. "
                      "Cột tích phân là đối chiếu xác suất báo nhầm theo mô hình chuẩn.", "",
                      "| Phương pháp | Báo nhầm | SE | Tích phân | Có hại | Bỏ sót | Chọn sai | Công suất | Dừng sớm |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for name, m in group.items():
            f = m["fwer"]
            row(name, *(number(100*f[k], 4) for k in ("mean", "se", "integral")),
                *(number(100*m[k]["mean"], 4) if k in m else "—"
                  for k in ("harm", "missed", "wrong", "power", "early")))
        lines.extend(["", "Cặp dư là số đã nhận nhưng chưa dùng trong quyết định. "
                      "Ngày tính tới mốc chốt muộn nhất của ba nhóm. Tiền tính bằng nghìn đồng trong 90 ngày. "
                      "Ba thành phần của tổn thất gồm phí, mất trong khi thử và mất do quyết định sau chốt.", "",
                      "| Phương pháp | Cặp nhận | Cặp dư | Ngày | Phí | Lãi | Mất khi thử | Mất sau chốt | Tổn thất |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for name, m in group.items():
            row(name, *(number(m[k]["mean"]) for k in ("pairs", "unused", "days", "spent_k", "profit_k",
                                                     "trial_loss_k", "selection_loss_k", "regret_k")))
    lines.extend(["", "## Hiệu ghép cặp theo cùng lần thử", "",
                  "Mỗi ô ghi trung bình và sai số chuẩn Monte Carlo trong ngoặc. "
                  "Hiệu báo nhầm và công suất tính bằng điểm phần trăm. "
                  "Ở nhóm cuối lấy trễ nhãn trừ không trễ cho cùng phương pháp. "
                  "Số được làm tròn sau khi tính hiệu.", "",
                  "| Tình huống | So sánh | Δ báo nhầm | Δ công suất | Δ cặp | Δ phí | Δ lãi |",
                  "|---|---|---:|---:|---:|---:|---:|"])
    for mode, group in d["differences"].items():
        for key, m in group.items():
            def cell(k):
                if k not in m:
                    return "—"
                s = 100 if k in ("fwer", "power") else 1
                return number(s*m[k]["mean"], 3)+" ("+number(s*m[k]["se"], 3)+")"
            row(mode, key, *(cell(k) for k in ("fwer", "power", "pairs", "spent_k", "profit_k")))
    return "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False, description=NOTICE)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--save", action="store_true")
    action.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    path = SAVE.with_name("TABLES.md")
    output = render()
    if args.save:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(output)
    elif args.verify:
        require(path.read_text(encoding="utf-8") == output, "table mismatch")
        print(NOTICE, "OK")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()

