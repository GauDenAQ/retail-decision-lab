"""Read-only check of the management brief and its embedded spreadsheets. Stdlib only."""
from hashlib import sha256
from io import BytesIO
import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .content import REPO, SITE, charts, pages
from .evidence import HERE, ROOT, NOTICE, DATA, collect, hashes, need

MANIFEST = HERE/"manifest.json"
DOCX = HERE/"Portfolio_Review.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def manifest(blob):
    paths = [ROOT/"reports/dispatch/word/layout.py",ROOT/"quality/reserve_results/__init__.py"]
    paths += [HERE/name for name in ("build.py", "content.py", "evidence.py", "check.py")]
    m = dict(notice=NOTICE, document=DOCX.name, schema="portfolio-word/1",
             docx_sha256=sha256(blob).hexdigest(), content_lf=hashes(),
             generator_lf={path.relative_to(ROOT).as_posix():
                           sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                           for path in paths})
    return (json.dumps(m,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode("utf8")


def read_xml(src,name):
    return ET.fromstring(src.read(name))


def safe(src):
    files = src.namelist()
    need(len(files)==len(set(files)) and src.testzip() is None, "Toàn vẹn tệp Office")
    for p in files:
        if p.endswith((".xml",".rels")):
            data = src.read(p)
            need(not any(v in data.lower() for v in
                         [b"file://",b":\\users\\",b"full project op",b"vbaProject".lower(),
                          b"codex-file-citation",b"[object object]"]), p)
        if p=="docProps/core.xml":
            tags = [n.tag.partition("}")[2] for n in read_xml(src,p)]
            need(not {"creator","lastModifiedBy"} & set(tags),"Thuộc tính cá nhân")
        if p.endswith(".rels") and p!="word/_rels/document.xml.rels":
            need(all(x.get("TargetMode")!="External" for x in read_xml(src,p)),p)


def text(node):
    return "".join("\n" if child.tag==W+"br" else child.text or "" for child in node.iter()
                   if child.tag in (W+"br",W+"t"))


def actual(blob):
    safe(blob)
    rels = {r.get("Id"):r for r in read_xml(blob,"word/_rels/document.xml.rels")}
    root = read_xml(blob,"word/document.xml")
    need(len(root.findall(".//"+W+"sectPr"))==1 and text(read_xml(blob,"word/header1.xml"))==NOTICE,
         "Thông báo đầu trang")
    footer = read_xml(blob,"word/footer1.xml")
    need([t.get(W+"instr") for t in footer.iter(W+"fldSimple")]==["PAGE","NUMPAGES"],"Số trang")
    need(not root.findall(".//"+W+"vanish"),"Chữ ẩn")
    body, links = [],[]
    for node in root.find(W+"body"):
        if node.tag==W+"sectPr":
            continue
        if node.tag==W+"tbl":
            rows = node.findall(W+"tr")
            title = node.find(".//"+W+"tblCaption").get(W+"val")
            need(rows[0].find(".//"+W+"tblHeader") is not None, title)
            body.append(("table",title,[[text(x) for x in tr.findall(W+"tc")] for tr in rows]))
            continue
        need(node.tag==W+"p","Thành phần lạ")
        chart = node.find(".//"+C+"chart")
        if chart is not None:
            rel = rels[chart.get(R+"id")]
            need(rel.get("Type").endswith("/chart") and not text(node), "Đồ thị")
            body.append(("chart",rel.get("Target")))
            continue
        style = node.find(".//"+W+"pStyle")
        role = style.get(W+"val") if style is not None else ""
        need((role=="Heading1")==(node.find(".//"+W+"pageBreakBefore") is not None),"Đầu trang")
        body.append((role,text(node)))
        for link in node.iter(W+"hyperlink"):
            r = rels[link.get(R+"id")]
            url = r.get("Target")
            need(r.get("TargetMode")=="External" and r.get("Type").endswith("/hyperlink"),url)
            if url.startswith(SITE):
                need((ROOT/"docs"/url[len(SITE):]/"index.html").is_file(),url)
            else:
                need(url.startswith(REPO) and url[len(REPO):] in DATA.values(),url)
            links.append((text(link),url))
    need(len(links)==len([v for v in rels.values() if v.get("TargetMode")=="External"]), "Liên kết ngoài")
    return body,links


def expected(facts):
    body,links = [],[]
    for i,(title,blocks) in enumerate(pages(facts)):
        body.append(("Heading1" if i else "Title",title))
        for k,content in blocks:
            if k=="h":
                body.append(("Heading2",content))
            elif k=="chart":
                body.append(("chart",f"charts/chart{content[0]}.xml"))
            elif k=="table":
                title,heading,rows = content[:3]
                body.append(("table",title,[list(map(str,x)) for x in [heading,*rows]]))
            elif k in ("p","cap"):
                links.extend(v for v in content if type(v) is tuple)
                body.append(("", "".join(v[0] if type(v) is tuple else v for v in content)))
            else:
                raise ValueError(k)
    return body,links


def check_chart(src,index,spec):
    title,source,labels,groups,values,lo,hi,step,_ = spec
    name = f"chart{index}"
    xml = read_xml(src,f"word/charts/{name}.xml")
    rel = read_xml(src,f"word/charts/_rels/{name}.xml.rels")
    need(len(rel)==1 and rel[0].get("Target")==f"../embeddings/{name}.xlsx"
         and rel[0].get("Id")==xml.find(C+"externalData").get(R+"id")
         and rel[0].get("Type").endswith("/package"),name)
    series = list(xml.iter(C+"ser"))
    need(len(series)==len(groups)==len(values),name)
    for j,chunk in enumerate(series):
        col = "BCD"[j]
        code = (("tx",[groups[j]],f"Data!${col}$1"),
                ("cat",labels,"Data!$A$2:$A$4"),
                ("val",values[j],f"Data!${col}$2:${col}$4"))
        for key,expected_values,formula in code:
            tag = chunk.find(C+key)
            need(tag.find(".//"+C+"f").text==formula,f"{name} · {formula}")
            observed = [(pt.get("idx"),pt.find(C+"v").text) for pt in tag.iter(C+"pt")]
            need(observed==[(str(i),str(x)) for i,x in enumerate(expected_values)],name+" · "+key)
    axis = xml.find(".//"+C+"valAx")
    for tag,expected_value in (("max",hi),("min",lo),("majorUnit",step)):
        need(axis.find(".//"+C+tag).get("val")==str(expected_value),name+" · trục")
    with ZipFile(BytesIO(src.read(f"word/embeddings/{name}.xlsx"))) as wb:
        safe(wb)
        need(read_xml(wb,"xl/workbook.xml").find(".//"+X+"sheet").get("name")=="Data",name)
        cells = {}
        for cell in read_xml(wb,"xl/worksheets/sheet1.xml").iter(X+"c"):
            if not len(cell):
                need(cell.get("r") in {"A5","B5","C5","D5"}, "Ô trống ngoài dòng ngăn cách")
                continue
            need(cell.find(X+"f") is None and cell.get("r") not in cells,"Ô lập công thức hoặc trùng")
            if cell.get("t")=="inlineStr":
                cells[cell.get("r")] = cell.find(".//"+X+"t").text
            else:
                cells[cell.get("r")] = int(cell.find(X+"v").text)
        expect = {"A1":("Đối chứng","Đường cầu")[index-1],"A6":title,"A7":source,"A8":NOTICE}
        for k,category in enumerate(labels,2):
            expect[f"A{k}"] = category
        for group,seq,col in zip(groups,values,"BCD"):
            expect[col+"1"]=group
            for k,v in enumerate(seq,2):
                expect[col+str(k)]=v
        need(cells==expect,name+" · bảng tính")


def verify(blob,facts):
    with ZipFile(BytesIO(blob)) as src:
        body,links = actual(src)
        want,urls = expected(facts)
        need(len(body)==len(want),"Số khối nội dung")
        for index,(x,y) in enumerate(zip(body,want)):
            need(x==y,f"Khối nội dung {index} khác nguồn")
        need(links==urls,"Đích hoặc nhãn liên kết")
        need(sum(t[0]=="table" for t in body)==9 and sum(t[0]=="chart" for t in body)==2,
             "Số bảng và đồ thị")
        for k,spec in charts(facts).items():
            check_chart(src,k,spec)
    return dict(sections=len(pages(facts)),links=len(links),tables=9,charts=2)


def main():
    blob = DOCX.read_bytes()
    result = verify(blob,collect())
    need(MANIFEST.read_bytes().replace(b"\r\n",b"\n")==manifest(blob),"Dấu nguồn hoặc tệp DOCX")
    print(NOTICE)
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
