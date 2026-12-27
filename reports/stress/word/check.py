"""Read-only checks on the Word package, chart data and key calculations."""
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from math import comb
from statistics import mean
from zipfile import ZipFile

from docx import Document
from lxml import etree
from openpyxl import load_workbook

from .build import (A, B, C, LABELS, NOTICE, OUT, PRICES, SC, SHIFT, compose,
                    figures, num, require)

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def privacy(z):
    require(z.testzip() is None, "ZIP")
    for name in z.namelist():
        if not name.endswith((".xml",".rels")):
            continue
        raw = z.read(name)
        require(not any(x in raw.lower() for x in (b"file://", b":\\", b"/users/", b"/home/")),
                "Local path")
        root = etree.fromstring(raw)
        if name.endswith(".rels"):
            require(all(r.get("TargetMode")!="External" for r in root), "External relationship")
        if name=="docProps/core.xml":
            for field in ("creator","lastModifiedBy"):
                require(not root.findtext("{*}"+field), "Personal metadata")


def check_charts(doc):
    rels = etree.fromstring(doc.read("word/_rels/document.xml.rels"))
    refs = {r.get("Id"):r.get("Target") for r in rels}
    main = etree.fromstring(doc.read("word/document.xml"))
    charts = main.findall(".//{*}chart")
    require(len(charts)==3, "Count")
    total = 0
    for j,(title,source,labels,groups,values,*_) in figures().items():
        path = f"charts/chart{j}.xml"
        require(refs[charts[j-1].get(RID)]==path, path)
        chart = etree.fromstring(doc.read("word/"+path))
        rel = etree.fromstring(doc.read(f"word/charts/_rels/chart{j}.xml.rels"))
        require(len(rel)==1 and rel[0].get("Id")==chart.find("{*}externalData").get(RID)
                and rel[0].get("Target")==f"../embeddings/chart{j}.xlsx", "Workbook link")
        package = doc.read(f"word/embeddings/chart{j}.xlsx")
        with ZipFile(BytesIO(package)) as workbook:
            privacy(workbook)
        wb = load_workbook(BytesIO(package))
        sheet = wb["Data"]
        n = len(labels)
        require([sheet.cell(i,1).value for i in (1,n+3,n+4,n+5)]==
                [LABELS[j],title,source,NOTICE], "Sheet heading, source or notice")
        require(sheet["B1"].value==groups[0], "Series label")
        require([node.text for node in chart.findall(".//{*}f")]==
                ["Data!$B$1", "Data!$A$2:$A$"+str(n+1), "Data!$B$2:$B$"+str(n+1)], "Data range")
        categories = [x.text for x in chart.findall(".//{*}cat//{*}pt/{*}v")]
        points = [float(x.text) for x in chart.findall(".//{*}val//{*}pt/{*}v")]
        require(categories==labels and points==values[0], "Cache")
        for i,label in enumerate(labels,2):
            require(sheet.cell(i,1).value==label and
                    abs(sheet.cell(i,2).value-points[i-2])<1e-8,"Sheet vs cache")
            total += 1
        sheet["B2"] = 314159
        tmp = BytesIO()
        wb.save(tmp)
        require(load_workbook(tmp)["Data"]["B2"].value==314159,"Edit round trip")
    require(total==24,"Chart points")


def facts(text):
    q = [x["reduction_k"] for x in A["pairs"]]
    f = [x["effect_k"] for x in B["pairs"] if x["scene"]=="base"]
    s = [x["extra_cost_k"] for x in C["pairs"] if x["scene"]=="shift"]
    for vector,count,expected in ((q,12,971.49),(f,30,2416.15),(s,150,1320.67)):
        require(len(vector)==count and round(mean(vector),2)==expected and num(expected) in text,
                "Primary")
    rows = [r for r in B["posthoc_base"] if r["grid"]=="full"]
    # Reprice unrounded pairs with decimal arithmetic, independently of the display.
    raw = [Decimal(str(x["dated_k"]))-Decimal(str(x["bucket_k"])) for x in rows]
    days = [Decimal(str(x["dated_k_days"]))-Decimal(str(x["bucket_k_days"])) for x in rows]
    require(len(rows)==len({x["seed"] for x in rows})==30,"Full sample")
    crossing = mean(raw)*3650000/mean(days)
    require(abs(crossing-Decimal("237.144499277"))<Decimal("0.000000001"),"Fee crossing")
    for fee,expected in (("237.14","0.051599"),("237.15","-0.063084")):
        delta = mean(x-Decimal(fee)*y/3650000 for x,y in zip(raw,days))
        require(round(delta,6)==Decimal(expected) and num(float(delta),3,True) in text,"Fee boundary")
    require("hòa nhau theo trung bình mẫu" not in text and
            "xấp xỉ 237,14" in text and "xấp xỉ 157,67–355,01" in text,"Fee wording")
    pair = {(x["seed"],x["method"]):x for x in C["rows"] if x["scene"]=="shift"}
    seeds = {i for i,m in pair}
    def operating(i,m):
        row = pair[i,m]
        return 25*row["trips"] + row["idle_bundle_days"] + 12*row["shortage_bundles"] + row["revision_k"]
    require(len(seeds)==150 and len(pair)==1350,"Shift sample")
    eligible = [m for m in SHIFT if sum(pair[i,m]["served_bundles"]*100>=
                                          98*pair[i,m]["demand_bundles"] for i in seeds)>=146]
    require(len(eligible)==7 and "simple" not in eligible and
            min(eligible,key=lambda m:sum(operating(i,m) for i in seeds))=="premium","Shift choice")
    pre = [operating(i,"premium")-operating(i,"simple") for i in sorted(seeds)]
    extra = [12*(pair[i,"premium"]["terminal_shortfall_bundles"]-
                 pair[i,"simple"]["terminal_shortfall_bundles"]) for i in sorted(seeds)]
    require(min(pre)>0 and round(mean(pre),2)==1320.67 and mean(extra)==-149.76
            and round(mean(pre)+mean(extra),2)==1170.91,"Cost direction")
    for wording in ("premium trừ simple","thấp hơn 149,76","chi thêm còn 1.170,91",
                    "Trong 7 lịch đủ bằng chứng","chi phí chính bình quân thấp nhất trên mẫu"):
        require(wording in text,wording)
    for i,b in enumerate(PRICES):
        effects = [r["dated_k"]-r["bucket_k"]-
                   b*(r["dated_k_days"]-r["bucket_k_days"])/3650000 for r in rows]
        require(abs(mean(effects)-figures()[2][4][0][i])<1e-6,"Repricing")
        if b==250:
            require(num(effects[0]) in text and num(mean(effects)) in text,"Case 4501")
    require(SHIFT["premium"]["met"]==150 and SHIFT["simple"]["met"]==111
            and SC["base"]["eligible_count"]==SC["reversal"]["eligible_count"]==0,"Service")
    for k in (4,5):
        p = sum(comb(150,i)*9**(150-i) for i in range(k+1))/10**150
        require((p<=.05/27)==(k==4) and num(p,6) in text,"Binomial cut")
    require(Fraction("0.9904601") <= Fraction(SHIFT["premium"]["through"]) <
            Fraction("0.9904602"),"Exact threshold")
    for phrase in ("−322,09", "−803,46", "−769,99", "3.383,01", "237,14", "1.301,69",
                   "1765/1782", "quality.stress_release check", "không dùng để định giá"):
        require(phrase in text, phrase)


def verify():
    data = OUT.read_bytes()
    with ZipFile(BytesIO(data)) as z:
        privacy(z)
        check_charts(z)
        require(etree.fromstring(z.read("docProps/app.xml")).findtext("{*}Pages")=="8","Page count")
        require(b'="PAGE"' in z.read("word/footer1.xml") and b'="NUMPAGES"' in z.read("word/footer1.xml"),
                "Page fields")
        with ZipFile(BytesIO(compose())) as expected:
            for name in ("word/document.xml","word/header1.xml","word/footer1.xml"):
                require(z.read(name)==expected.read(name),"Rebuild "+name)
    doc = Document(BytesIO(data))
    require(doc.sections[0].header.paragraphs[0].text==NOTICE,"Notice")
    require(len(doc.tables)==10 and sum(p.style.name=="Heading 1" for p in doc.paragraphs)==7,
            "Document structure")
    facts("\n".join(p.text for p in doc.paragraphs)+"\n"+"\n".join(
        c.text for t in doc.tables for row in t.rows for c in row.cells))
    print(NOTICE)
    print("Checked 10 tables, 3 charts, 24 cached points and 3 embedded sheets.")
    print(sha256(data).hexdigest())


if __name__=="__main__":
    verify()
