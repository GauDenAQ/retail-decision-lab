"""Render the operations brief from verified synthetic summaries and published aggregates."""
from decimal import Decimal
from pathlib import Path

from .api import Request, run
from .source import NOTICE
from .verify import require

HERE = Path(__file__).resolve().parent


def studio_anchors():
    # Read the published table, never a seed plan or case-level evidence.
    text = (HERE.parents[1]/"evidence"/"REPORT.md").read_text(encoding="utf8")
    section = text.split("## [P09 ·", 1)[1].split("\n## ", 1)[0]
    selected = {}
    for line in section.splitlines():
        if not line.startswith("| "):
            continue
        fields = [p.strip() for p in line.strip("|").split("|")]
        scenario, key = fields[:2]
        if scenario in ("Cơ sở", "Thay đổi") and key in ("baseline", "reference", "adaptive_edf"):
            new, old, diff = [Decimal(v.replace(",", ".")) for v in fields[2:5]]
            require(new-old == diff and (scenario, key) not in selected)
            selected[scenario, key] = (new, old, diff)
    require(len(selected) == 6)
    return selected


def number(x, digits=2):
    return "—" if x is None else f"{x:.{digits}f}".replace(".", ",")


def render():
    records = {(c, s): run(Request(calendar=c, scenario=s), True)
               for c in ("night", "studio") for s in ("base", "shift")}
    bad = run(Request(fixture="dirty"), True)
    short = run(Request(fixture="overload"), True)
    good = records["night", "base"]
    require(bad["status"] == "BLOCK_DATA" and short["status"] == "BLOCK_LOAD")
    require(all(r["status"] == "READY" and r["matched_baseline"] for r in records.values()))
    lines = ["# Phiếu quyết định · kiểm nhận một ngày vận hành P09", "", NOTICE, "",
             "**Có thể diễn tập lô sạch. Dừng lô lỗi và lô thiếu công suất.** "
             "Không tiếp nhận dữ liệu ngoài và chưa có quyết định triển khai. "
             "Ngày minh họa dùng hạt phát triển 3401. Luồng base bắt đầu lúc 20:00 UTC+07 "
             "ngày 30/09/2026, kết thúc 06:00 hôm sau. Tất cả bảng do chương trình tính lại.", "",
             "## 1. Có thể nhận lô nào?", "",
             "| Lô night, base | Trạng thái | Hồ sơ | Người | Lượt | Dòng lỗi hồ sơ / người / lượt | "
             "Công gốc / phút hữu dụng |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for r in (good, bad, short):
        quality, load = r["quality"], r["load"]
        counts = quality["rows"]
        issues = " / ".join(str(quality["affected"][k]) for k in ("jobs", "staff", "visits"))
        cap = load["subsets"][-1] if load else None
        minutes = f"{cap['demand_min']} / {cap['capacity_min']}" if cap else "Dừng trước đo"
        lines.append(f"| {r['request']['fixture']} | {r['status']} | {counts['jobs']} | "
                     f"{counts['staff']} | {counts['visits']} | {issues} | {minutes} |")
    deficit = short["load"]["subsets"][-1]["deficit_min"]
    lines.extend(["", f"Lô thiếu người hụt ít nhất **{deficit} phút** ngay cả khi bỏ qua sửa và hạn. "
                  "Không nới chuẩn để chạy tiếp. Lô lỗi phải sinh lại. Một lỗi khóa có thể kéo theo "
                  "nhiều lỗi tham chiếu, không cộng số lần vi phạm thành số dòng mất.", "",
                  "### Lỗi trong lô dirty", "", "| Mã quy tắc | Số lần |", "|---|---:|"])
    for k, v in bad["quality"]["errors"].items():
        lines.append(f"| {k} | {v} |")
    lines.extend(["", "### Phân bố tải gốc của lô sạch theo giờ bắt đầu, giờ UTC+07", "",
                  "| Giờ | Công đến (phút) | Khả dụng (phút) | Vượt (phút) |",
                  "|---|---:|---:|---:|"])
    for row in good["load"]["hourly"]:
        hour = (20+row["hour"]) % 24
        lines.append(f"| {hour:02}:00 | {row['demand_min']} | {row['capacity_min']} | "
                     f"{row['excess_min']} |")
    lines.extend(["", f"Có {good['load']['peak_hours']} giờ vượt công suất trong giờ. "
                  "Đây là cảnh báo dồn hàng. Mỗi tập con kỹ năng đều qua điều kiện cần cả ngày. "
                  "Số phút khả dụng được tính sau nghỉ. Chưa cộng nhu cầu sửa vào công đến.", "",
                  "## 2. Phát lại cùng hồ sơ", "",
                  "Baseline dùng lịch luân phiên và EDF. Reference dùng lịch tối ưu theo tải lịch sử và EDF. "
                  "Adaptive_edf và candidate cùng cập nhật ca theo lượng đến đầu ngày. "
                  "Candidate thêm ưu tiên người chờ lâu. Mỗi bảng dùng 750 hồ sơ gốc cho từng lịch. "
                  "Cột Δ so với baseline cùng chế độ và luồng đến.", "",
                  "| Chế độ | Luồng | Lịch | Đúng hạn | Muộn | Tồn | SLA % | Δ hồ sơ | Δ điểm % | "
                  "P95 chờ (phút) | Chờ >120 | Sửa xong / cần sửa | Công sửa (phút) |",
                  "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for (c, s), r in records.items():
        for k, m in r["methods"].items():
            lines.append(f"| {c} | {s} | {k} | {m['on_time']} | {m['late_completed']} | "
                         f"{m['backlog']} | {number(m['on_time_pct'])} | {m['delta_cases']} | "
                         f"{number(m['delta_pp'])} | {number(m['p95_wait_min'])} | "
                         f"{m['long_wait_count']} | {m['repeat_done']} / {m['repeat_required']} | "
                         f"{m['repeat_min']} |")
    m = records["night", "shift"]["methods"]
    diff = m["candidate"]["on_time"]-m["adaptive_edf"]["on_time"]
    p95 = m["candidate"]["p95_wait_min"]-m["adaptive_edf"]["p95_wait_min"]
    lines.extend(["", f"Ở night, shift, candidate so với adaptive_edf chênh **{diff:+d} hồ sơ** "
                  f"và **{number(p95)} phút P95**. Giữ nguyên lịch điều động giúp tách tác động "
                  "của thứ tự phục vụ. Số lượt sửa đã lộ có thể khác nhau khi một lịch còn nhiều hồ sơ chưa làm.",
                  "", "## 3. Định nghĩa nào làm thay đổi câu chuyện?", "",
                  "Định giá lại cùng sổ night, không xếp lại. Mọi tỷ lệ dưới đây tính theo %. "
                  "Cột cuối cố ý thu nhỏ mẫu số, loại hết hồ sơ tồn.", "",
                  "| Luồng | Lịch | Chuẩn ≤ | Nghiêm < | Dừng 12 phút khi sửa | Chỉ lần đầu | "
                  "Chỉ đã xong | Mẫu số cột trước |", "|---|---|---:|---:|---:|---:|---:|---:|"])
    for s in ("base", "shift"):
        for k, m in records["night", s]["methods"].items():
            rates = " | ".join(number(m[key+"_pct"]) for key in
                               ("on_time", "strict", "paused", "first_only", "completed_only"))
            lines.append(f"| {s} | {k} | {rates} | {m['completed_denominator']} |")
    b = good["methods"]["baseline"]
    lines.extend(["", f"Trong lô base, lịch gốc giữ nguyên {b['on_time']} hồ sơ đúng hạn. "
                  f"Bỏ {b['backlog']} hồ sơ tồn khỏi mẫu số làm tỷ lệ từ {number(b['on_time_pct'])}% "
                  f"thành {number(b['completed_only_pct'])}%. Đó chỉ là thay mẫu số. "
                  "Hãy chốt định nghĩa trước khi so lịch.", "", "## 4. Đọc cùng bằng chứng Studio", "",
                  "Số trung bình đã công bố của [P09 trong Studio](../../evidence/REPORT.md) "
                  "có đơn vị hồ sơ đúng hạn mỗi ngày. Đây là kết quả của mẫu khác, không ghép với lô 3401. "
                  "Chế độ studio của bài này kiểm đối chiếu từng hành động trên đúng lô 3401, "
                  "không gán điểm bình quân cũ cho lô mới.", "",
                  "| Luồng | Đối chứng | Candidate | Đối chứng | Hiệu |",
                  "|---|---|---:|---:|---:|"])
    for (s, k), values in studio_anchors().items():
        lines.append(f"| {s} | {k} | " + " | ".join(number(x, 3) for x in values) + " |")
    lines.extend(["", "## 5. Trước một thử nghiệm riêng", "",
                  "Yêu cầu người duyệt chọn đồng hồ SLA, cách tính sửa và phạm vi ca. "
                  "Đối chiếu một ngày khép kín, giờ nghỉ, nhân sự kỹ năng hẹp và quyền đổi ca. "
                  "Nếu không phục dựng được lịch hiện tại, dừng trước so sánh. "
                  "Chỉ đề xuất thử ngoại tuyến sau khi có thẩm quyền và quy trình độc lập. "
                  "Không suy ra hiệu quả thật, thời gian tiết kiệm hay giá trị tài chính từ minh họa này."])
    return "\n".join(lines)+"\n"
