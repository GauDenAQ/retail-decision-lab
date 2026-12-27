"""Generate a task card for three reviewers. No network and no automatic job submission."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
BOOKS = {"B": ("BALANCE.md", 32, 12), "C": ("CUSTOMERS.md", 30, 6),
         "O": ("OPERATIONS.md", 32, 8)}
SHOCKS = {
    "B": [
        "Dời dòng tiền vào lớn nhất sang sau giờ cắt. Cấm dùng tiền chưa đến.",
        "Đảo chiều đường cong lãi suất và cho tiền rút sớm cùng một ngày.",
        "Giữ nguyên phân loại nhưng tăng sử dụng hạn mức của nhóm nợ tương quan.",
        "Che hồ sơ chưa đủ thời gian quan sát. So lại theo lứa phát sinh.",
        "Hạ giá tài sản đúng lúc chi phí sinh hoạt tăng.",
        "Gộp pháp nhân cùng chủ sở hữu và cho một ngành cùng suy giảm.",
        "Tách ngày thị trường đóng cửa với ngày lãi lỗ bằng 0.",
        "Cho giá tài sản ký quỹ giảm cùng lúc nhu cầu ký quỹ tăng.",
        "Cho một đồng tiền nghỉ lễ và giữ nguyên giờ cắt ở đầu bên kia.",
        "Giữ cú sốc đầu vào nhưng bỏ lần lượt mỗi liên kết lan truyền.",
        "Lùi biện pháp tăng vốn một quý và kiểm thời điểm vi phạm đầu tiên.",
        "Che dữ liệu của nhóm phát thải cao hoặc vùng rủi ro cao.",
    ],
    "C": [
        "Ngắt một kênh tại vùng có ít phương án thay thế nhất.",
        "Loại người có kỹ năng hiếm khỏi giờ cao điểm. Không xóa yêu cầu đã nhận.",
        "Đặt tác động thực bằng 0 trong khi tỷ lệ tự mua vẫn cao.",
        "Để hai khoản bằng tiền đến lệch thứ tự và gửi lặp một mã.",
        "Để hai bên lớn nhất trễ cùng lúc. So thêm trường hợp cố định cùng danh tính.",
        "Giảm đồng thời giờ tư vấn và năng lực hậu cần. Kiểm tra lợi ích đếm hai lần.",
    ],
    "O": [
        "Đảo thứ tự bản tin xác nhận và bản tin lặp, giữ hạn xử lý.",
        "Tạo ngày nghỉ khác nhau ở hai đầu và một khoản phí có đơn vị khác.",
        "Làm chậm nhãn xác minh và giảm số người trực. Không tự động xử lý khách.",
        "Tạo giờ cao điểm và đóng một điểm thay thế gần nhất.",
        "Cắt một đầu vào trong mô phỏng rồi tính cả công việc còn tồn sau khôi phục.",
        "Đổi đơn vị một cột và gửi phiên bản sửa sau lúc chốt.",
        "Gộp hai nhà cung cấp có chung một phụ thuộc và làm trễ phương án dự phòng.",
        "Thay phiên bản tài liệu, tạo câu ngoài phạm vi và làm nhãn về muộn.",
    ],
}


def catalog():
    table = {}
    for prefix, (filename, count, groups) in BOOKS.items():
        n = group = 0
        chapter = ""
        body = (ROOT / filename).read_text(encoding="utf8")
        if NOTICE not in body:
            raise ValueError(filename)
        for lineno, line in enumerate(body.splitlines(), 1):
            if line.startswith("## "):
                chapter = re.sub(r"^## (?:[0-9]+[.] )?", "", line)
                group += 1
            if not re.match(r"^\| [BOC][0-9]{2}\b", line):
                continue
            fields = [s.strip() for s in line.split("|")[1:-1]]
            if len(fields) != 5 or not all(fields):
                raise ValueError((filename, lineno))
            n += 1
            code = fields[0][:3]
            if code != f"{prefix}{n:02}" or not 1 <= group <= groups:
                raise ValueError((filename, lineno, code))
            if prefix == "C":
                _, question, model, kpi, prior = fields
                data = "Tách các trường mô phỏng trong câu hỏi và chốt thời điểm quan sát."
            else:
                _, question, data, model, kpi = fields
                prior = fields[0].partition("·")[2].strip()
            if not prior:
                raise ValueError((filename, lineno))
            table[code] = dict(code=code, chapter=chapter, decision=question, data=data,
                               candidate=model, criterion=kpi, prior=prior,
                               shock=SHOCKS[prefix][group-1], source=f"{filename}#L{lineno}")
        if n != count or len(SHOCKS[prefix]) != groups:
            raise ValueError(filename)
    if len({t["chapter"] for t in table.values()}) != 26:
        raise ValueError("Missing section")
    return table


def fold(text):
    norm = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(c for c in norm if not unicodedata.combining(c))


def search(tasks, term):
    return [t for t in tasks.values() if fold(term) in fold(" ".join(t.values()))]


def card(t):
    specific = {
        "C17": "Chạy atlas/receipts/check.py và phân biệt điểm tối ưu với cặp giữ lại. Đọc đề cương A.",
        "C24": "Đã dừng. Chỉ tái lập atlas/invoices/study.py --check. Không chọn lại ngưỡng.",
        "O14": "Đọc đề cương B. Tách tiền từ bên ngoài và số dư chuyển giữa tài khoản.",
        "O32": "Đọc đề cương C. Chỉ trả lời có đoạn nguồn đúng phiên bản và phạm vi quyền.",
    }.get(t["code"], "Ghi rõ phần đã có và phần phải mô phỏng lại.")
    return f"""# {t['code']} · {t['chapter']}

{NOTICE}

**Quyết định** — {t['decision']}

**Hồ sơ** — {t['source']} · Quan hệ với kho cũ — {t['prior']}

1. Agent nghiệp vụ đọc nguồn ở đầu nhóm, ghi mốc, mẫu số và điều chưa biết trong evidence.md. {t['data']}
2. Agent mô hình chốt trước cặp phương án và cùng ngân sách trong protocol.md. {t['candidate']}
3. Agent phản biện giữ riêng tập kiểm, tính lại từ sổ quyết định và thử phản ví dụ sau. {t['shock']}

**Tiêu chí kiểm** — {t['criterion']}

{specific}

**Leader** — Ghi kết luận và đường dẫn nhật ký trong verdict.md. Nếu thiếu đối chứng, sai thời điểm hoặc bất khả thi, trả lại. Khi kết quả bất lợi, giữ cả lượt thua. Chỉ nghiệm thu kỹ thuật sau khi chạy lại độc lập.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--task", type=str.upper)
    mode.add_argument("--find")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--json", action="store_true")
    args = parser.parse_args()
    tasks = catalog()
    if args.task:
        if args.task not in tasks:
            parser.error("Mã không có trong bảng")
        print(card(tasks[args.task]))
    elif args.find is not None:
        hits = search(tasks, args.find)
        print(NOTICE)
        for t in hits:
            print(t["code"], t["decision"])
        if not hits:
            sys.exit(1)
    elif args.json:
        print(json.dumps(dict(notice=NOTICE, records=list(tasks.values())),
                         ensure_ascii=False, indent=2))
    else:
        for t in tasks.values():
            if not all(t[k] in card(t) for k in ("code", "decision", "criterion", "shock")):
                raise ValueError(t["code"])
        if not any(t["code"] == "C24" for t in search(tasks, "hoa don")):
            raise ValueError("Search mismatch")
        print(NOTICE)
        print(len(tasks), "phiếu hợp lệ,", len({t["chapter"] for t in tasks.values()}), "nhóm")


if __name__ == "__main__":
    main()
