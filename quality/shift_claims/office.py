"""Read Office parts as data only. Follow each chart to its own embedded book."""

from io import BytesIO
from math import isclose
from posixpath import basename, dirname, join, normpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .data import NOTICE, require

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def text(x):
    return " ".join(x.replace("−", "-").replace("–", "-").replace("…", "...").split())


def inline(element):
    return text("".join(x.text or "" for x in element.findall(".//{*}t")))


def xml(pack, name):
    require(pack.namelist().count(name)==1, "missing or duplicate "+name)
    return ET.fromstring(pack.read(name))


def rels(pack, part):
    manifest = join(dirname(part), "_rels", basename(part)+".rels")
    root = xml(pack, manifest)
    require(len(root)==len({e.attrib["Id"] for e in root}), "duplicate relationship")
    return {e.attrib["Id"]:(e.attrib["Type"].split("/")[-1],
            normpath(join(dirname(part), e.attrib["Target"])).lstrip("/"))
            for e in root if e.attrib.get("TargetMode")!="External"}


def endpoint(pack, part, ref, kind):
    name, target = rels(pack, part)[ref.attrib[RID]]
    require(name==kind, f"unexpected {kind} in {part}")
    return target


def tables(root):
    return [[[inline(cell) for cell in row.findall("{*}tc")] for row in t.findall("{*}tr")]
            for t in root.findall(".//{*}tbl")]


def chart_list(pack, part, root):
    return [endpoint(pack,part,node,"chart") for node in root.findall(".//{*}chart")]


def word(pack):
    name = "word/document.xml"
    root = xml(pack,name)
    headers = [endpoint(pack,name,h,"header") for h in root.findall(".//{*}headerReference")]
    require(headers and all(NOTICE in inline(xml(pack,x)) for x in headers), "Word notice")
    body = root.find("{*}body")
    prose = " ".join(inline(p) for p in body.findall("{*}p"))
    return tables(root), text(prose), chart_list(pack,name,root)


def slides(pack):
    pres = "ppt/presentation.xml"
    listing = xml(pack,pres).find("{*}sldIdLst")
    result = {}
    for i, item in enumerate(listing,1):
        name = endpoint(pack,pres,item,"slide")
        slide = xml(pack,name)
        require(slide.get("show","1")!="0", "hidden slide")
        notes = [path for kind,path in rels(pack,name).values() if kind=="notesSlide"]
        require(len(notes)==1, f"notes {i}")
        notes_xml = xml(pack,notes[0])
        def parts(container):
            return text(" ".join(inline(p) for p in container.findall(".//{*}sp/{*}txBody/{*}p")))
        result[i] = (tables(slide), parts(slide), parts(notes_xml), chart_list(pack,name,slide))
    return result


def workbook(pack, name):
    root = xml(pack,name)
    book = endpoint(pack,name,root.find("{*}externalData"),"package")
    with ZipFile(BytesIO(pack.read(book))) as x:
        path = "xl/workbook.xml"
        sheets = xml(x,path).find("{*}sheets")
        require(len(sheets)==1,"unexpected worksheets")
        sheet = xml(x,endpoint(x,path,sheets[0],"worksheet"))
        strings = []
        if "xl/sharedStrings.xml" in x.namelist():
            strings = [inline(s) for s in xml(x,"xl/sharedStrings.xml")]
        cells = {}
        for cell in sheet.findall(".//{*}c"):
            address = cell.attrib["r"]
            require(address not in cells and cell.find("{*}f") is None,"ambiguous worksheet cell "+address)
            kind = cell.get("t","n")
            v = cell.findtext("{*}v")
            if kind=="s":
                value = strings[int(v)]
            elif kind=="inlineStr":
                value = inline(cell)
            elif kind=="n":
                value = float(v) if v else None
            else:
                require(kind=="str","unexpected cell type")
                value = text(v)
            cells[address] = value
    return book, sheets[0].attrib["name"], cells


def values_match(printed, expected, where):
    if isinstance(expected,str):
        require(isinstance(printed,str) and text(printed)==text(expected), where+f" expected {expected!r}")
    else:
        require(isinstance(printed,(int,float)) and isclose(printed,expected,rel_tol=0,abs_tol=1e-9),
                where+f" expected {expected!r}")


def series_values(series, field, expected, worksheet, address, where):
    parent = series.find("{*}"+field)
    formula = parent.findtext(".//{*}f")
    require(formula and formula.replace("$","").replace("'","")==worksheet+"!"+address,
            where+" formula "+str(formula))
    count = parent.find(".//{*}ptCount")
    points = parent.findall(".//{*}pt")
    require(count is not None and int(count.get("val"))==len(points)==len(expected), where+" count")
    for i,(point,value) in enumerate(zip(points,expected,strict=True)):
        require(int(point.attrib["idx"])==i, where+" order")
        actual = point.findtext("{*}v")
        values_match(actual if isinstance(value,str) else float(actual), value, where+" cache")


def chart(pack, name, matrix):
    """Compare independently computed rows to cache, formula, sheet and series order."""
    book, sheet, cells = workbook(pack,name)
    root = xml(pack,name)
    graph = root.find(".//{*}barChart")
    require(graph is not None and not root.findall(".//{*}dLbl/{*}tx"), name+" unexpected chart or label")
    require(any(NOTICE in str(value) for value in cells.values()), book+" missing notice")
    separate = name.startswith("ppt/")
    decimals = any(float(v)!=int(v) for row in matrix[1:] for v in row[1:])
    fmt = "0.0" if decimals else "0"
    labels = graph.findall(".//{*}dLbls/{*}numFmt")
    show = graph.findall(".//{*}dLbls/{*}showVal")
    require(show and all(x.get("val")=="1" for x in show),name+" hidden values")
    require(labels and all(x.get("formatCode")==fmt and x.get("sourceLinked")=="0" for x in labels),
            name+" chart precision")
    data = graph.findall("{*}ser")
    require(len(data)+1==len(matrix[0]),name+" series count")
    for j,series in enumerate(data,1):
        letter = chr(65+(2*j-1 if separate else j))
        category = chr(65+(2*j-2 if separate else 0))
        values = list(zip(*matrix,strict=True))
        require(int(series.find("{*}order").get("val"))==j-1,name+" order")
        series_values(series,"tx",values[j][:1],sheet,letter+"1",name+" series")
        series_values(series,"cat",values[0][1:],sheet,category+"2:"+category+str(len(matrix)),
                      name+" categories")
        series_values(series,"val",values[j][1:],sheet,letter+"2:"+letter+str(len(matrix)),name+" values")
    for i,row in enumerate(matrix,1):
        view = [v for val in row[1:] for v in (row[0],val)] if separate else row
        for j,value in enumerate(view):
            address = chr(65+j)+str(i)
            values_match(cells.get(address),value,book+" "+address)
    return book


def scope(pack, kind, charts, books):
    require(len(set(charts))==len(charts)==len(set(books))==len(books), kind+" chart/workbook identity")
    names = pack.namelist()
    require(sorted(charts)==sorted(name for name in names if re.fullmatch(
        kind+r"/(?:slides/)?charts/chart\d+\.xml",name)), kind+" orphaned chart")
    require(sorted(books)==sorted(name for name in names if name.startswith(kind+"/") and
            "/embeddings/" in name and name.endswith(".xlsx")), kind+" orphaned workbook")
