"""Check the Word PDF against the DOCX and sources, optionally rendering QA images."""

import argparse
from hashlib import sha256
import json
from statistics import median

import pdfplumber

from . import check
from .content import charts, pages
from .evidence import HERE, NOTICE, collect, need

OUT = HERE / ".qa"


def compact(value):
    return "".join(str(value).split())


def columns(matrix):
    # Word may emit separate rectangles for each text line inside a cell.
    cols = ["".join(compact(cell) for cell in col if cell is not None)
            for col in zip(*matrix, strict=True)]
    return [c for c in cols if c]


def check_plot(page, spec):
    _, _, labels, groups, data, lo, hi, step, _ = spec
    words = page.extract_words()
    numbers = [(w["x0"],w["top"],int(w["text"])) for w in words if w["text"].isdecimal()]
    # Both native charts share the same 1-inch margin. Derive the chart's
    # vertical limits from the visible tick labels, not the page number.
    ticks = sorted((y,v) for x,y,v in numbers if 72 <= x < 95 and v in range(lo,hi+1,step))
    size = (hi-lo)//step+1
    want = list(range(hi,lo-1,-step))
    matches = [ticks[i:i+size] for i in range(len(ticks)-size+1)
               if [v for _,v in ticks[i:i+size]]==want]
    need(len(matches)==1,"Trục dọc biểu đồ")
    y_high, y_zero = matches[0][0][0], matches[0][-1][0]
    points = sorted((x,y,v) for x,y,v in numbers if 105<x<537 and y_high-14<y<=y_zero)
    need([v for x,y,v in points]==[n for group in zip(*data,strict=True) for n in group],
         "Số trên cột biểu đồ")
    pads = [y_zero - (y_zero-y_high)*(v-lo)/(hi-lo) - y for x,y,v in points]
    need(max(abs(v-median(pads)) for v in pads)<2,"Độ cao cột không khớp nhãn")
    text = compact(page.extract_text())
    need(all(compact(t) in text for t in [*labels,*groups]),"Tên cột hoặc chú giải")
    return len(points)


def proof(png=False):
    docx = check.DOCX.read_bytes()
    need(sha256(docx).hexdigest()==(OUT/"final.sha256").read_text(encoding="ascii"),
         "Bản Word đã thay đổi. Cần xuất lại PDF")
    facts = collect()
    expected = check.verify(docx,facts)
    need(check.manifest(docx)==check.MANIFEST.read_bytes().replace(b"\r\n",b"\n"),
         "Dấu đối chiếu")
    path = OUT/"final.pdf"
    specs = pages(facts)
    tables = links = points = 0
    with pdfplumber.open(path) as pdf:
        need(len(pdf.pages)==len(specs)==8,"Số trang in")
        for n,(paper,(title,blocks)) in enumerate(zip(pdf.pages,specs,strict=True),1):
            lines = compact(paper.extract_text())
            need(compact(title) in lines and lines.count(compact(NOTICE))==1
                 and lines.endswith(compact(f"Trang {n} / 8")),f"Tiêu đề và số trang {n}")
            found = [columns(tab) for tab in paper.extract_tables()]
            urls = []
            for k,value in blocks:
                if k=="table":
                    target = columns([value[1],*value[2]])
                    need(target in found,f"Trang {n} · {value[0]}")
                    found.remove(target)
                    tables += 1
                elif k=="chart":
                    points += check_plot(paper,charts(facts)[value[0]])
                elif k=="h":
                    need(compact(value) in lines,f"Trang {n} · {value}")
                elif k in ("p","cap"):
                    urls.extend(t[1] for t in value if type(t) is tuple)
                    txt = "".join(t[0] if type(t) is tuple else t for t in value)
                    need(compact(txt) in lines,f"Trang {n} · {txt[:32]}")
                else:
                    raise ValueError(k)
            need(sorted(urls)==sorted(h["uri"] for h in paper.hyperlinks),f"Liên kết trang {n}")
            links += len(urls)
    need((tables,links,points)==(expected["tables"],expected["links"],15),"Tổng mục kiểm bản in")
    if png:
        import pypdfium2 as pdfium
        with pdfium.PdfDocument(path) as pdf:
            for i in range(len(pdf)):
                pdf[i].render(scale=1.5).to_pil().save(OUT/f"final-{i+1}.png",format="PNG")
    return dict(pages=len(specs), tables=tables, links=links, printed_values=points)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--png",action="store_true",help="Create or replace local QA images")
    print(NOTICE)
    print(json.dumps(proof(parser.parse_args().png)))
