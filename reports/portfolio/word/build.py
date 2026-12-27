"""Rebuild the editable management brief. Use --write to replace the deliverables."""
import argparse
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from openpyxl import load_workbook
from openpyxl.styles import Alignment

from reports.dispatch.word.layout import (
    chart, clean, font, page, paragraph, sub, table, tag, template,
)
from .content import TITLE, charts, pages
from .evidence import HERE, NOTICE, collect, need

TARGET = HERE/"Portfolio_Review.docx"
QA = HERE/".qa"


def corrected_book(raw, index):
    """Replace the shared chart template's labels with this report's own units."""
    book = load_workbook(BytesIO(raw))
    ws = book.active
    ws["A1"] = ["Đối chứng", "Đường cầu"][index-1]
    ws.column_dimensions["A"].width = 36
    for i in range(2,6):
        ws[f"A{i}"].alignment = Alignment(horizontal="left")
    bio = BytesIO()
    book.save(bio)
    return clean(bio)


def generate(facts):
    doc = template()
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Phạm vi diễn tập trên dữ liệu giả lập"
    doc.core_properties.keywords = "Retail Decision Lab, P07, P01, P13, P04"
    footer = doc.sections[0].footer.paragraphs[0]
    footer.clear()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    font(footer.add_run("Retail Decision Lab     Báo cáo điều hành     Trang "),10,color="3A505F")
    footer._p.append(tag("fldSimple",instr="PAGE"))
    footer.add_run(" / ")
    footer._p.append(tag("fldSimple",instr="NUMPAGES"))
    doc.styles["Normal"].paragraph_format.line_spacing = 1.21
    doc.styles["Normal"].paragraph_format.space_after = Pt(9)
    doc.styles["Heading 2"].paragraph_format.space_before = Pt(14)
    doc.styles["Heading 2"].paragraph_format.space_after = Pt(7)
    doc.styles["Heading 2"].font.size = Pt(13.5)
    for x in ("Normal","Heading 1","Heading 2","Title","Header","Footer"):
        props = doc.styles[x].element.get_or_add_rPr()
        for lang in props.findall(qn("w:lang")):
            props.remove(lang)
        props.append(tag("lang",val="vi-VN"))
    for idx,(name,blocks) in enumerate(pages(facts),1):
        if idx==1:
            doc.add_paragraph(name,style="Title")
        else:
            page(doc,name)
        for kind,val in blocks:
            if kind=="h":
                sub(doc,val)
            elif kind=="p":
                paragraph(doc,*val)
            elif kind=="cap":
                p = paragraph(doc,*val)
                fmt = p.paragraph_format
                fmt.space_before = Pt(5)
                fmt.space_after = Pt(7)
                fmt.line_spacing = 1.05
                for run in p.runs:
                    font(run,10.5,color="3A505F")
                for link in p.hyperlinks:
                    for run in link.runs:
                        font(run,10.5,color="164F7F")
            elif kind=="table":
                title,heads,data,widths,nums,pad,size=val
                table(doc,heads,data,widths,nums,title,size=size,padding=pad+6)
                grid = doc.tables[-1]
                for row in grid.rows:
                    for cell in row.cells:
                        cell.paragraphs[0].paragraph_format.line_spacing = 1.22 if idx==8 else 1.08
                if title=="Phân loại ca theo điểm và số hẹn lỡ":
                    cell = grid.cell(1,3)
                    cell._tc.get_or_add_tcPr().find(qn("w:shd")).set(qn("w:fill"),"FCE9DD")
                    font(cell.paragraphs[0].runs[0],size,True,"863D14")
            elif kind=="chart":
                key,height = val
                chart(doc,lambda:charts(facts),key,height)
            else:
                raise ValueError(kind)
    raw = BytesIO()
    doc.save(raw)
    out = BytesIO()
    with ZipFile(BytesIO(clean(raw))) as source, ZipFile(out,"w") as dest:
        for name in sorted(source.namelist()):
            data = source.read(name)
            if name.startswith("word/embeddings/chart"):
                data = corrected_book(data,int(name[-6]))
            dest.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--draft",action="store_true",help="Render candidate under .qa/ only")
    opts.add_argument("--write",action="store_true",help="Regenerate this report and its source manifest")
    opts.add_argument("--check",action="store_true",help="Compare the stored file to the in-memory build (default)")
    args = parser.parse_args()
    facts = collect()
    blob = generate(facts)
    if args.draft:
        QA.mkdir(exist_ok=True)
        (QA/TARGET.name).write_bytes(blob)
    else:
        from .check import manifest, verify, MANIFEST
        verify(blob,facts)
        receipt = manifest(blob)
        if args.write:
            TARGET.write_bytes(blob)
            MANIFEST.write_bytes(receipt)
        need(TARGET.read_bytes()==blob and MANIFEST.read_bytes().replace(b"\r\n",b"\n")==receipt,
             "Bản Word hoặc dấu nguồn khác bản dựng. Kiểm phiên bản môi trường và các chỉnh sửa.")
    print(NOTICE)
    print(TARGET.name,len(blob),"bytes")


if __name__=="__main__":
    main()
