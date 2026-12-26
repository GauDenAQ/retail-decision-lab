"""Create the Vietnamese decision memo. Run from a document-only Python environment."""

import csv
import json
import math
from pathlib import Path
from statistics import fmean
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from io import BytesIO

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor
from docx.text.run import Run
from lxml import etree

ROOT = Path(__file__).resolve().parents[3]
GITHUB = "https://github.com/GauDenAQ/retail-decision-lab"
SITE = "https://gaudenaq.github.io/retail-decision-lab/"
FONT = "Times New Roman"
DISCLAIMER = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PROJECTS = {
    "P01": ("Chọn kênh, 30 ngày", "phản hồi", "ròng dự kiến"),
    "P02": ("Gói phí, 12 tháng", "biểu cố định", "từng gói", "lần lượt"),
    "P03": ("Tiền gửi, cả kỳ", "đồng loạt", "số dư", "lợi ích biên"),
    "P04": ("Hạn mức, 12 tháng", "theo bậc", "mật độ"),
    "P05": ("Lượt tăng, 7 ngày", "đến trước", "trên phút"),
    "P06": ("Hoàn tiền, một kỳ", "một mức", "mức tốt nhất"),
    "P07": ("Phục vụ, một ca", "chia đều", "giá trị/phút"),
    "P08": ("Điểm vốn, một năm", "chia đều", "lợi nhuận"),
    "P09": ("Hồ sơ đúng hạn/ngày", "đến trước", "sát hạn", "ca và hạn"),
    "P10": ("Giữ chân, 90 ngày", "rủi ro", "phản hồi", "lọc rủi ro"),
    "P11": ("Hộ kinh doanh, 90 ngày", "đồng đều", "tham lam"),
    "P12": ("Thử nghiệm, 90 ngày", "chia đều", "Neyman", "dừng sớm"),
}
BENCHMARKS = {
    "P01": ["greedy"],
    "P02": ["separate", "coordinate"],
    "P03": ["large_balance", "marginal"],
    "P04": ["density"],
    "P05": ["per_minute"],
    "P06": ["best_flat"],
    "P07": ["greedy"],
    "P08": ["mean_only"],
    "P09": ["edf", "roster_edf"],
    "P10": ["response", "safe_risk"],
    "P11": ["greedy"],
    "P12": ["neyman", "interim"],
}


def num(x, digits=2, signed=False):
    if not math.isfinite(x):
        raise ValueError("Expected a finite score")
    prefix = "+" if signed and round(x, digits) > 0 else ""
    value = f"{round(x, digits) or 0:,.{digits}f}"
    return prefix + value.translate(str.maketrans(",.-", ".,−"))


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def load():
    catalog = read("docs/catalog.json")
    data = read("reports/evaluation.json")
    if data["notice"] != DISCLAIMER or catalog["disclaimer"] != DISCLAIMER:
        raise ValueError("Check required disclaimer")
    if data["state"] != "VERIFIED":
        raise ValueError("Missing verified evaluation")
    ev = data["projects"]
    for pid, p in ev.items():
        sample_size = data["plan"]["core" if pid in ("P01", "P02", "P03", "P04") else "ordinary"]
        if (p["state"] != "VERIFIED" or p["profile"] != "standard"
                or p["code_hash"] != data["freeze"][pid]
                or p["seeds"] != data["plan"]["holdout_seeds"][:sample_size]):
            raise ValueError(f"Verify holdout identity for {pid}")
    small = {
        p["pid"]: next(x["result"] for x in p["snapshots"] if x["default"])
        for p in catalog["projects"]
    }
    for pid, p in ev.items():
        if p["project"] != pid or p["unit"] != small[pid]["unit"]:
            raise ValueError(f"Unexpected definition for {pid}")
        if len(p["seeds"]) < 2 or len(set(p["seeds"])) != len(p["runs"]):
            raise ValueError(f"Check seed count in {pid}")
        if sorted(r["seed"] for r in p["runs"]) != sorted(p["seeds"]):
            raise ValueError(f"Check seed order in {pid}")
        if any(r["violations"] for r in p["runs"]):
            raise ValueError(f"Check failed run in {pid}")
        for name, avg in p["mean"].items():
            scores = [r["scores"][name] for r in p["runs"]]
            if not math.isclose(fmean(scores), avg, abs_tol=1e-6):
                raise ValueError(f"Check mean for {pid}, {name}")
            if name != "solve":
                pair = p["paired"][name]
                if pair["wins"] + pair["ties"] + pair["losses"] != len(scores):
                    raise ValueError(f"Missing comparison for {pid} vs {name}")
                if not math.isclose(p["mean"]["solve"] - avg, pair["mean"], abs_tol=1e-6):
                    raise ValueError(f"Check difference for {pid}, {name}")
    if set(ev) != set(PROJECTS) or set(small) != set(PROJECTS):
        raise ValueError("Missing or unexpected projects")
    for pid, p in ev.items():
        peers = ["baseline", *BENCHMARKS[pid]]
        if set(p["mean"]) != set(peers + ["solve"]):
            raise ValueError(f"Check comparators in {pid}")
        best = max(peers, key=p["mean"].get)
        p["best"] = best
        p["peer"] = PROJECTS[pid][1 + peers.index(best)]
    with (ROOT / "research/sources.csv").open(encoding="utf-8-sig") as f:
        sources = {r["id"]: r["url"] for r in csv.DictReader(f)}
    # Do not silently carry qualitative conclusions to a changed experiment.
    for pid, method, relation in [
        ("P07", "greedy", "wins"), ("P02", "coordinate", "ties"),
        ("P06", "best_flat", "ties"), ("P09", "roster_edf", "losses")
    ]:
        p = ev[pid]
        if p["paired"][method][relation] != len(p["runs"]):
            raise ValueError(f"Review conclusions about {pid}")
    if ev["P08"]["paired"]["baseline"]["losses"] != 4 or len(ev["P08"]["runs"]) != 5:
        raise ValueError("Review P08 comparison")
    if any(r["details"]["solve"]["peak_load_pct"] != 100 for r in ev["P07"]["runs"]):
        raise ValueError("Review P07 saturation")
    for pid, comparator in [("P05", "per_minute"), ("P12", "neyman")]:
        a, b = ev[pid]["paired"][comparator]["ci95"]
        if a >= 0 or b <= 0:
            raise ValueError(f"Review uncertainty in {pid}")
    return ev, catalog["scenarios"], sources


def tag(name, **attrs):
    node = OxmlElement("w:" + name)
    for key, value in attrs.items():
        node.set(qn("w:" + key), str(value))
    return node


def font(style, size, bold=False, color="000000"):
    f = style.font
    f.name, f.size, f.bold = FONT, Pt(size), bold
    f.color.rgb = RGBColor.from_string(color)
    props = style.element.get_or_add_rPr()
    node = props.find(qn("w:rFonts"))
    for attr in list(node.attrib):
        if "theme" in attr.lower():
            del node.attrib[attr]
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        node.set(qn("w:" + attr), FONT)


def template():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = Inches(1)
    sec.left_margin = sec.right_margin = Inches(1)
    sec.header_distance = sec.footer_distance = Inches(0.5)
    for name, size, before, after in [
        ("Normal", 12, 0, 6),
        ("Title", 18, 0, 10),
        ("Heading 1", 15, 12, 6),
        ("Heading 2", 13, 9, 5),
        ("Header", 10, 0, 0),
        ("Footer", 10, 0, 0),
    ]:
        style = doc.styles[name]
        heading = name in ("Title", "Heading 1", "Heading 2")
        font(style, size, heading)
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing, fmt.widow_control = 1.1, True
        fmt.keep_with_next = fmt.keep_together = heading
        for b in style.element.xpath("./w:pPr/w:pBdr/w:bottom"):
            b.set(qn("w:val"), "nil")
    head = sec.header.paragraphs[0]
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    head.add_run(DISCLAIMER)
    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot.add_run("Retail Decision Lab     Trang ")
    foot._p.append(tag("fldSimple", instr="PAGE"))
    props = doc.core_properties
    props.author = props.last_modified_by = props.comments = ""
    props.title = "Retail Decision Lab"
    props.subject = "Thẩm định thử nghiệm ngoại tuyến trong ngân hàng bán lẻ"
    return doc


def paragraph(doc, *pieces, keep=False):
    para = doc.add_paragraph()
    previous = para._p.getprevious()
    if previous is not None and previous.tag == qn("w:tbl"):
        para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.keep_with_next = keep
    para.paragraph_format.keep_together = True
    for piece in pieces:
        if isinstance(piece, tuple):
            label, url = piece
            rid = para.part.relate_to(url, RT.HYPERLINK, is_external=True)
            link = tag("hyperlink")
            link.set(qn("r:id"), rid)
            node = tag("r")
            run = Run(node, para)
            run.text = label
            run.underline = True
            font(run, 12, color="174A73")
            link.append(node)
            para._p.append(link)
        else:
            para.add_run(piece)
    return para


def table(doc, headers, data, widths, numeric, label, size=11.5, padding=66):
    if not math.isclose(sum(widths), 6.5):
        raise ValueError(f"Check table dimensions in {label}")
    grid = doc.add_table(rows=0, cols=len(headers))
    grid.alignment = WD_TABLE_ALIGNMENT.CENTER
    grid.autofit = False
    props = grid._tbl.tblPr
    props.append(tag("tblCaption", val=label))
    borders = tag("tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(tag(name, val="single", sz=4, color="D9D9D9"))
    props.append(borders)
    margin = tag("tblCellMar")
    for name in ("top", "bottom", "left", "right"):
        margin.append(tag(name, w=padding if name in ("top", "bottom") else 85, type="dxa"))
    props.append(margin)
    for col, width in zip(grid.columns, widths):
        col.width = Inches(width)
    for i, values in enumerate([headers, *data]):
        if len(values) != len(widths):
            raise ValueError(f"Check column count in {label}")
        row = grid.add_row()
        tr = row._tr.get_or_add_trPr()
        tr.append(tag("cantSplit"))
        if not i:
            tr.append(tag("tblHeader"))
        for j, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(
                tag("shd", fill="17466A" if not i else ("F1F5F8" if i % 2 == 0 else "FFFFFF"))
            )
            para = cell.paragraphs[0]
            fmt = para.paragraph_format
            fmt.space_after = fmt.space_before = Pt(0)
            fmt.line_spacing = 1.0
            fmt.keep_with_next = i < len(data)
            fmt.keep_together = True
            if j in numeric:
                para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = para.add_run(str(value))
            font(run, size, not i, "FFFFFF" if not i else "000000")


def mean(p, key, method="solve"):
    return fmean(r["details"][method][key] for r in p["runs"])


def intro(doc, ev, sources):
    doc.add_paragraph("Retail Decision Lab", "Title")
    doc.add_heading("Thẩm định phương án thử nghiệm trong ngân hàng bán lẻ", level=1)
    paragraph(
        doc,
        "Đề xuất thử ngoại tuyến cách phân công hồ sơ cho chuyên viên trong bốn tuần. "
        "Trưởng ca có thể kiểm tra ngay ai nhận việc, ai phải chờ và vì sao. "
        "Điều kiện đầu tiên là có nhật ký ca làm đủ tin cậy để dựng lại lịch cũ.",
    )
    doc.add_heading("Nên thử bài toán nào trước?", level=1)
    paragraph(
        doc,
        "Thứ tự ưu tiên phụ thuộc vào dữ liệu sẵn có. "
        "Nếu đã có thử nghiệm ngẫu nhiên về kênh liên hệ, có thể ưu tiên P01 trước P07. "
        "Thời gian dự kiến tính từ khi dữ liệu sẵn sàng.",
        keep=True,
    )
    table(
        doc,
        ["Phương án", "Quyết định cần thử", "Điều kiện để đánh giá"],
        [
            ("P07, 4 tuần", "Giao việc theo kỹ năng, vùng và thời gian rảnh.",
             "Đối chiếu lịch cũ, thời lượng và hạn xử lý từng hồ sơ."),
            ("P01, 5 tuần", "Chọn kênh liên hệ hoặc bỏ qua một khách.",
             "Biết quyền tiếp cận từng kênh và tỷ lệ mua ở nhóm đối chứng."),
            ("P03, 6 tuần", "Đặt ưu đãi cho từng nhóm tiền gửi sắp đáo hạn.",
             "Tách tiền chuyển nội bộ, tái tục tự nhiên và giá vốn từng kỳ."),
        ],
        [1.08, 2.35, 3.07], set(), "Thứ tự xem xét thí điểm",
    )
    doc.add_heading("Vì sao cần kiểm tra cả hàng chờ?", level=2)
    p = ev["P07"]
    more = sum(r["details"]["solve"]["queued"] > r["details"]["greedy"]["queued"]
               for r in p["runs"])
    paragraph(
        doc,
        f"Mỗi ca giả lập có {num(p['n'], 0)} hồ sơ. Phương án P07 nâng giá trị phục vụ "
        f"sau phí bàn giao lên trung bình {num(p['mean']['solve'])} nghìn đồng mỗi ca, "
        f"cao hơn {num(p['paired']['greedy']['mean'])} nghìn so với cách xếp theo giá trị "
        f"mỗi phút. Đây là điểm quy đổi theo giả định của mô hình.",
    )
    paragraph(
        doc,
        f"Tính cả hàng chờ, tỷ lệ trễ trung bình là {num(mean(p, 'late_pct'))}%, "
        f"so với {num(mean(p, 'late_pct', 'greedy'))}% khi xếp theo giá trị mỗi phút. "
        f"Dù vậy, hàng chờ dài hơn ở {more}/{len(p['runs'])} ca. "
        "Người bận nhất đã dùng hết quỹ thời gian trong mỗi ca. "
        "Trưởng ca cần đặt giới hạn trễ và số hồ sơ chờ trước khi duyệt lịch.",
    )
    doc.add_heading("Căn cứ chọn đề tài", level=2)
    paragraph(
        doc,
        ("Báo cáo thường niên 2025", sources["AR25"]),
        " của VietinBank (trang 90 và 109) mô tả gợi ý sản phẩm và nhận diện nguy cơ rời bỏ. "
        "Thông tin về ", ("dịch vụ tư vấn", sources["VIP"]),
        " đề cập việc đồng hành lâu dài với khách. Các nguồn này chưa xác nhận thuật toán, "
        "chi phí hoặc kết quả của dự án. Cả 16 bài đều dùng dữ liệu giả lập. Bốn bài mới nằm ở phụ lục.",
    )


def portfolio(doc, ev):
    doc.add_heading("So sánh 12 phương án trên cùng đầu vào", level=1)
    count = sum(len(p["seeds"]) for p in ev.values())
    paragraph(
        doc,
        f"Có {count} lượt kiểm tra ở quy mô chuẩn, gồm {len(ev['P01']['seeds'])} "
        f"lượt mỗi bài từ P01 đến P04 và {len(ev['P05']['seeds'])} lượt mỗi bài còn lại. "
        "Trong từng lượt, các phương án gặp cùng điều kiện. Bảng ghi điểm trung bình, "
        "càng cao càng tốt. Mốc là quy tắc đơn giản. Đối chứng là quy tắc so sánh có "
        "trung bình cao nhất, kể cả mốc. Chênh lệch được tính trước khi làm tròn.",
        keep=True,
    )
    rows = []
    for pid, (label, *_) in PROJECTS.items():
        r = ev[pid]
        scores = r["mean"]
        high = scores[r["best"]]
        rows.append([
            f"{pid}  {label}",
            num(scores["baseline"]),
            num(high),
            num(scores["solve"]),
            num(scores["solve"] - high, signed=True),
        ])
    table(
        doc,
        ["Bài và kỳ đo", "Mốc", "Đối chứng", "Đề xuất", "Chênh"],
        rows,
        [2.28, 1.07, 1.08, 1.07, 1.0],
        {1, 2, 3, 4}, "Điểm trung bình theo bài toán", size=11, padding=60,
    )
    paragraph(
        doc,
        "Đơn vị tiền là nghìn đồng. Ba ngoại lệ gồm P05 đo lượt hoàn tất tăng thêm, "
        "P09 đo hồ sơ đúng hạn và P08 đo triệu đồng quy đổi sau khi trừ điểm phạt "
        "tổn thất ở các kịch bản xấu nhất. Không cộng điểm giữa các dòng.",
    )
    n = sum(p["mean"]["solve"] - p["mean"][p["best"]] > 1e-6 for p in ev.values())
    b = sum(p["mean"]["solve"] - p["mean"]["baseline"] > 1e-6 for p in ev.values())
    paragraph(
        doc,
        f"Đề xuất vượt mốc ở {b}/12 bài và vượt đối chứng mạnh nhất ở {n}/12 bài. "
        "So sánh này mô tả các lượt đã chạy. Việc chọn đối chứng theo kết quả trung bình "
        "và xem nhiều bài cùng lúc hạn chế khả năng suy rộng.",
    )
    doc.add_heading("Độ ổn định ở ba phương án thí điểm", level=2)
    rows = []
    for pid in ("P07", "P01", "P03"):
        p = ev[pid]
        pair = p["paired"][p["best"]]
        lo, hi = pair["ci95"]
        rows.append([
            pid, p["peer"], num(p["n"], 0),
            f"{pair['wins']} / {pair['ties']} / {pair['losses']}",
            f"{num(lo)} đến {num(hi)}",
        ])
    table(
        doc,
        ["Bài", "Đối chứng", "Cỡ mẫu", "Hơn / hòa / kém", "Khoảng 95%"],
        rows,
        [0.6, 1.34, 0.89, 1.54, 2.13],
        {2, 3, 4}, "Chênh lệch ghép cặp", size=11,
    )
    paragraph(
        doc,
        "Cỡ mẫu là số hồ sơ đầu vào mỗi lượt. Khoảng tin cậy 95% dùng phân phối t cho chênh lệch "
        "trung bình ghép theo hạt ngẫu nhiên, đơn vị nghìn đồng trong kỳ. "
        "Khoảng này chỉ phản ánh biến thiên trong mô phỏng, chưa tính sai lệch giả định.",
    )


def linked(doc, scenarios):
    doc.add_heading("Một khách có thể nhận mấy đề xuất?", level=1)
    s, absent, slack = scenarios
    early, later = s["repaired"], s["joint"]
    if not math.isclose(slack["repaired"]["simulated_net"], slack["joint"]["simulated_net"]):
        raise ValueError("Review slack-case comparison")
    raw = s["independent"]
    if raw["feasible_comparator"] or absent["params"]["staff_pct"] or slack["n"] != 80:
        raise ValueError("Check integrated scenarios")
    if any(t[k]["violations"] or t[k]["remaining_conflicts"] or t[k]["reserve"] > t["budget"]
           for t in scenarios for k in ("joint", "repaired")):
        raise ValueError("Check eligibility and budget")
    paragraph(
        doc,
        f"Trong ví dụ phát triển riêng với hạt 42, ba bộ phận tạo {raw['proposals']} đề xuất "
        f"cho {raw['distinct']} khách trong số {num(s['n'], 0)} hồ sơ. Có "
        f"{raw['duplicates']} khách xuất hiện ở nhiều danh sách, chiếm "
        f"{num(100 * raw['conflict_rate'])}% số khách được đề xuất. "
        "Lịch gốc còn xung đột nên không thể dùng làm đối chứng về lợi ích.",
    )
    paragraph(
        doc,
        "Sau khi kiểm tra quyền liên hệ, giới hạn tần suất và hiệu lực đề xuất, "
        "mỗi khách được chọn nhiều nhất một hành động trong 30 ngày. "
        "P01 chọn sản phẩm và kênh, P07 bố trí chuyên viên phù hợp cho cuộc gọi. "
        "P04 chỉ đưa việc xem xét hồ sơ vào hàng đợi, không cấp tín dụng.",
    )
    paragraph(
        doc,
        "Để so trên cùng kỳ, P02 chia đều giá trị gói trong một năm cho 12 tháng. "
        "P03 quy đổi giá trị tiền gửi theo 30 ngày trên số ngày hợp đồng. "
        "Chi phí liên hệ chỉ trừ một lần. Điểm phục vụ P07 không được cộng vào lợi ích.",
    )
    doc.add_heading("Hai lịch đều nằm trong quỹ", level=2)
    paragraph(
        doc,
        "Lịch sửa xét từng đề xuất theo giá trị ròng giảm dần, kiểm quỹ và hạn mức kênh. "
        "Lịch phối hợp thử lại tối đa ba lượt sau khi loại các cuộc gọi không xếp được. "
        f"Cùng một quỹ {num(s['budget'], 0)} nghìn đồng, hai lịch cho kết quả dưới đây.",
        keep=True,
    )
    table(
        doc,
        ["Chỉ số trong 30 ngày", "Lịch sửa", "Lịch phối hợp"],
        [
            ["Khách được liên hệ", early["contacts"], later["contacts"]],
            ["Cuộc gọi", early["channel_load"][0], later["channel_load"][0]],
            *[[label, num(early[key]), num(later[key])] for label, key in [
                ("Dự phòng tối đa, nghìn đồng", "reserve"),
                ("Chi mô phỏng, nghìn đồng", "simulated_spend"),
                ("Giá trị ròng dự báo, nghìn đồng", "net"),
                ("Giá trị ròng mô phỏng, nghìn đồng", "simulated_net")]],
        ],
        [3.54, 1.42, 1.54], {1, 2}, "Đối chiếu hai lịch dưới cùng ngân sách",
    )
    paragraph(
        doc,
        f"Lịch phối hợp tạo thêm {num(later['simulated_net'] - early['simulated_net'])} "
        "nghìn đồng so với lịch sửa trong lượt này. Bộ chấm dùng cùng cú sốc nhu cầu "
        "cho hai lịch. Hiệu quả từng kênh và xác suất chi ưu đãi đều là giả định.",
    )
    paragraph(
        doc,
        f"Nếu không có chuyên viên, cả hai lịch phải bỏ cuộc gọi. "
        f"Lịch sửa còn {absent['repaired']['contacts']} liên hệ, trong khi lịch phối hợp "
        f"phân bổ lại được {absent['joint']['contacts']} liên hệ qua tin nhắn và ứng dụng. "
        "Hai lịch vẫn phải tuân thủ hạn mức riêng cho từng kênh.",
    )
    doc.add_heading("Khi nào nên giữ lịch sửa?", level=2)
    paragraph(
        doc,
        f"Khi dư công suất trên {slack['n']} hồ sơ, cả hai lịch cùng đạt "
        f"{num(slack['joint']['simulated_net'])} nghìn đồng. Trong một phép kiểm riêng "
        "với một vùng thiếu chuyên viên, ba lượt phối hợp chỉ đạt 10 nghìn so với 11 nghìn "
        "của lịch sửa. Vì vậy hệ thống so cả hai lịch khả thi theo dự báo trước khi chấm. "
        "Ba lượt thử chưa bảo đảm tối ưu chung.",
    )


def risks(doc, ev, sources):
    doc.add_heading("Khi nào nên giữ quy tắc đơn giản?", level=1)
    p9 = ev["P09"]["paired"]["roster_edf"]
    paragraph(
        doc,
        f"P09 cho thấy sai lệch khi chọn đối chứng quá yếu. So với xử lý theo thứ tự đến, "
        f"phương án đề xuất tăng trung bình {num(ev['P09']['paired']['baseline']['mean'], 1)} "
        "hồ sơ đúng hạn mỗi ngày. Nhưng khi dùng cùng lịch ca và ưu tiên hồ sơ gần hạn nhất, "
        f"quy tắc này lại hơn đề xuất {num(-p9['mean'], 1)} hồ sơ mỗi ngày và thắng "
        f"cả {p9['losses']} lượt. Nên giữ cách ưu tiên theo hạn để kiểm tra tiếp.",
    )
    paragraph(
        doc,
        "P02 hòa với cách lần lượt điều chỉnh từng gói. P06 cũng hòa với mức hoàn tiền "
        "đồng nhất đã tinh chỉnh. P08 thấp hơn cách chia đều trong bốn trên năm lượt. "
        "Chưa có cơ sở đề nghị tăng độ phức tạp cho ba bài này.",
    )
    p5 = ev["P05"]["paired"]["per_minute"]
    paragraph(
        doc,
        f"Ở P05, số lượt hoàn tất kỳ vọng tăng trung bình {num(p5['mean'])} so với "
        "cách ưu tiên theo tác động mỗi phút. Khoảng tin cậy 95% từ "
        f"{num(p5['ci95'][0])} đến {num(p5['ci95'][1])} lượt chứa cả 0. "
        "Chưa thể kết luận cách phân bổ mới giúp nhiều khách hoàn tất hơn.",
    )
    doc.add_heading("Tiền gửi mới hay tiền chuyển giữa tài khoản?", level=2)
    p = ev["P03"]
    paragraph(
        doc,
        "Trang ", ("tiền gửi tiết kiệm trực tuyến", sources["DEP"]),
        " mô tả nhiều cách xử lý khi đến hạn. P03 vì thế tách người tự tái tục và trừ "
        "chi phí ưu đãi của họ. Trung bình mỗi lượt, số dư sản phẩm tăng "
        f"{num(mean(p, 'extra_product_k') / 1000)} triệu đồng, trong đó "
        f"{num(mean(p, 'internal_k') / 1000)} triệu chuyển nội bộ. Chỉ còn "
        f"{num(mean(p, 'extra_bank_k') / 1000)} triệu đồng vốn tăng ròng. "
        "Đây là số dư, cần quy đổi theo giá vốn và kỳ hạn trước khi tính lợi ích.",
    )
    paragraph(
        doc,
        f"Chi ưu đãi kỳ vọng cho người vốn sẽ tái tục là "
        f"{num(mean(p, 'already_renewing_cost_k') / 1000)} triệu đồng mỗi lượt. "
        "Nếu chưa liên kết được các tài khoản cùng chủ hoặc thiếu giá vốn, "
        "chỉ trình bày dòng tiền và tạm dừng đề xuất ưu đãi.",
    )
    doc.add_heading("Mô hình giữ chân có dự báo đúng không?", level=2)
    p = ev["P10"]
    s = [r["details"]["solve"] for r in p["runs"]]
    brier = [fmean(x[k]["brier"] for x in s) for k in ("logit", "constant")]
    worse = sum(x["logit"]["ece"] > x["constant"]["ece"] for x in s)
    paragraph(
        doc,
        "P10 học riêng từ một nhóm đối chứng và hai nhóm hỗ trợ ngẫu nhiên trong lịch sử "
        "giả lập. Mô hình hồi quy logistic chỉ dùng nhãn đã đủ hạn. Trên khách mới, "
        f"sai số bình phương trung bình của xác suất giảm từ {num(brier[1],3)} "
        f"với dự báo hằng xuống {num(brier[0],3)}. Tuy nhiên, độ lệch giữa xác suất "
        f"và tần suất quan sát trong năm khoảng lại tăng ở {worse}/{len(s)} lượt.",
    )
    paragraph(
        doc,
        f"Mỗi lượt mô hình đề xuất trung bình {num(mean(p, 'treated'), 0)} liên hệ. "
        f"Bộ chấm biết trước tác động ẩn và đếm được trung bình {num(mean(p, 'harmful'), 1)} "
        "liên hệ bất lợi. Ngoài thực tế không thể quan sát đồng thời một khách có và "
        "không nhận hỗ trợ. Cần duy trì nhóm đối chứng và quyền dừng liên hệ.",
    )
    doc.add_heading("Kiểm soát báo nhầm có đủ không?", level=2)
    p = ev["P12"]
    paragraph(
        doc,
        f"P12 chạy {num(mean(p, 'replications'),0)} lần lặp trong mỗi kịch bản. Khi mọi "
        f"tác động bằng 0, tỷ lệ báo thắng sai ở ít nhất một nhóm là {num(100 * mean(p, 'null_fwer'))}%. "
        f"Khi có tác động dương, xác suất phát hiện trung bình chỉ {num(100 * mean(p, 'power'))}%. "
        f"Có {num(100 * mean(p, 'wrong_selection'))}% lượt chọn sai ít nhất một nhóm "
        "nếu tính cả lợi ích gần 0. Cần chốt trước mức lợi ích tối thiểu đáng triển khai.",
    )


    pair = p["paired"]["neyman"]
    paragraph(
        doc,
        f"Về tiền, P12 hơn cách phân bổ gần đúng theo Neyman trung bình "
        f"{num(pair['mean'])} nghìn đồng. Khoảng tin cậy 95% từ "
        f"{num(pair['ci95'][0])} đến {num(pair['ci95'][1])} nghìn đồng còn bao gồm "
        "cả khả năng thiệt hại. Nên thử lại khi có ước lượng tốt hơn về hiệu ứng từng nhóm.",
    )


def delivery(doc, ev):
    doc.add_heading("Điều kiện trước khi thử ngoại tuyến", level=1)
    paragraph(
        doc,
        "Đề nghị giới hạn P07 ở một cụm vận hành, một loại ca và hai nhóm kỹ năng. "
        "Nhật ký đã thay mã phải nằm trong môi trường của bên quản lý dữ liệu. "
        "Chưa giao việc tự động, liên hệ khách hay thay đổi chính sách thật.",
        keep=True,
    )
    table(
        doc,
        ["Tuần", "Công việc", "Bằng chứng để chuyển bước"],
        [
            ["1", "Dựng lịch sử ca làm.", "Đối chiếu mã, kỹ năng, địa bàn, thời gian rảnh và giờ đến hạn."],
            ["2", "Chạy lại cùng một ca bằng nhiều quy tắc.",
             "Giải thích chênh lệch với lịch cũ, cách chia đều và cách xếp theo giá trị mỗi phút."],
            ["3", "Thử ca thiếu người và xử lý chậm.",
             "Liệt kê hồ sơ chờ, ngày giờ trễ và người có tải cao nhất."],
            ["4", "Chấm trên ca chưa dùng để hiệu chỉnh.",
             "Trưởng ca kiểm một ca quá tải và xác nhận từng hồ sơ có đúng một nơi xử lý hoặc chờ."],
        ],
        [0.67, 2.28, 3.55], set(), "Thiết kế thử nghiệm ngoại tuyến",
    )
    paragraph(
        doc,
        "Giữ lịch cũ nếu dữ liệu chưa được phép dùng, còn vi phạm kỹ năng, vùng, thời lượng "
        "hoặc tỷ lệ trễ vượt ngưỡng đã thống nhất. Chỉ thảo luận bước thử có giám sát khi "
        "lợi ích vượt đối chứng đã chọn trước và đạt mọi chỉ tiêu bảo vệ.",
    )
    doc.add_heading("Giới hạn tính toán", level=2)
    loads = read("reports/loads.json")
    stress = next(r for r in loads["runs"] if r["profile"] == "stress" and r["project"] == "P04")
    if loads["state"] != "VERIFIED" or stress["methods"]["solve"]["status"] != "TIME_LIMIT_FEASIBLE":
        raise ValueError("Check P04 time limit")
    rows = []
    for case, size in [("million", 1_000_000), ("ten-million", 10_000_000)]:
        stream = read(f"reports/scale/{case}.json")
        m, k = stream["manifest"], stream["metrics"]
        if (
            m["state"] != "VERIFIED" or m["exit_code"] or k["violations"]
            or k["status"] != "FEASIBLE" or k["active_products"] != 50
            or m["config"]["block"] != 10_000 or m["processed"] != size
            or k["blocks"] * m["config"]["block"] != size
            or m["disclaimer"] != DISCLAIMER or k["disclaimer"] != DISCLAIMER
        ):
            raise ValueError(f"Check stream report for {case}")
        rows.append([
            num(m["processed"], 0), num(k["blocks"], 0), num(m["wall_s"], 4),
            num(m["resources"]["process_peak_MiB"]),
        ])
    paragraph(
        doc,
        "P01 xử lý từng khối 10.000 khách giả lập. Danh mục có 50 mã thuộc 6 nhóm sản phẩm. "
        "Mỗi khách đủ điều kiện tối đa một bậc giá trong mỗi nhóm. "
        "Thời gian đo toàn tiến trình, gồm cả sinh dữ liệu và kiểm tra.",
        keep=True,
    )
    table(
        doc, ["Số khách", "Số khối", "Thời gian (giây)", "Bộ nhớ đỉnh (MiB)"],
        rows, [1.45, 1.15, 1.85, 2.05], {0, 1, 2, 3}, "Hai phép thử tải riêng của P01",
    )
    paragraph(
        doc,
        "Cả hai lượt đều cho nghiệm khả thi (FEASIBLE). Chỉ kiểm tra lại ba khối mỗi lượt. "
        "Chưa chứng minh tối ưu toàn cục hay tốc độ vận hành thực tế.",
    )
    paragraph(
        doc,
        f"Ở lượt mặc định với {num(stress['n'],0)} hồ sơ, P04 hết thời gian, trả về phương án khả thi "
        "nhưng thiếu cận để đo khoảng cách tới tối ưu. Không dùng kết quả để duyệt hạn mức.",
    )
    doc.add_heading("Kiểm tra lại một ca", level=2)
    paragraph(
        doc,
        "Từ ", ("kho mã GitHub", GITHUB), ", cài môi trường theo hướng dẫn. "
        "Lệnh sau dựng lại ca đầu tiên của P07 trong tập đánh giá.",
        keep=True,
    )
    paragraph(
        doc,
        f"python lab.py run P07 --profile standard --seed {ev['P07']['seeds'][0]}",
        keep=True,
    )
    paragraph(
        doc,
        "So sánh tệp metrics.json với lượt cùng hạt trong reports/evaluation.json. "
        "Dùng validator.json để kiểm tra vi phạm. ",
        ("Bản minh họa trên web", SITE), " dùng ví dụ phát triển, tách khỏi lượt kiểm tra này.",
    )


EXTENDED = {
    "P13": ("Điểm ATM, nghìn đồng", "buffered"),
    "P14": ("Khách mỗi ngày", "baseline"),
    "P15": ("Điểm mỗi tuần", "planned"),
    "P16": ("Triệu đồng, 6 quý", "baseline"),
}


def load_extended():
    with (ROOT / "reports/extended/summary.csv").open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    records = {r["project"]: r for r in rows}
    if len(rows) != len(EXTENDED) or set(records) != set(EXTENDED):
        raise ValueError("Missing or duplicate extension")
    data = {}
    for pid, (_, peer) in EXTENDED.items():
        item = records[pid]
        path = f"reports/extended/{pid}.json"
        source = read(path)
        runs = source["runs"]
        seeds = [int(v) for v in item["seeds"].split()]
        if (
            item["notice"] != DISCLAIMER or source["disclaimer"] != DISCLAIMER
            or item["evidence"] != path or source["project"] != pid
            or item["version"] != source["code_hash"] or item["run"] != source["evidence"]
            or source["state"] != "VERIFIED" or item["violations"] != "0"
            or item["comparator"] != peer or source["profile"] != "standard"
            or source["seeds"] != seeds or len(set(seeds)) != 5 or len(runs) != 5
            or [r["meta"]["seed"] for r in runs] != seeds
        ):
            raise ValueError(f"Verify {pid} evidence and comparison group")
        if any(
            r["meta"]["code_hash"] != item["version"] or r["meta"]["exit_code"] != 0
            or r["meta"]["state"] != "VERIFIED" or r["meta"]["mode"] != "holdout"
            or r["meta"]["n"] != int(item["n"]) or r["violations"] or r["unit"] != item["unit"]
            or r["project"] != pid or r["disclaimer"] != DISCLAIMER
            for r in runs
        ):
            raise ValueError(f"Failed or inconsistent run for {pid}")
        scores = {
            method: fmean(r["methods"][method]["kpi"] for r in runs)
            for method in runs[0]["methods"]
        }
        pair = source["paired"][peer]
        lo, hi = pair["ci95"]
        checks = {
            "baseline": scores["baseline"], "solve": scores["solve"],
            "comparator_mean": scores[peer], "delta": scores["solve"] - scores[peer],
            "lower": lo, "upper": hi, "wins": pair["wins"],
            "ties": pair["ties"], "losses": pair["losses"],
        }
        if any(
            not math.isclose(float(item[key]), val, abs_tol=1e-7)
            for key, val in checks.items()
        ):
            raise ValueError(f"Mismatch between CSV and JSON for {pid}")
        if (max(scores[k] for k in scores if k != "solve") != scores[peer]
                or not math.isclose(pair["mean"], checks["delta"], abs_tol=1e-7)
                or sum(pair[k] for k in ("wins", "ties", "losses")) != len(runs)):
            raise ValueError(f"Check paired differences in {pid}")
        data[pid] = dict(n=int(item["n"]), pair=pair, peer=peer, runs=runs, **checks)
    if data["P13"]["losses"] != 5 or data["P16"]["wins"] != 5:
        raise ValueError("Revisit P13 and P16 comparisons")
    for k in ("P14", "P16"):
        if not data[k]["lower"] < 0 < data[k]["upper"]:
            raise ValueError(f"Revisit interval for {k}")
    return data


def appendix(doc, ev, extended):
    heading = doc.add_heading("Phụ lục về bốn bài toán mở rộng", level=1)
    heading.paragraph_format.page_break_before = True
    first = sum(len(p["runs"]) for p in ev.values())
    added = sum(len(p["runs"]) for p in extended.values())
    paragraph(
        doc,
        f"Ngoài {first} lượt kiểm tra của 12 bài đầu, bốn bài mới có thêm {added} lượt, "
        f"nâng tổng số lên {first + added}. Mỗi bài mới dùng năm bộ dữ liệu giả lập. "
        "Bảng so sánh trung bình với đối chứng có điểm cao nhất của từng bài. "
        "Chênh lệch dương có lợi cho phương án đề xuất.",
        keep=True,
    )
    rows = []
    for pid, (label, _) in EXTENDED.items():
        p = extended[pid]
        rows.append([
            f"{pid}  {label}", num(p["comparator_mean"]), num(p["solve"]),
            num(p["delta"], signed=True), f"{p['wins']} / {p['ties']} / {p['losses']}",
        ])
    table(
        doc, ["Bài và đơn vị", "Đối chứng", "Đề xuất", "Chênh", "Hơn / hòa / kém"],
        rows, [2.13, 1.04, 0.99, 0.95, 1.39], {1, 2, 3, 4}, "Đánh giá bốn bài mở rộng", size=11,
    )

    def avg(pid, metric, method="solve"):
        return fmean(row["methods"][method][metric] for row in extended[pid]["runs"])

    doc.add_heading("P13. Dự trữ thêm giúp giảm chi phí tiếp quỹ", level=2)
    p = extended["P13"]
    saving = avg("P13", "holding_k", "buffered") - avg("P13", "holding_k")
    penalty = sum(
        avg("P13", k) - avg("P13", k, "buffered") for k in ("shortage_cost_k", "terminal_cost_k")
    )
    paragraph(
        doc,
        "Điểm bằng chi phí nhân với −1. "
        f"Với {p['n']} máy giả lập trong 14 ngày, lịch tối ưu theo dự báo thua cả năm lượt "
        "khi so với lịch giữ nguyên ngày tiếp quỹ và tăng dự trữ. Chi phí giữ tiền giảm "
        f"{num(saving, 1)} nghìn đồng nhưng phần phạt thiếu quỹ tăng {num(penalty, 1)} nghìn. "
        f"Tổng chi phí cao hơn {num(-p['delta'], 1)} nghìn đồng mỗi lượt.",
    )
    doc.add_heading("P14. Chưa rõ số khách phục vụ có tăng hay không", level=2)
    p = extended["P14"]
    paragraph(
        doc,
        f"So với chọn điểm theo mật độ, phương án phủ tối đa phục vụ thêm trung bình "
        f"{num(p['delta'], 1)} khách mỗi ngày. Khoảng tin cậy 95% của chênh lệch từ "
        f"{num(p['lower'])} đến {num(p['upper'])} khách vẫn chứa 0. "
        f"Còn trung bình {num(avg('P14', 'unserved'), 1)} khách có nhu cầu chưa được phục vụ.",
    )
    doc.add_heading("P15. Ít bỏ sót hơn nhưng báo nhầm nhiều hơn", level=2)
    p = extended["P15"]
    paragraph(
        doc,
        f"Trên {p['n']} tài khoản mỗi lượt, thay dự báo theo lịch thu chi bằng phân vị "
        f"rủi ro làm số ca bỏ sót trung bình giảm từ {num(avg('P15', 'missed', 'planned'), 1)} "
        f"xuống {num(avg('P15', 'missed'), 1)}. Số báo nhầm tăng từ "
        f"{num(avg('P15', 'false_alerts', 'planned'), 1)} lên "
        f"{num(avg('P15', 'false_alerts'), 1)} mỗi tuần. "
        "Cần kiểm lại mức phiền nhiễu chấp nhận được trước khi chọn ngưỡng.",
    )
    doc.add_heading("P16. Lợi ích ròng tăng dù một số sáng kiến phải chờ", level=2)
    p = extended["P16"]
    paragraph(
        doc,
        f"Lập lịch theo nguồn lực và quan hệ phụ thuộc tốt hơn xếp theo tỷ suất lợi ích ròng trên chi phí "
        f"ở cả năm lượt. Khoảng tin cậy 95% cho chênh lệch vẫn rộng, từ {num(p['lower'])} "
        f"đến {num(p['upper'])} triệu đồng. Lợi ích mất do khởi động muộn là "
        f"{num(avg('P16', 'delay_loss'))} triệu so với "
        f"{num(avg('P16', 'delay_loss', 'baseline'))} triệu ở đối chứng. "
        "Để tính phần mất này, mỗi danh mục được so với giả định mọi sáng kiến đã chọn cùng bắt đầu từ quý đầu. "
        "Lợi ích ròng đã phản ánh thời gian chờ nên không trừ lần nữa.",
    )


def save(doc, target, ev, sources):
    content = BytesIO()
    doc.save(content)
    archive = BytesIO()
    with ZipFile(content) as src, ZipFile(archive, "w", compression=ZIP_DEFLATED) as out:
        for name in src.namelist():
            if name == "docProps/thumbnail.jpeg":
                continue
            blob = src.read(name)
            if name in ("docProps/core.xml", "word/settings.xml", "word/document.xml", "_rels/.rels"):
                root = etree.fromstring(blob)
                for node in list(root.iter()):
                    local = etree.QName(node).localname
                    if local in ("created", "modified", "creator", "lastModifiedBy", "rsids"):
                        node.getparent().remove(node)
                    elif local == "Relationship" and node.get("Type", "").endswith("/thumbnail"):
                        node.getparent().remove(node)
                    else:
                        for key in list(node.attrib):
                            if etree.QName(key).localname.startswith("rsid"):
                                del node.attrib[key]
                blob = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            out.writestr(ZipInfo(name), blob, compress_type=ZIP_DEFLATED)
    archive.seek(0)
    reopened = Document(archive)
    links = {r.target_ref for r in reopened.part.rels.values() if r.is_external}
    expected = {GITHUB, SITE, *(sources[key] for key in ("AR25", "DEP", "VIP"))}
    if links != expected or DISCLAIMER != reopened.sections[0].header.paragraphs[0].text:
        raise ValueError("Review links and notice")
    if reopened.core_properties.author or reopened.core_properties.last_modified_by:
        raise ValueError("Remove personal metadata")
    for pid, row in zip(PROJECTS, reopened.tables[1].rows[1:], strict=True):
        if pid not in row.cells[0].text or num(ev[pid]["mean"]["solve"]) != row.cells[3].text:
            raise ValueError(f"Check the displayed score for {pid}")
    target.write_bytes(archive.getvalue())
    print(f"{target.name}: {len(reopened.tables)} tables, {len(links)} links, {len(ev) + len(EXTENDED)} projects")


def main():
    ev, scenarios, sources = load()
    doc = template()
    intro(doc, ev, sources)
    portfolio(doc, ev)
    linked(doc, scenarios)
    risks(doc, ev, sources)
    delivery(doc, ev)
    appendix(doc, ev, load_extended())
    save(doc, ROOT / "reports/Retail_Decision_Lab.docx", ev, sources)


if __name__ == "__main__":
    main()
