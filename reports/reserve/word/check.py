"""Read back the delivered DOCX. Optionally inspect a PDF exported from Word."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import fmean
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook

from .build import OUT, build, figures
from .evidence import A, B, N, NOTICE, SCENES, U, joint, rows, require, tail_diff


def vn(x, signed=False):
    return format(x, "+,.2f" if signed else ",.2f").translate(str.maketrans(",.-", ".,−"))


def check(data, pdf=None):
    doc = Document(BytesIO(data))
    titles = [p.text for p in doc.paragraphs if p.style.name in {"Title","Heading 1"}]
    require(len(titles)==10 and len(doc.tables)==14 and len(doc.inline_shapes)==2, "Cấu trúc")
    require(doc.sections[0].header.paragraphs[0].text == NOTICE, "Đầu trang")
    # Direct checks with CSV means, including sign and the original group ordering.
    def table(i,r):
        return [cell.text for cell in doc.tables[i].rows[r].cells]
    for i,r,k in ((0,1,"score"),(0,4,"aux_es95_k"),(4,1,"avg_net_k"),(4,2,"fee_k"),
                  (4,4,"score"),(8,1,"aux_shortfall_k"),(8,2,"aux_es95_k")):
        a,b = (fmean(row[k] for row in rows[m]) for m in (A,B))
        require(table(i,r)[1:4]==[vn(a),vn(b),vn(b-a,True)], f"Bảng {i+1}, dòng {r+1}")
    for i,m in enumerate([A,B],1):
        require(int(table(3,i)[1])==sum(row["event"] for row in rows[m]), "Biến cố")
    require([int(table(5,i)[2]) for i in range(1,5)]==[
        sum((a["event"],b["event"])==v for a,b in zip(rows[A],rows[B],strict=True))
        for v in ((0,0),(1,1),(0,1),(1,0))], "Tổ hợp biến cố")
    require(f"{joint}/{vn(N)[:-3]}" in " ".join(p.text for p in doc.paragraphs), "Tăng đồng thời")
    with ZipFile(BytesIO(data)) as z, ZipFile(BytesIO(build())) as regenerated:
        require(z.testzip() is None, "Gói Word")
        for i, (_, _, names, groups, values, *_) in figures().items():
            chart = fromstring(z.read(f"word/charts/chart{i}.xml"))
            sheet = load_workbook(BytesIO(z.read(f"word/embeddings/chart{i}.xlsx"))).active
            series = chart.findall(".//{*}ser")
            require(sheet.title=="Data" and len(series)==len(groups), "Số chuỗi")
            require(sheet.cell(len(names)+5,1).value==NOTICE,"Ghi chú biểu đồ")
            for j,ser in enumerate(series):
                def cache(attr):
                    return [el.text for el in ser.findall(f"./{{*}}{attr}//{{*}}pt/{{*}}v")]
                require(cache("tx")==[groups[j]]==[sheet.cell(1,j+2).value], "Nhãn")
                require(cache("cat")==names==[sheet.cell(k+2,1).value for k in range(len(names))], "Nhóm")
                if i==1:
                    expect = [round(fmean(b[k]-a[k] for a,b in zip(rows[A],rows[B],strict=True)),6) for k in SCENES]
                else:
                    keys = ("aux_union","aux_correlated","aux_double_hot","aux_more_use","aux_lower_caps")
                    expect = [round(100*fmean(r[k] for r in rows[(A,B)[j]]),6) for k in keys]
                require(expect==values[j]==list(map(float,cache("val")))==[
                    sheet.cell(k+2,j+2).value for k in range(len(names))], f"Dữ liệu biểu đồ {i}")
        require(sorted(z.namelist())==sorted(regenerated.namelist()), "Thành phần tệp")
        for name in z.namelist():
            if name.startswith("word/") and name.endswith((".xml",".rels")):
                require(z.read(name)==regenerated.read(name), f"Khác bản dựng lại ở {name}")
    if pdf is not None:
        import pdfplumber
        with pdfplumber.open(pdf) as book:
            require(len(book.pages)==len(titles), "Số trang in")
            for i,(title,page) in enumerate(zip(titles,book.pages,strict=True),1):
                text = page.extract_text()
                require(text.startswith(NOTICE+"\n"+title) and text.endswith(f"Trang {i} / 10"), f"Trang {i}")
                if i in (4,7):
                    vals = figures()[1 if i==4 else 2][4]
                    labels = {v.replace(",",".") for v in text.split()}
                    for v in sum(vals,[]):
                        require(format(v,".0f" if i==4 else ".2f") in labels, f"Nhãn cột {v}")
                if i==1:
                    require(vn(fmean(U),True) in text and vn(fmean(tail_diff),True) in text,"Kết luận")
    print(NOTICE)
    print("OK", N, "cặp,", len(rows)*N, "dòng,", len(doc.tables), "bảng, 2 biểu đồ, 13 cột")
    print("PDF 10 trang" if pdf else "Không yêu cầu kiểm PDF")
    print(sha256(data).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--pdf", type=Path)
    check(OUT.read_bytes(), parser.parse_args().pdf)
