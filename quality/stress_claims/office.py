"""Inspect delivered OOXML, including relationships, cached points, xlsx cells and notes."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from io import BytesIO
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .measure import CASES, DEMAND, FEES, NOTICE, ROOT, add, close, require

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
DOC = "reports/stress/word/Stress_Review.docx"
PPT = "reports/stress/slides/Stress_Brief.pptx"


def xml(package, name):
    return ET.fromstring(package.read(name))


def path_in_package(archive, name, link):
    folder, part = posixpath.split(name)
    return resolve(xml(archive, posixpath.join(folder, "_rels", part + ".rels")), folder, link)


def resolve(rels, base, identifier):
    entries = [r for r in rels if r.get("Id") == identifier]
    require(len(entries) == 1 and entries[0].get("TargetMode") != "External", "Liên kết nội bộ")
    return posixpath.normpath(posixpath.join(base, entries[0].get("Target"))).lstrip("/")


def text(node):
    return "".join(t.text or "" for t in node.findall(".//{*}t"))


def paragraphs(node):
    return "\n".join(text(p) for p in node.findall(".//{*}p"))


def tables(node):
    return [[[text(c) for c in row.findall("{*}tc")] for row in tbl.findall("{*}tr")]
            for tbl in node.findall(".//{*}tbl")]


def workbook(archive, chart, node):
    part = path_in_package(archive, chart, node.find(".//{*}externalData").get(RID))
    with ZipFile(BytesIO(archive.read(part))) as book:
        base = "xl/workbook.xml"
        sheet, = xml(book, base).findall(".//{*}sheet")
        name = sheet.get("name")
        target = path_in_package(book, base, sheet.get(RID))
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = [text(x) for x in xml(book, "xl/sharedStrings.xml")]
        cells = {}
        for cell in xml(book, target).findall(".//{*}c"):
            kind, v = cell.get("t", "n"), cell.findtext("{*}v")
            if kind == "inlineStr":
                v = text(cell)
            elif kind == "s":
                v = shared[int(v)]
            if v is not None:
                require(cell.find("{*}f") is None, "Bảng phải dùng giá trị đã chốt")
                add(cells, cell.get("r"), float(v) if kind == "n" else v)
        require(any(NOTICE in str(x) for x in cells.values()), "Thiếu nhãn mô phỏng trong .xlsx")
        return name, cells


def cached(block, formula, size):
    require(block.findtext(".//{*}f", "").replace("'", "") == formula, "Sai tham chiếu " + formula)
    count = int(block.find(".//{*}ptCount").get("val"))
    points = {}
    for item in block.findall(".//{*}pt"):
        add(points, int(item.get("idx")), item.findtext("{*}v"))
    require(count == size and set(points) == set(range(size)), "Thiếu điểm ở " + formula)
    return [points[i] for i in range(size)]


@dataclass(frozen=True)
class Spec:
    x: str
    unit: str
    labels: list
    values: list
    digits: int = 6
    label_format: str = "0"


def inspect_chart(archive, parent, link, expected):
    path = path_in_package(archive, parent, link.get(RID))
    tree = xml(archive, path)
    name, cells = workbook(archive, path, tree)
    series, = tree.findall(".//{*}ser")
    n = len(expected.values)
    title = cached(series.find("{*}tx"), name + "!$B$1", 1)[0]
    categories = cached(series.find("{*}cat"), f"{name}!$A$2:$A${n + 1}", n)
    numbers = cached(series.find("{*}val"), f"{name}!$B$2:$B${n + 1}", n)
    require(expected.x == cells["A1"] and title == cells["B1"] == expected.unit, path + " · đơn vị")
    require(categories == [cells[f"A{j+2}"] for j in range(n)] == expected.labels,
            path + " · nhãn nhóm")
    bottom = float(tree.find(".//{*}valAx/{*}scaling/{*}min").get("val"))
    top = float(tree.find(".//{*}valAx/{*}scaling/{*}max").get("val"))
    labels = tree.find(".//{*}dLbls")
    require(labels.find("{*}showVal").get("val") == "1" and
            labels.find("{*}numFmt").get("formatCode") == expected.label_format, path + " · nhãn số")
    for i, (v, reference) in enumerate(zip(numbers, expected.values), start=2):
        close(cells[f"B{i}"], float(v), path + f" · XLSX B{i}", 1e-11)
        close(float(v), round(reference, expected.digits), path + f" · giá trị B{i}", 1e-11)
        require(bottom <= min(0, float(v)) and top >= max(0, float(v)), path + " · trục bị cắt")


def chart_specs(summary, facts):
    menu = summary["P02"]["grid_worst_regret_k"]
    full = summary["P03"]["posthoc_base"]["full"]
    shift = summary["P13"]["scenes"]["shift"]["methods"]
    word = [
        Spec("Tỷ lệ cân nhắc", "Lãi tăng thêm (nghìn đồng)",
             ["25%", "50%", "62,5%", "75%", "100%"], facts["coverage"]),
        Spec("Phụ phí năm (điểm cơ bản)", "Chênh lệch (nghìn đồng)",
             list(map(str, FEES)), [full["effect_by_bp"][str(f)]["mean_k"] for f in FEES]),
        Spec("Ngày trong kỳ", "Cầu chưa phục vụ (bó)", list(map(str, range(14))),
             facts["daily"], label_format='[>=1]0;[<1]"<1"'),
    ]
    deck = {
        3: Spec("Quy tắc mở gói", "Mức bỏ lỡ (nghìn đồng)",
                ["Quyền chờ cũ", "Một bảng cố định", "Cân bằng hai biên"],
                [menu[k] for k in ("option", "pure", "robust")], 2, "0.00"),
        7: Spec("Lịch tiếp quỹ", "Số kỳ hụt trên 150 kỳ", ["Đơn giản", "Thích nghi cũ", "Premium"],
                [150 - shift[k]["met"] for k in ("simple", "candidate", "premium")], 0),
    }
    return word, deck


def vn(x, digits=2, signed=False):
    return (("+" if signed and x > 0 else "") + f"{x:,.{digits}f}").translate(
        str.maketrans(",.-", ".,−"))


def interval(stat):
    return " đến ".join(map(vn, stat["ci95_k"]))


def need(where, body, *terms):
    for term in terms:
        require(term in body, f"{where} · thiếu {term}")


def row_check(label, row, values):
    require(row == values, f"{label} · cần {values}, thấy {row}")


def check_funding_table(rows, summary):
    require(len(rows) == 6 and "gộp" in rows[0][1].lower() and "ngày" in rows[0][2].lower(),
            "P03 · tiêu đề cột")
    for row, scene, marker in zip(rows[1:], CASES, ["Cơ sở", "7 ngày", "31", "Biên", "Đảo"]):
        a = summary["fixed_20bp"][scene]
        need(scene, row[0], marker)
        row_check(scene, row[1:], [vn(a["scores_k"][k]) for k in ("bucket", "dated")] +
                  [vn(a["effect"]["mean_k"], signed=True)])


def verify_word(body, groups, s, facts):
    p, f, h = s["P02"], s["P03"], s["P13"]
    a, b, c, d, e, g, m, n, r, z = groups
    require(list(map(len, groups)) == [4, 5, 4, 4, 6, 2, 5, 2, 4, 4], "Word · cỡ bảng")
    for j, (code, rows, action) in enumerate([
        ("P02", "3.456", "giảm"), ("P03", "750", "tăng"), ("P13", "4.050", "Chi thêm")
    ], 1):
        primary = s[code]["primary"]
        need("Word · đơn vị", a[j][0], code)
        need("Word · tóm tắt", a[j][1], action, vn(primary["mean_k"]))
        row_check("Word · số cặp", [z[j][0], *z[j][2:]], [code, rows, str(primary["n"])])
    risk = p["grid_worst_regret_k"]
    for line, key in zip(b[1:], ("option", "mid", "pure", "robust")):
        need("Word P02", line[0], "(" + key + ")")
        row_check("Word P02 · bỏ lỡ", line[1:], [vn(risk[key]), vn(risk["option"]-risk[key])])
    for line, key, constraint in zip(c[1:], ("regular70_k", "thin70_k", "strict70_k"),
                                     ("từng phân khúc", "toàn thị trường", "từng phân khúc")):
        need("Word P02 · phản ví dụ", line[1], constraint)
        row_check("Word P02 · lãi", line[2], vn(p["posthoc_4620"][key], signed=True))
    for line, key in zip(d[1:], ("primary", "mid", "pure")):
        test = p[key]
        row_check("Word P02 · so sánh", line[1:],
                  [vn(test["mean_k"], signed=True), interval(test), str(test["positive"])])
    need("Word P02", body, "1.000 hồ sơ trong 12 tháng", "144", "1.120", "4620", "4629",
         "lỗ " + vn(-p["robust_profit_at_25_k"]), vn(facts["rank"][0]), vn(facts["rank"][1], signed=True))

    check_funding_table(e, f)
    row_check("Word P03 · 4512", g[1], [vn(v, signed=True) for v in facts["book"]])
    full = f["posthoc_base"]["full"]
    need("Word P03", body, "872", "4512", vn(facts["forecast"]), "27", "22/30", "3.650.000",
         "nghìn đồng nhân ngày", "250 điểm", "121,78 tỷ đồng", interval(f["primary"]),
         *(vn(abs(x)) for x in facts["seed4501"]), vn(-full["slope_k_per_bp"]),
         vn(full["break_even_bp"]), interval(full["effect_by_bp"]["250"]),
         *(vn(v) for v in full["posthoc_fieller_bp"]))

    shift = h["scenes"]["shift"]
    cheapest = sorted(shift["methods"], key=lambda k: shift["methods"][k]["operating_k"])[:4]
    for line, method, caption in zip(m[1:], cheapest, ("Cộng hai bó", "Thích nghi cũ",
                                                       "Tăng dự phòng", "Dự phòng cao")):
        x = shift["methods"][method]
        row_check("Word P13 · " + method, line,
                  [caption, vn(x["operating_k"]), vn(100*x["mean_fill"], 3) + "%",
                   f'{x["met"]}/150', "Có" if x["eligible"] else "Chưa"])
    row_check("Word P13 · chi phí", n[1], [vn(v, signed=True) for v in facts["components"]])
    for line, scenario in zip(r[1:], DEMAND):
        y = h["scenes"][scenario]
        x = y["methods"]["premium"]
        row_check("Word P13 · " + scenario, line[1:],
                  [vn(100*x["mean_fill"], 3) + "%", f'{x["met"]}/150',
                   f'{y["eligible_count"]}/9', f'{y["impossible"]["min_lost_fixed4"]}/150'])
    loss = sum(facts["daily"])
    peak = h["mean_lost_days_7_to_9_reversal_premium"]
    method = shift["methods"]["premium"]
    through = Fraction(method["through"])
    require(Fraction("0.9904601") <= through < Fraction("0.9904602"), "Word P13 · biên")
    need("Word P13", body, "14 ngày", "180 máy", "604", "98%", "90%", "32", "150",
         f'{method["any_below90"]}/150', f'{method["any_short3"]} kỳ', interval(h["primary"]),
         f'{h["max_misses"]} kỳ', vn(loss), vn(peak), vn(100*peak/loss, 1) + "%",
         str(through), "99,04601%", "99,04602%", *(vn(x, 6) for x in facts["binomial"]))


def verify_slides(slides, notes, grid, s, facts):
    p, f, h = s["P02"], s["P03"], s["P13"]
    for j in range(1, 11):
        need("Slide " + str(j), slides[j], NOTICE)
        need("Ghi chú " + str(j), notes[j], "Sources", "quality/stress_release/")
    need("Slide 2", slides[2], "27/30", "7/9", "12", "mẫu phát triển")
    need("Slide 3", slides[3], "nghìn đồng", "1.000", "12 tháng", vn(p["primary"]["mean_k"]),
         vn(p["pure"]["mean_k"]), vn(-p["robust_profit_at_25_k"]/1000) + " triệu", "6 lần")
    need("Ghi chú 3", notes[3], "144", interval(p["primary"]), interval(p["pure"]))
    example = p["posthoc_4620"]
    need("Slide 4", slides[4], "70%", "từng phân khúc", "1.000", "12 tháng", "Nghìn đồng",
         vn(example["regular70_k"], signed=True), vn(example["strict70_k"]))
    need("Ghi chú 4", notes[4], "4620", "144", vn(-example["thin70_k"]))
    check_funding_table(grid[5], f)
    need("Slide 5", slides[5], "20 điểm cơ bản", "30 danh mục", "Nghìn đồng")
    need("Ghi chú 5", notes[5], str(f["fixed_20bp"]["base"]["worst_seed"]), "872",
         vn(facts["forecast"]), vn(-facts["book"][-1]), interval(f["primary"]),
         interval(f["fixed_20bp"]["late"]["effect"]), "27 thắng, 1 hòa và 2 thua")
    full = f["posthoc_base"]["full"]
    row_check("Slide 6 · cột", grid[6][0], ["Phí bù vốn năm", "Thưởng 20", "Thưởng 10, 20, 30"])
    for line, bp in zip(grid[6][1:], (0, 100, 250, 500), strict=True):
        row_check("Slide 6 · phụ phí", line, [str(bp)+" điểm"] + [
            vn(f["posthoc_base"][k]["effect_by_bp"][str(bp)]["mean_k"], signed=True)
            for k in ("fixed", "full")
        ])
    need("Slide 6", slides[6], "điểm cơ bản năm", "nghìn đồng", vn(full["break_even_bp"]))
    need("Ghi chú 6", notes[6], vn(full["extra_peak_k"]/1000) + " triệu",
         vn(-full["slope_k_per_bp"]), interval(full["effect_by_bp"]["250"]))
    shift = h["scenes"]["shift"]["methods"]
    need("Slide 7", slides[7], vn(h["primary"]["mean_k"]) + " nghìn đồng", "39", "40%", "98%",
         vn(100 * shift["simple"]["mean_fill"]) + "%", "180 máy", "14 ngày")
    need("Ghi chú 7", notes[7], "32", "150/150", "111/150", "27", "95%",
         interval(h["primary"]), vn(shift["premium"]["operating_k"]), vn(shift["simple"]["operating_k"]))
    for line, scene in zip(grid[8][1:], DEMAND, strict=True):
        item = h["scenes"][scene]
        row_check("Slide 8 · " + scene, line[1:],
                  [f'{item["eligible_count"]} / 9', f'{item["impossible"]["min_lost_fixed4"]} / 150'])
    need("Slide 8", slides[8], "604", "4 ngày", "36", "98%")
    need("Ghi chú 8", notes[8], "36 trong 39", "10 kỳ", "40%", "160%")
    w = h["worst_shift_premium"]
    need("Slide 9", slides[9], vn(100*w["fill_rate"])+"%", vn(w["served_bundles"], 0),
         vn(w["demand_bundles"], 0), f'{w["below90"]} máy', "90%")
    need("Ghi chú 9", notes[9], str(w["seed"]), str(w["shortage_bundles"])+" bó",
         str(shift["premium"]["any_below90"])+" kỳ", str(shift["premium"]["any_short3"])+" kỳ")
    need("Slide 10", slides[10], "P02", "P03", "P13", "chưa có xác nhận thực địa")


def read_reports(summary, facts, root=ROOT, *, word_file=None, slides_file=None):
    word, ppt = chart_specs(summary, facts)
    with ZipFile(word_file or (root / DOC)) as package:
        main = "word/document.xml"
        doc = xml(package, main)
        header = doc.find(".//{*}headerReference")
        need("Word · đầu trang", text(xml(package, path_in_package(package, main, header.get(RID)))), NOTICE)
        for link, spec in zip(doc.findall(".//{*}chart"), word, strict=True):
            inspect_chart(package, main, link, spec)
        body = paragraphs(doc)
        verify_word(body, tables(doc), summary, facts)
    slides, notes, grid = {}, {}, {}
    with ZipFile(slides_file or (root / PPT)) as package:
        main = "ppt/presentation.xml"
        for i, part in enumerate(xml(package, main).findall(".//{*}sldId"), 1):
            path = path_in_package(package, main, part.get(RID))
            slide = xml(package, path)
            slides[i] = paragraphs(slide)
            folder, filename = posixpath.split(path)
            rels = xml(package, posixpath.join(folder, "_rels", filename + ".rels"))
            rid, = [link.get("Id") for link in rels if link.get("Type").endswith("/notesSlide")]
            notes[i] = paragraphs(xml(package, resolve(rels, folder, rid)))
            for table in tables(slide):
                add(grid, i, table)
            charts = slide.findall(".//{*}chart")
            require(len(charts) == int(i in ppt), f"Vị trí biểu đồ · {i}")
            if i in ppt:
                inspect_chart(package, path, charts[0], ppt[i])
    require(len(slides) == 10 and set(grid) == {2, 5, 6, 8, 10}, "Bố cục báo cáo")
    verify_slides(slides, notes, grid, summary, facts)
    return body, slides, notes
