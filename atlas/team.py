"""Generate a task card for three reviewers. No network and no automatic job submission."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
BOOKS = {"B": ("BALANCE.md", 32, 12), "C": ("CUSTOMERS.md", 30, 6),
         "O": ("OPERATIONS.md", 32, 8)}
# Dấu bản phát hành. Chỉ cập nhật sau khi rà lại nội dung và số dòng gốc.
SHA256 = {
    "BALANCE.md": "2710c71fa71b7cb25547e424f5c107297abcaa40ad4355bb17e75f32d3682f94",
    "CUSTOMERS.md": "b2c581a0ef31a3646ab3ffca6173242e3426d5f25951efdaabd10cb9a77785fe",
    "OPERATIONS.md": "34eae986eb0b8788354874155f5dcdaa222b8ae48201bbccbd7574f6b2752cf7",
    "VIETINBANK.md": "43e088b26c855f8399e2327f105b277e6c21d554b4e14f8cbe0e87f25219d5f9",
    "invoices/outputs.csv": "7e6e9416de2f6ef921d52e4e939bedf26b5f4f5140fbb7591822e20a55faeb5e",
}
GROUP_SIZES = {
    "B": (3, 3, 3, 3, 3, 2, 3, 2, 3, 2, 2, 3),
    "C": (5, 5, 5, 5, 5, 5),
    "O": (4, 4, 5, 4, 4, 4, 3, 4),
}
SPECIAL = {
    "O14": "Tăng gấp đôi chuyển nội bộ, giữ nguyên dòng tiền ngoài và chi phí. Khi tác động thực bằng 0, lợi ích ròng không được dương.",
    "O17": "Thiếu người có kỹ năng hiếm giờ cao điểm. Giữ hồ sơ quay lại và chỉ lộ yêu cầu sửa sau lượt xử lý đầu.",
    "O32": "Thay phiên bản tài liệu và bỏ một điều kiện trong câu hỏi. Dừng cả khi đúng quyền nhưng trả lời sai nội dung hoặc đáng lẽ phải hỏi lại.",
}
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


def checked_text(filename):
    """Cùng nội dung trên checkout LF và CRLF. Giữ nguyên khoảng trắng và dấu tiếng Việt."""
    try:
        raw = (ROOT / filename).read_bytes().replace(b"\r\n", b"\n")
    except OSError as exc:
        raise ValueError(f"Không đọc được {filename}") from exc
    if hashlib.sha256(raw).hexdigest() != SHA256[filename]:
        raise ValueError(f"Sai dấu SHA-256 của {filename}")
    return raw.decode("utf8")


def catalog():
    table = {}
    profile = checked_text("VIETINBANK.md")
    if NOTICE not in profile or any(profile.count("### " + key + ". ") != 1 for key in "ABC"):
        raise ValueError("Thiếu đề cương hoặc cảnh báo trong VIETINBANK.md")
    for prefix, (filename, count, groups) in BOOKS.items():
        n = group = 0
        sizes = [0] * groups
        chapter = ""
        body = checked_text(filename)
        if NOTICE not in body:
            raise ValueError(filename)
        for lineno, line in enumerate(body.splitlines(), 1):
            if line.startswith("## "):
                chapter = re.sub(r"^## (?:[0-9]+[.] )?", "", line)
                group += 1
            # Một bảng khác trong OPERATIONS.md dùng Pxx để dẫn bài cũ.
            if not re.match(r"^\s*\|\s*[BCObco][0-9]", line):
                continue
            cells = line.strip().split("|")
            fields = [s.strip() for s in cells[1:-1]]
            if cells[-1] or len(fields) != 5 or not all(fields):
                raise ValueError((filename, lineno))
            n += 1
            code = f"{prefix}{n:02}"
            if not chapter or not 1 <= group <= groups:
                raise ValueError((filename, lineno, "Nhóm"))
            sizes[group-1] += 1
            if prefix == "C":
                key, question, model, kpi, prior = fields
                data = "Tách các trường mô phỏng trong câu hỏi và chốt thời điểm quan sát."
                valid = re.fullmatch(r"Mới|Thử riêng|P(?:0[1-9]|1[0-6])", prior)
            else:
                _, question, data, model, kpi = fields
                key, _, prior = fields[0].partition(" · ")
                valid = re.fullmatch(r"Chưa có|Đã có P(?:0[1-9]|1[0-6])", prior)
            if key != code or not valid:
                raise ValueError((filename, lineno))
            table[code] = dict(code=code, chapter=chapter, decision=question, data=data,
                               candidate=model, criterion=kpi, prior=prior,
                               shock=SPECIAL.get(code, SHOCKS[prefix][group-1]),
                               source=f"{filename}#L{lineno}")
        if n != count or len(SHOCKS[prefix]) != groups or tuple(sizes) != GROUP_SIZES[prefix]:
            raise ValueError(filename)
    if len({t["chapter"] for t in table.values()}) != 26:
        raise ValueError("Missing section")
    return table


def check_c24(tasks):
    """Tính lại điểm đáy từ sổ đã khóa. Việc giải lại thuộc invoices/oracle.py."""
    for target in ("invoices/README.md", "invoices/study.py", "receipts/check.py"):
        if not (ROOT / target).is_file():
            raise ValueError(f"Thiếu tệp gắn với phiếu {target}")
    raw = checked_text("invoices/outputs.csv")
    records = csv.DictReader(io.StringIO(raw), strict=True)
    header = "seed budget policy ids sellers units b0 b1 b2 b3 nominal late30 two30 late10 late60"
    if records.fieldnames != header.split():
        raise ValueError("Sai cột C24")
    scores = {}
    for row in records:
        if None in row or not all(row.values()):
            raise ValueError(f"Sai số ô tại dòng {records.line_num}")
        key = (int(row["seed"]), int(row["budget"]), row["policy"])
        amounts = [int(row[f"b{i}"]) for i in range(4)]
        nominal = int(row["nominal"])
        worst = nominal - 90 * max(amounts)
        if (key in scores or not 0 <= min(amounts) <= max(amounts) <= 10
                or not sum(amounts) == int(row["units"]) <= key[1]
                or int(row["late30"]) != worst):
            raise ValueError(f"Sai sổ C24 tại dòng {records.line_num}")
        scores[key] = worst
    seeds = range(74101, 74165)
    expected = {(s, b, p) for s in seeds for b in (16, 24, 32)
                for p in ("greedy", "nominal", "robust")}
    if scores.keys() != expected:
        raise ValueError("Thiếu hoặc thừa lượt C24")
    delta = [scores[s, 24, "robust"] - scores[s, 24, "nominal"] for s in seeds]
    wins = sum(d > 0 for d in delta)
    label = f"[{wins}/{len(delta)} thắng, dừng theo đăng ký](invoices/README.md)"
    if (wins, delta.count(0)) != (30, 34) or wins >= 32 or tasks["C24"]["criterion"] != label:
        raise ValueError("Sai đối chứng, kết quả hoặc điều kiện dừng C24")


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
    try:
        tasks = catalog()
        if args.check:
            check_c24(tasks)
    except (ValueError, csv.Error) as exc:
        parser.error(str(exc))
    if args.task is not None:
        if args.task not in tasks:
            parser.error("Mã không có trong bảng")
        print(card(tasks[args.task]))
    elif args.find is not None:
        if not fold(args.find).strip():
            parser.error("Cần từ khóa tìm kiếm")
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
            text = card(t)
            if NOTICE not in text or not all(value in text for value in t.values()):
                raise ValueError(t["code"])
        if not any(t["code"] == "C24" for t in search(tasks, "hoa don")):
            raise ValueError("Search mismatch")
        print(NOTICE)
        print(len(tasks), "phiếu hợp lệ,", len({t["chapter"] for t in tasks.values()}), "nhóm")


if __name__ == "__main__":
    main()
