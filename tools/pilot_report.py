"""Render the comparison appendix from the released statistics without model access."""

import argparse
import csv
import io
import json

from statistics import fmean

import lab  # noqa: F401
from workbench.revision import PUBLIC, ROSTER, CASES, ROOT, verify, require, DISCLAIMER

TITLES = {
    "pricing": ("P02", "Gói dịch vụ", "Giảm mức bỏ lỡ lớn nhất", "Tối đa hóa kỳ vọng danh nghĩa"),
    "deposits": ("P03", "Ưu đãi tái tục", "Bảo vệ trước nhiều đường cong", "Tối ưu danh nghĩa"),
    "reserves": ("P04", "Vốn dự phòng", "Dự phòng theo vùng", "Đệm cố định 5%"),
    "shifts": (
        "P09",
        "Bố trí ca làm",
        "Quyết định qua hai mốc quan sát",
        "Đổi ca theo tải và ưu tiên hạn gần nhất",
    ),
    "refill": (
        "P13",
        "Tiếp quỹ",
        "Cập nhật theo nhu cầu bị che khi hết quỹ",
        "Lịch cố định từ dự báo nhiều đường",
    ),
}
CASELABELS = {"base": "Cơ sở", "shift": "Dịch chuyển", "reversal": "Đảo chiều"}
INDICATORS = {
    "pricing": [
        ("new_customers", "Số lượt chọn gói kỳ vọng", 1),
        ("watch_high_fee_pct", "Phí cao trong nhóm theo dõi (%)", 1),
        ("other_high_fee_pct", "Phí cao ở nhóm còn lại (%)", 1),
        ("overhead_k", "Chi phí cố định", 1),
    ],
    "deposits": [
        ("contacts", "Lượt liên hệ", 1),
        ("negative_paths", "Đường có lãi âm trên 256", 1),
        ("cost_k", "Chi phí", 1),
        ("internal_k", "Tiền chuyển nội bộ", 1),
    ],
    "reserves": [
        ("over_count", "Lượt vượt tổng vốn trên 100", 100),
        ("regions_over_count", "Số vùng vượt mỗi lượt", 1),
        ("reserve_pct", "Dự phòng (%)", 1),
        ("excess_k", "Vượt vốn", 1),
    ],
    "shifts": [
        ("on_time", "Đúng hạn", 1),
        ("p95_wait_min", "P95 chờ mỗi ngày (phút)", 1),
        ("backlog", "Còn tồn", 1),
        ("moved_staff", "Người đổi ca", 1),
    ],
    "refill": [
        ("fill_rate", "Đáp ứng nhu cầu (%)", 100),
        ("shortage_bundles", "Bó thiếu", 1),
        ("trips", "Chuyến", 1),
        ("terminal_cost_k", "Phạt cuối kỳ", 1),
    ],
}


def fmt(v, digits=2):
    if v is None:
        return "—"
    return f"{v:,.{digits}f}".replace(",", " ").replace(".", ",")


def prob(v):
    if v is None:
        return "—"
    return "<0,0001" if v < 0.0001 else fmt(v, 4)


def outcome(row):
    return "/".join(str(row[k]) for k in ("wins", "ties", "losses"))


def interval(row):
    if row["ci95"] is None:
        return "—"
    return "[" + " đến ".join(fmt(a) for a in row["ci95"]) + "]"


def group_scores(raw):
    clusters = {n: {} for n in ROSTER}
    for row in csv.DictReader(io.StringIO(raw)):
        group = clusters[row["study"]].setdefault(int(row["seed"]), {})
        group.setdefault(row["scenario"], {})[row["method"]] = float(row["score"])
    return clusters


def gains(rows, other="reference"):
    return {
        seed: fmean(slot[c]["candidate"] - slot[c][other] for c in CASES)
        for seed, slot in rows.items()
    }


def report(doc, raw):
    out = [
        "# Kiểm định năm chính sách qua ba tình huống",
        "",
        DISCLAIMER,
        "",
        "Mỗi hàng chính có 100 hạt độc lập trong mô phỏng. Mỗi hạt đóng góp trung bình ba chênh lệch điểm của phương án mới so với đối chứng đã chọn trước. Đây là quy ước đánh giá. Chưa có dữ liệu về tỷ trọng các tình huống trong thực tế. Điểm càng cao càng tốt. Không cộng các hàng khác đơn vị hoặc kỳ hạn.",
        "",
        "[Thiết kế](../pilots/CONTRACT.md) · [Sự cố P03](../pilots/round1/README.md) · [Lịch hạt](pilot-plan.json) · [Bảng điểm](observations.csv) · [Thống kê đầy đủ](summary.json)",
        "",
        "| Bài | Đơn vị | Hiệu chính | Khoảng 95% | p Holm | Thắng/hòa/thua | Hiệu hai điểm xấu nhất |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    clusters = group_scores(raw)
    for n in ROSTER:
        st = doc["studies"][n]
        code, title, *_ = TITLES[n]
        z = st["primary"]
        row = f"| {code} · {title} | {st['unit']} | {fmt(z['mean'])} | {interval(z)} | {prob(st['holm_p'])} | {outcome(z)} | {fmt(st['worst']['mean'])} |"
        out.append(row)
    out += [
        "",
        "Khoảng t 95% tính riêng từng hàng. Chỉ các giá trị p hai phía của năm hiệu chính được điều chỉnh Holm ở mức 5%. Với phương sai bằng 0, dấu gạch ngang thay cho khoảng và kiểm định. Dung sai hòa là 10⁻⁸. Cột cuối lấy điểm thấp nhất của mỗi cách trong ba tình huống, trừ hai số đó rồi mới lấy trung bình theo hạt. Mọi so sánh phụ bên dưới là mô tả.",
        "",
    ]
    for n in ROSTER:
        code, title, policy, comparator = TITLES[n]
        st = doc["studies"][n]
        t = st["timing"]
        out += [
            f"## {code} · {title}",
            "",
            f"**{policy}** so với **{comparator.lower()}**. Mỗi lần mô phỏng có {fmt(st['n'], 0)} đơn vị đầu vào. Điểm tính bằng {st['unit']}. Xem [thiết kế của nhóm](../pilots/{n}/PROTOCOL.md).",
            "",
            "| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for c, title in CASELABELS.items():
            row = st["scenarios"][c]
            z = row["paired"]["reference"]
            out.append(
                f"| {title} | {fmt(row['means']['candidate'])} | {fmt(row['means']['reference'])} | {fmt(z['mean'])} | {interval(z)} | {fmt(z['p10'])} | {fmt(z['median'])} | {outcome(z)} |"
            )
        out += [
            "",
            "### Khi thay đối chứng",
            "",
            "Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.",
            "",
            "| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |",
            "|---|---:|---:|---:|---:|",
        ]
        for k in ROSTER[n][1:]:
            vals = [st["scenarios"][c]["paired"][k]["mean"] for c in CASES]
            out.append(f"| `{k}` | " + " | ".join(fmt(v) for v in vals + [fmean(vals)]) + " |")
        out += [
            "",
            "### Hệ quả sau khi thực hiện",
            "",
            "Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.",
            "",
            "| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |",
            "|---|---:|---:|---:|",
        ]
        for key, label, scale in INDICATORS[n]:
            cells = []
            for c in CASES:
                r = st["scenarios"][c]["indicators"]
                cells.append(
                    " / ".join(fmt(r[m]["mean"][key] * scale) for m in ("candidate", "reference"))
                )
            out.append("| " + label + " | " + " | ".join(cells) + " |")
        if n in ("pricing", "deposits"):
            cells = []
            for c in CASES:
                r = st["scenarios"][c]["indicators"]
                cells.append(
                    " / ".join(str(r[m]["negative_scores"]) for m in ("candidate", "reference"))
                )
            out.append("| Lượt có điểm âm trên 100 | " + " | ".join(cells) + " |")
        vals = gains(clusters[n])
        low = min(vals, key=vals.get)
        high = max(vals, key=vals.get)
        worst = st["worst"]
        out += [
            "",
            f"Hiệu hai điểm xấu nhất trung bình **{fmt(worst['mean'])}**. Thắng/hòa/thua **{outcome(worst)}**. Cụm có hiệu chính thấp nhất là `{low}` ({fmt(vals[low])}), cao nhất là `{high}` ({fmt(vals[high])}).",
            "",
            f"Trong 300 lượt, tổng thời gian lập và chấm phương án là {fmt(t['solve_s'])} giây, kiểm bản ghi {fmt(t['audit_s'])} giây, đỉnh bộ nhớ tiến trình {fmt(t['peak_mib'])} MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.",
            "",
            "Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.",
            "",
            "```sh",
            f"python -m workbench.revision run {n} --seed {low} --scenario base --out runs/{n}-{low}-base",
            "```",
            "",
        ]
    return "\n".join(out).strip() + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    verify(PUBLIC)
    web = ROOT / "docs/adaptive"
    doc = json.loads((PUBLIC / "summary.json").read_bytes())
    data = (PUBLIC / "observations.csv").read_bytes().replace(b"\r\n", b"\n")
    result = report(doc, data.decode()).encode()
    for path, content in [
        (PUBLIC / "REPORT.md", result),
        (web / "observations.csv", data),
        (web / "summary.json", (PUBLIC / "summary.json").read_bytes().replace(b"\r\n", b"\n")),
    ]:
        if args.write:
            path.write_bytes(content)
        require(path.read_bytes().replace(b"\r\n", b"\n") == content, "Stale report or site data")
    print("Report and website data match.")


if __name__ == "__main__":
    main()
