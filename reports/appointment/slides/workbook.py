"""Annotate the native workbook of each new chart. Check cells without opening links."""
import io
import json
import posixpath
import sys
import zipfile
from xml.etree import ElementTree as ET

X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
ET.register_namespace("x", X[1:-1])


def require(ok):
    if not ok:
        raise ValueError("Workbook or chart differs from declared source")


def annotate(blob, spec, label, mark):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(blob)) as z, zipfile.ZipFile(output, "w") as out:
        strings = ["".join(i.itertext()) for i in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        require(strings == [spec["name"], *spec["labels"]])
        for key in z.namelist():
            payload = z.read(key)
            if key == "xl/styles.xml":
                elem = ET.fromstring(payload)
                font = elem.find(X+"fonts/"+X+"font")
                require(len(font) == 0)
                ET.SubElement(font, X+"sz", val="11")
                ET.SubElement(font, X+"name", val="Arial")
                payload = ET.tostring(elem, encoding="utf-8", xml_declaration=True)
            if key == "xl/worksheets/sheet1.xml":
                elem = ET.fromstring(payload)
                cols = ET.Element(X+"cols")
                for idx, width in [("1","32"), ("2","68")]:
                    ET.SubElement(cols, X+"col", min=idx, max=idx, width=width, customWidth="1")
                elem.insert(0, cols)
                data = elem.find(X+"sheetData")
                require([int(r[1][0].text) for r in data[1:]] == spec["values"])
                def cell(ref, value):
                    c = ET.Element(X+"c", r=ref, t="inlineStr")
                    ET.SubElement(ET.SubElement(c, X+"is"), X+"t").text = value
                    return c
                data[0].insert(0,cell("A1", label))
                first = len(data) + 2
                for i, line in enumerate(["Nguồn dữ liệu", spec["source"], mark], first):
                    ET.SubElement(data, X+"row", r=str(i)).append(cell("A"+str(i),line))
                payload = ET.tostring(elem, encoding="utf-8", xml_declaration=True)
            out.writestr(key,payload,compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def run(draft, annotated, pages, mark):
    with open(pages, encoding="utf-8") as handle:
        plots = [c for p in json.load(handle) for c in p["charts"]]
    with zipfile.ZipFile(draft) as src, zipfile.ZipFile(annotated,"x") as out:
        parts = sorted(k for k in src.namelist() if "/charts/chart" in k and k.endswith(".xml"))
        require(len(plots) == len(parts) == 2)
        annotated_parts = {}
        for chart,plot,label in zip(parts, plots, ["Lịch được chọn","Cách chọn lịch"]):
            tree = ET.fromstring(src.read(chart))
            require([int(v.text) for v in tree.findall(".//"+C+"val//"+C+"pt/"+C+"v")] == plot["values"])
            require([v.text for v in tree.findall(".//"+C+"cat//"+C+"pt/"+C+"v")] == plot["labels"])
            folder,filename = posixpath.split(chart)
            rel = ET.fromstring(src.read(folder+"/_rels/"+filename+".rels"))
            book = posixpath.normpath(posixpath.join(folder,rel[0].attrib["Target"])).lstrip("/")
            annotated_parts[book] = annotate(src.read(book),plot,label,mark)
        for key in src.namelist():
            out.writestr(key,annotated_parts.get(key,src.read(key)),compress_type=zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    run(*sys.argv[1:])
