"""Derive the Vietnamese evaluation from verified files. No manual transcription."""

import argparse
from statistics import fmean, median
from .publication import PUBLIC, parse, plan, verify, normalized
from .statistics import METHODS
from .market import SCENARIO
from .trial import DISCLAIMER, require

LABELS = {
    "absence": "Vắng một người",
    "withdrawals": "Rút đồng ý",
    "contraction": "Quỹ còn 75%",
    "combined": "Kết hợp",
    "protect": "Giữ lịch",
    "value": "Theo giá trị",
    "incremental": "Theo phần tăng",
    "density": "Theo tỷ suất",
    "rebuild": "Lập từ đầu",
    "candidate": "Có phí thay đổi",
}


def fmt(x, plus=False, digits=2):
    return (f"{x:+,.{digits}f}" if plus else f"{x:,.{digits}f}").translate(
        str.maketrans(",.−-", ".,−−")
    )


def table(headers, rows):
    yield "| " + " | ".join(headers) + " |"
    yield "|---|" + "---:|" * (len(headers) - 1)
    for row in rows:
        require(len(row) == len(headers), "Table layout")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def generate(folder=PUBLIC):
    doc = verify(folder)
    seeds = plan(folder / "seeds.json")
    rows = parse(normalized(folder / "observations.csv"), seeds)
    lookup = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    stats = doc["statistics"]
    a = stats["primary"]
    scenarios = stats["scenarios"]
    A = "candidate"
    deltas = []
    for s in seeds:
        for n in SCENARIO:
            x = lookup[s, n, A]
            y = lookup[s, n, x["reference"]]
            deltas.append((x["realized"] - y["realized"], s, n, x, y))
    require(fmean(row[0] for row in deltas) == a["mean"], "Mean mismatch")
    worst = min(deltas)
    best = max(deltas)
    lo, hi = a["ci95"]
    reversals = sum(len(g["reversed"]) for g in scenarios.values())
    times = doc["measured_seconds"]
    free = fmean(c["free"] for c in scenarios.values())
    savings = a["mean"] - free
    lines = [
        "# Điều phối lại trước khi thực hiện",
        "",
        DISCLAIMER,
        "",
        f"**{fmt(a['mean'], True)} đồng** là chênh lệch trung bình giữa lịch tính phí thay đổi và đối chứng mạnh nhất theo dự báo. Khoảng tin cậy 95% từ **{fmt(lo, True)}** đến **{fmt(hi, True)} đồng**, p hai phía {format(a['p_two_sided'], '.4g').replace('.', ',')}. Đơn vị là đồng cho cả danh mục 1.000 khách trong 30 ngày.",
        "",
        f"Trong 100 danh mục độc lập, ứng viên thắng {a['wins']}, hòa {a['ties']} và thua {a['losses']} danh mục sau khi lấy trung bình bốn tình huống. Trung vị {fmt(a['median'], True)} đồng, phân vị 10% {fmt(a['p10'], True)} đồng. Điểm kế hoạch tăng nhưng kết quả giảm trong {reversals}/400 tình huống.",
        "",
        "Giữ nguyên một lịch đề xuất ban đầu cho từng danh mục. Sau thay đổi, so sánh sáu cách xếp lại trên cùng dữ liệu. Trước khi xem kết quả cuối kỳ, chọn một trong năm đối chứng theo điểm kế hoạch. Luôn chấm ứng viên gốc, kể cả khi một cách khác được khuyến nghị.",
        "",
        "[Giao thức](../PROTOCOL.md) · [Bảng 2.400 dòng](observations.csv) · [100 hạt](seeds.json) · [Tóm tắt máy đọc](summary.json) · [Chạy lại](../README.md)",
        "",
        "## Chênh lệch theo tình huống",
        "",
        "Mỗi dòng gồm 100 cặp, tính bằng đồng. Cột cuối đếm số lần dự báo tốt hơn nhưng kết quả kém hơn. Các bảng theo nhóm chỉ nhằm mô tả.",
        "",
    ]
    lines.extend(
        table(
            [
                "Tình huống",
                "Dự báo",
                "Cuối kỳ",
                "Phân vị 10%",
                "Trung vị",
                "Thắng / hòa / thua",
                "Đảo chiều",
            ],
            [
                (
                    LABELS[n],
                    fmt(g["plan"]["mean"], True),
                    fmt(g["delta"]["mean"], True),
                    fmt(g["delta"]["p10"], True),
                    fmt(g["delta"]["median"], True),
                    "/".join(str(g["delta"][k]) for k in ("wins", "ties", "losses")),
                    len(g["reversed"]),
                )
                for n in SCENARIO
                for g in [scenarios[n]]
            ],
        )
    )
    lines.extend(
        [
            "## Hai kết quả cực trị",
            "",
            "Chọn hai hàng sau khi đo để kiểm tra phép tính. Mỗi hàng cho biết chênh lệch của ứng viên so với đối chứng trong cùng tình huống. Kết quả cuối kỳ bằng lợi ích gộp trừ thực chi và phí thay đổi.",
            "",
        ]
    )
    lines.extend(
        table(
            [
                "Hạt và thay đổi",
                "Đối chứng",
                "Dự báo",
                "Lợi ích gộp",
                "Thực chi",
                "Phí đổi",
                "Cuối kỳ",
            ],
            [
                (
                    f"{s} · {LABELS[n]}",
                    LABELS[y["method"]],
                    *[
                        fmt(x[k] - y[k], True, 0)
                        for k in ("score", "gross", "spend", "friction", "realized")
                    ],
                )
                for _, s, n, x, y in (worst, best)
            ],
        )
    )
    lines.extend(
        [
            "## Điều gì xảy ra nếu phí thay đổi bị định giá sai?",
            "",
            "Giữ cố định cả lịch và đối chứng. Chỉ chấm lại phí hủy (600 đồng), đổi đề xuất (200 đồng) và chuyển người (50 đồng). Không tính phí khi bắt buộc hủy vì mất quyền liên hệ.",
            "",
        ]
    )
    lines.extend(
        table(
            ["Tình huống", "Miễn phí", "Theo giả định", "Gấp đôi phí"],
            [
                (
                    LABELS[n],
                    fmt(g["free"], True),
                    fmt(g["delta"]["mean"], True),
                    fmt(g["double"], True),
                )
                for n in SCENARIO
                for g in [scenarios[n]]
            ],
        )
    )
    lines.extend(
        [
            f"Trên cả bốn nhóm, chênh lệch sau thực chi trước phí là **{fmt(free, True)} đồng**. Lợi thế tiết kiệm phí là **{fmt(savings, True)} đồng**. Giữ nguyên lịch, hiệu trung bình bằng 0 tại {fmt(-100 * free / savings)}% mức phí giả định. Đây là phép tính độ nhạy sau khi có kết quả. Cần đo chi phí thay đổi lịch trước khi cân nhắc thử nghiệm ngoài mô phỏng.",
            "",
            "## Từng đối chứng riêng lẻ",
            "",
            "Mỗi ô là hiệu cuối kỳ trung bình của ứng viên trừ một đối chứng cố định. Phép so sánh chính có thể đổi đối chứng giữa các danh mục.",
            "",
        ]
    )
    lines.extend(
        table(
            ["Tình huống", *(LABELS[k] for k in METHODS[:-1])],
            [
                (LABELS[n], *(fmt(scenarios[n]["vs"][k]["mean"], True) for k in METHODS[:-1]))
                for n in SCENARIO
            ],
        )
    )
    lines.extend(
        [
            "## Giới hạn của bộ lập lịch",
            "",
            "Cận dùng số nguyên kiểm riêng, áp dụng cho điểm dự báo của ứng viên. Khoảng cách lớn hơn 0 vẫn có thể đi cùng một lịch tối ưu. Cột rút bắt buộc chỉ đếm người nằm trong lịch cũ. Số người là trung bình trên 100 lượt.",
            "",
        ]
    )
    lines.extend(
        table(
            [
                "Tình huống",
                "Chạm cận",
                "Cách cận TB (đ)",
                "Cách cận lớn nhất (đ)",
                "Giữ nguyên",
                "Rút bắt buộc",
                "Bỏ chủ động",
                "Thêm mới",
            ],
            [
                (
                    LABELS[n],
                    g["reached"],
                    fmt(g["average_gap"]),
                    fmt(g["max_gap"], digits=0),
                    *(
                        fmt(g["indicators"][A][k])
                        for k in ("kept", "withdrawn", "dropped", "added")
                    ),
                )
                for n in SCENARIO
                for g in [scenarios[n]]
            ],
        )
    )
    lines.extend(
        [
            "## Tái lập và phạm vi",
            "",
            f"Thời gian tạo mỗi danh mục, lập lịch gốc, xử lý bốn thay đổi và chấm điểm có trung vị {fmt(median(times))} giây. Khoảng từ {fmt(min(times))} đến {fmt(max(times))} giây trên máy thử. Chưa gồm ghi đĩa, đọc lại và giải lại. Không dùng thời gian này làm cam kết dịch vụ.",
            "",
            "Mỗi hạt là một đơn vị suy luận. Khoảng t chỉ phản ánh biến động của bộ sinh khi giữ nguyên các giả định. Chưa định giá phí bàn giao ngoài thực tế hoặc đo tác động nhân quả. P04 chỉ đưa vào hàng đợi rà soát.",
            "",
            f"- Mã khóa `{doc['code']}`",
            f"- SHA-256 bảng `{doc['table_sha256']}`",
            f"- SHA-256 gói `{doc['archive_sha256']}`",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    path = PUBLIC / "REPORT.md"
    report = generate()
    if a.create:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(report)
    require(normalized(path) == report.encode(), "Report out of date")
    print("Verified", path)


if __name__ == "__main__":
    main()
