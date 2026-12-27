"""Build the editable P07 report from public tables or compare it with a stored copy."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from lxml import etree
from openpyxl import load_workbook

from reports.dispatch.word.layout import clean, template
from .content import PAGES, TITLE, figures, LINKS
from .evidence import (B, C, EXAMPLE, H, HERE, NOTICE, SOURCES, ZIP,
                       fingerprint, require)

DOCX = HERE / "Appointment_Review.docx"
MANIFEST = HERE / "manifest.json"
CHART = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
CORNER = ["Chênh lệch điểm U", "Số hẹn chênh lệch"]
MAP = [
    ("summary rows protocol", "R30", "Hiệu cùng ca, hai cận và tần suất trái chiều."),
    ("manifest incident excluded plan protocol diagnostic", "Hai lần đăng ký", "Đối chiếu H và hai tập hạt."),
    ("protocol arithmetic", "Hai đồng hồ", "Ví dụ tự tạo, hẹn phút 150, hạn 205, ngưỡng 30."),
    ("protocol solver schema", "Bốn lịch", "Chênh lệch với đối chứng tính riêng trong từng luật."),
    ("summary rows protocol statistics", "Hai điều kiện", "Cận t theo ca, so phân số trước làm tròn."),
    ("summary rows", "R30", "U = S − 14.000 × N, số ca theo dấu d_utility."),
    ("summary rows", "R30", "Hủy và trễ, đếm ca theo dấu và độ lớn d_bad."),
    ("rows summary", "R30, chỉ số 824 và 21", "Đếm bảng chéo theo dấu d_utility và d_bad."),
    ("rows plan", "R30, chỉ số 600, 923, 106 và 45", "Cực trị, hủy và trễ bù trừ."),
    ("summary rows protocol", "Bốn cấu hình", "Trung bình hiệu, lịch chọn và số lần hòa dự báo."),
    ("summary rows", "Số hẹn", "Tỷ lệ gộp, trung bình tỷ lệ, tăng điểm kèm tăng N."),
    ("summary rows plan", "Cực trị", "Độ lệch chuẩn mẫu, thắng, hòa, thua, hạt đầu tiên."),
    ("review summary manifest protocol guide diagnostic", "Chỉ số 528", "Kiểm trạng thái và thời gian sáu bước."),
    ("review audit manifest ledger arithmetic checks", "Kiểm sổ", "Phạm vi kiểm, ba dấu và giới hạn."),
]


def workbook(data, i):
    # The shared layout has default labels inherited from an older study.
    wb = load_workbook(BytesIO(data))
    ws = wb["Data"]
    ws["A1"] = CORNER[i-1]
    ws.column_dimensions["A"].width = 38
    out = BytesIO()
    wb.save(out)
    return clean(out)


def build():
    d = template()
    d.core_properties.title = TITLE
    d.core_properties.subject = "P07 • Thử nghiệm giữ hẹn trên 1.024 ca thiếu người"
    footer = d.sections[0].footer.paragraphs[0]
    footer.runs[0].text = "Retail Decision Lab      /      P07     Giữ hẹn giữa ca      /      Trang "
    for fn in PAGES:
        fn(d)
    raw, result = BytesIO(), BytesIO()
    d.save(raw)
    with ZipFile(BytesIO(clean(raw))) as src, ZipFile(result, "w") as dest:
        for path in sorted(src.namelist()):
            blob = src.read(path)
            if path.startswith("word/embeddings/") and path.endswith(".xlsx"):
                blob = workbook(blob, int(Path(path).stem[-1]))
            dest.writestr(ZipInfo(path), blob, compress_type=ZIP_DEFLATED)
    return result.getvalue()


def verify_chart(src, idx):
    title, source, cats, names, vals, low, high, _, _ = figures()[idx]
    path = f"word/charts/chart{idx}.xml"
    tree = etree.fromstring(src.read(path))
    series = tree.findall(".//"+CHART+"ser")
    require(len(series)==len(names)==len(vals) and
            all(low<=v<high for col in vals for v in col),path)
    workbook_name = f"word/embeddings/chart{idx}.xlsx"
    rels = etree.fromstring(src.read(f"word/charts/_rels/chart{idx}.xml.rels"))
    require(tree.find(CHART+"externalData").get(qn("r:id"))=="rId1" and
            len(rels)==1 and rels[0].get("Id")=="rId1"
            and rels[0].get("Target")==f"../embeddings/chart{idx}.xlsx", "liên kết "+path)
    binary = src.read(workbook_name)
    with ZipFile(BytesIO(binary)) as embedded:
        inspect_parts(embedded)
    wb = load_workbook(BytesIO(binary))
    require(wb.sheetnames==["Data"],workbook_name)
    ws = wb["Data"]
    require(ws["A1"].value==CORNER[idx-1] and
            [ws.cell(j,1).value for j in range(len(cats)+3,len(cats)+6)]==[title,source,NOTICE],
            "nguồn và chú giải "+workbook_name)
    for k, s in enumerate(series):
        col = "$" + "BCD"[k]
        for key,ref,items in [
            ("tx",f"{col}$1",[names[k]]),
            ("cat","$A$2:$A$"+str(len(cats)+1),cats),
            ("val",f"{col}$2:{col}$"+str(len(cats)+1),vals[k]),
        ]:
            node = s.find(CHART+key)
            require(node.findtext(".//"+CHART+"f")=="Data!"+ref, path+" công thức")
            cells = [ws[ref].value] if key=="tx" else [row[0].value for row in ws[ref]]
            pts = node.findall(".//"+CHART+"pt")
            require(cells==items and
                    [(p.get("idx"),p.findtext(CHART+"v")) for p in pts]==
                    [(str(i),str(x)) for i,x in enumerate(items)], path+" dữ liệu "+ref)
    return {"chart": path, "workbook":workbook_name, "source":source,
            "title":title, "categories":cats, "values":dict(zip(names, vals))}


def inspect_parts(z):
    require(not z.testzip() and len(z.namelist())==len(set(z.namelist())), "cấu trúc ZIP")
    for path in z.namelist():
        if not path.endswith((".xml",".rels")):
            continue
        blob = z.read(path)
        require(all(s not in blob.lower() for s in
                    (b'file:/',b':\\',b'/users/',b'lastmodifiedby',
                     b'dc:creator',b'\\users\\')),"thuộc tính "+path)
        tree = etree.fromstring(blob)
        if path.endswith('.rels'):
            for entry in tree:
                if entry.get('TargetMode') == 'External':
                    require(path == 'word/_rels/document.xml.rels' and
                            entry.get('Type').endswith('/hyperlink') and
                            entry.get('Target') in LINKS.values(), 'liên kết ngoài '+path)


def check(blob):
    with ZipFile(BytesIO(blob)) as src:
        inspect_parts(src)
        charts = [verify_chart(src,idx) for idx in figures()]
    d = Document(BytesIO(blob))
    headers = [p.text for p in d.paragraphs if p.style.name in ("Title","Heading 1")]
    require(len(headers)==len(PAGES)==len(MAP)==14 and len(d.inline_shapes)==2 and
            d.sections[0].header.paragraphs[0].text==NOTICE, "cấu trúc Word")
    for index,shape in enumerate(d.inline_shapes,1):
        chart = shape._inline.find(".//"+CHART+"chart")
        relation = d.part.related_parts[chart.get(qn("r:id"))]
        require(str(relation.partname)==f"/word/charts/chart{index}.xml",
                "liên kết Word với biểu đồ "+str(index))
    urls = [d.part.rels[n.get(qn("r:id"))].target_ref for n in d._element.xpath(".//w:hyperlink")]
    require(urls == [LINKS[k] for k in ("study", "result", "incident", "study", "study", "result")],
            "đích của sáu liên kết")
    tabs = []
    p = 0
    chart_pages = []
    for block in d.iter_inner_content():
        if isinstance(block,Table):
            name = block._tbl.tblPr.find(qn("w:tblCaption")).get(qn("w:val"))
            rows = [[c.text for c in r.cells] for r in block.rows]
            require(all(t.strip() for row in rows for t in row), name)
            tabs.append({"page":p, "caption":name, "rows":rows})
        elif block.style.name in ("Title","Heading 1"):
            p += 1
        elif block._p.xpath(".//w:drawing"):
            chart_pages.append(p)
    require(len(tabs)==18 and chart_pages==[6,7], "vị trí bảng và biểu đồ")
    for data,page in zip(charts,chart_pages, strict=True):
        data["page"] = page
    pages = [{"page":i, "title":t,"sources":[SOURCES[k] for k in keys.split()],
              "scope":scope, "calculation":rule}
             for i,(t,(keys,scope,rule)) in enumerate(zip(headers, MAP, strict=True),1)]
    return {"notice":NOTICE, "file":DOCX.name, "sha256":sha256(blob).hexdigest(),
            "commit":"f1175fee", "links":LINKS, "external_archive_sha256":ZIP,
            "commitments":{"C":C,"H":H,"B":B},
            "sources_sha256_lf":fingerprint(), "pages":pages, "tables":tabs, "charts":charts,
            "manual_example":[list(r) for r in EXAMPLE]}


def verify_pdf(file, result):
    import pdfplumber

    with pdfplumber.open(file) as f:
        require(len(f.pages)==len(PAGES), "số trang in "+str(len(f.pages)))
        expected = [(1,"study"), (1,"result"), (2,"incident"), (2,"study"),
                    (14,"study"), (14,"result")]
        urls = [(n,link["uri"]) for n,p in enumerate(f.pages,1) for link in p.hyperlinks]
        require(sorted(urls)==sorted((n,LINKS[label]) for n,label in expected),
                "đích liên kết PDF")
        for sheet,row in zip(f.pages,result["pages"],strict=True):
            text = sheet.extract_text()
            txt = "".join(text.split())
            for term in (NOTICE, row["title"], f"Trang {row['page']} / {len(PAGES)}"):
                require("".join(term.split()) in txt, f"PDF trang {row['page']} • {term}")
            # Numeric rows must remain legible on one line within their own page.
            lines = [" ".join(line.split()) for line in text.splitlines()]
            for table in result["tables"]:
                if table["page"]==row["page"]:
                    for values in table["rows"][1:]:
                        if row["page"] not in (2,4) and any(c.isdigit() for c in "".join(values)):
                            require(" ".join(values) in lines, "PDF • "+" ".join(values))
            for chart in result["charts"]:
                if chart["page"]==row["page"]:
                    for series in chart["values"].values():
                        for value in series:
                            require(str(value) in text.split(), "PDF • nhãn "+str(value))
                    for category in chart["categories"]:
                        require(category in text, "PDF • nhóm "+category)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check",action="store_true",help="Chỉ đối chiếu, không thay đổi tệp")
    ap.add_argument("--pdf",type=Path,help="PDF từ Word để kiểm thêm số trang và đầu chân trang")
    args = ap.parse_args()
    if args.pdf and not args.check:
        ap.error("--pdf cần --check")
    blob = build()
    result = check(blob)
    if args.check:
        require(DOCX.read_bytes()==blob,"Word khác bản dựng")
        require(json.loads(MANIFEST.read_bytes())==result,"manifest khác bản dựng")
        if args.pdf:
            verify_pdf(args.pdf, result)
    else:
        DOCX.write_bytes(blob)
        MANIFEST.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(NOTICE)
    print(DOCX.name, result["sha256"], "•", len(result["tables"]), "bảng •",
          len(result["charts"]), "biểu đồ", "• PDF đã đối chiếu" if args.pdf else "")


if __name__ == "__main__":
    main()
