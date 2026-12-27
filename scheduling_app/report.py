"""Readable Vietnamese report from a checked summary."""

from .rules import DISCLAIMER, METHODS, NAMES, TITLES


def money(value):
    return f"{value:,}".replace(",", ".")


def action_label(row):
    if row is None:
        return "Không liên hệ"
    channel = {"call": "gọi", "sms": "tin nhắn", "app": "ứng dụng"}[row["channel"]]
    by = f" · người {row['worker']}" if row["worker"] is not None else ""
    return f"{row['product']} · {channel} · đề xuất {row['offer']}{by}"


def markdown(s):
    c, h, d = s["recipe"], s["context"], s["decision"]
    caps = " / ".join(map(str, h["capacity"]))
    workers = ("Nhân viên vắng có mã " + ", ".join(map(str, h["absent"]))
               if h["absent"] else "Không có nhân viên vắng")
    conclusion = ("Điểm đã khớp cận trên." if d["gap"] == 0 else
                  f"Còn cách cận {money(d['gap'])} đồng. Có thể tồn tại lịch tốt hơn.")
    names = ", ".join(TITLES[k] for k in d["tied"])
    source = ", ".join(TITLES[k] for k in d["bound_sources"])
    rank = (f"Các lịch dẫn đầu gồm {names}. Khi hòa, ưu tiên v0 rồi v3 rồi phương án kiểm giá."
            if len(d["tied"]) > 1 else f"Lịch dẫn đầu duy nhất là {names}.")
    lines = [
        f"# {NAMES[c['scenario']]} · Hạt {c['seed']}", "", DISCLAIMER, "",
        f"**Đề xuất xem xét {TITLES[d['method']]}** với {money(d['score'])} đồng dự báo trong 30 ngày. "
        f"Cận chung {money(d['upper'])} đồng từ {source}. {conclusion}", "",
        f"So với v0, tăng {money(d['improvement'])} đồng, tác động đến {d['affected']} khách. "
        f"{rank}", "",
        "## Điều kiện trước khi liên hệ", "",
        f"- {money(h['n'])} khách giả lập, {money(h['offers'])} đề xuất, {h['staff']} nhân viên. "
        f"{workers}. Số mã bị chặn là {h['blocked']}.",
        f"- Quỹ từ {money(h['base_budget'])} còn {money(h['budget'])} đồng "
        f"({c['budget_pct']}% quỹ gốc). Hạn mức gọi / tin nhắn / ứng dụng là {caps} "
        f"({c['capacity_pct']}% từng kênh gốc, làm tròn xuống).",
        f"- Lịch trước biến động có {h['prior_contacts']} khách. "
        "Phí hủy 600, đổi đề xuất 200, đổi người 50 đồng. Mỗi khách chịu nhiều nhất một phí. "
        "Mã bị chặn phải loại khỏi lịch và không chịu phí.", "",
        "## Đối chiếu trên cùng đề", "",
        "Đơn vị tiền là đồng dự báo trong 30 ngày. Khoản giữ chỗ chỉ giới hạn quỹ, không trừ lại vào điểm.", "",
        "| Cách lập lịch | Điểm | Cận giá | Cận riêng | Phí đổi lịch | Giữ chỗ | Khách | Khác v0 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k in METHODS:
        a = s["methods"][k]
        values = (a["score"], a["price_upper"], a["upper"], a["penalty"],
                  a["reserve"], a["contacts"], a["changed_vs_v0"])
        lines.append("| " + TITLES[k] + " | " + " | ".join(map(money, values)) + " |")
    lines += ["", "Cận giá theo hợp đồng có thể lỏng. Cận riêng tính thêm chứng cứ của từng cách. "
              "Cận chung lấy mức nhỏ nhất đã kiểm trên cùng đề.", "",
              "| Cách lập lịch | Gọi / tin nhắn / ứng dụng | Phút gọi | Giữ | Thêm | Bỏ | Đổi đề xuất | Đổi người | Loại do bị chặn |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k in METHODS:
        a = s["methods"][k]
        counts = " | ".join(str(a["changes"][key]) for key in
                            ("kept", "added", "dropped", "changed", "moved", "withdrawn"))
        lines.append(f"| {TITLES[k]} | {' / '.join(map(str, a['usage']))} | {a['minutes']} | {counts} |")
    if d["edits"]:
        lines += ["", "## Thay đổi so với v0", "", "| Mã khách giả lập | v0 | Đề xuất xem xét |",
                  "|---|---|---|"]
        for row in d["edits"][:8]:
            lines.append(f"| {row['client']} | {action_label(row['before'])} | {action_label(row['after'])} |")
        if len(d["edits"]) > 8:
            lines += ["", "Danh sách đầy đủ nằm trong trường `decision.edits` của tệp summary.json."]
    if c["scenario"] == "exchange":
        lines += ["", "**Bài tập có đáp án.** Đây là phản ví dụ dựng riêng, không dùng bộ sinh tích hợp. "
                  "Hai tin nhắn có mức giữ chỗ thấp nhất dùng vừa hết quỹ gốc. "
                  "Hạ quỹ xuống 99% để xem vì sao phương án tốt nhất thay đổi."]
    explanation = dict(screened="Kiểm giá đã khép cận cho v0 trước khi cần tìm.",
                       searched="Đã chạy bước tìm dự phòng từ v0.",
                       disabled="Đã kiểm giá. Người chạy đặt mốc 0 nên không tìm đề xuất khác.",
                       timeout="Bước kiểm hoặc tìm từ v0 hết thời gian. Chỉ giữ cận và lịch đã kiểm.")
    lines += ["", "## Cách đọc và giới hạn", "",
              f"- {explanation[s['signals']['screen']]} Mốc mềm {c['seconds']} giây áp dụng cho bước tìm dự phòng.",
              "- Bảng sự kiện so với lịch trước biến động. Cột khác v0 so với phương án v0 cùng đề.",
              "- v3 có thể dùng lại v0. Kiểm giá bắt đầu từ v0. Không coi ba phương án là ba mẫu độc lập.",
              "- Không dùng dữ liệu phản hồi sau liên hệ. Điểm dự báo không phải lợi nhuận thực. "
              "Không tự động đổi lịch hoặc gửi liên hệ."]
    if s["signals"]["v3"] == "timeout":
        lines.append("- Một bước tùy chọn của v3 hết thời gian. Giữ kết quả đã kiểm được.")
    if s["degraded"]:
        lines.append("- Có bước phụ của v3 không hoàn tất. Các cận được báo đều đã kiểm lại.")
    lines += ["", f"Mã kết thúc {s['exit_code']}. Dấu đề sau biến động `{s['problem_sha256']}`.", ""]
    return "\n".join(lines)
