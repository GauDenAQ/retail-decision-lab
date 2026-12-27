"""Read the distributed Word and PowerPoint files without Office or build dependencies."""
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import re
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile


BASE = Path(__file__).resolve().parents[2] / "reports/reserve"
SLIDES = "slides/Reserve_Brief.pptx"
WORD = "word/Reserve_Review.docx"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PINS = {SLIDES: "3fcc402069a4a8d9aebf400bbda8e0186c26ac2a9b8165c7d6f476d8c89a6cee",
        WORD: "3e250a9f17abc97545010e080de204a883b609e477cae2009699c064099ede4a",
        "word/checks.json": "03ea03053cd32aebc07dad1aa189a69bc0d2d8cf40c2eab060c3380fbc9450a8",
        "evidence/summary.json": "8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f",
        "evidence/scores.csv": "0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af"}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def text(root):
    return "".join(t.text or "" for t in root.findall(".//{*}t"))


def rows(table):
    return [[text(c).strip() for c in row.findall("./{*}tc")] for row in table.findall("./{*}tr")]


def charts(z, expected, digits):
    """Check the cached series in order, then the workbook numeric cells by row."""
    names = sorted(n for n in z.namelist() if re.search(r"charts/chart\d+\.xml$", n))
    books = sorted(n for n in z.namelist() if n.endswith(".xlsx"))
    require(len(names) == len(books) == len(expected) == 2, "Chart inventory")
    for name, book, values in zip(names, books, expected, strict=True):
        series = fromstring(z.read(name)).findall(".//{*}ser")
        require(len(series) == len(values), name+" series")
        for line, wanted in zip(series, values, strict=True):
            actual = [float(pt.text) for pt in line.findall(".//{*}val//{*}v")]
            require(len(actual) == len(wanted) and
                    all(abs(x-y) < .5001*10**-digits for x,y in zip(actual,wanted)), name+" values")
        with ZipFile(BytesIO(z.read(book))) as sheet:
            cells = fromstring(sheet.read("xl/worksheets/sheet1.xml")).findall(".//{*}c")
            raw = {c.attrib["r"]: float(c.find("{*}v").text) for c in cells
                   if c.get("t","n") == "n" and c.find("{*}v") is not None}
            for j, seq in enumerate(values):
                for i, value in enumerate(seq):
                    ref = chr(66+j)+str(2+i)
                    require(ref in raw and abs(raw[ref]-value)<.5001*10**-digits, book+" "+ref)


def read_document(path, slides, expected):
    with ZipFile(path) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None, "Package")
        if slides:
            names = [f"ppt/slides/slide{i}.xml" for i in range(1,14)]
            require(set(names) == {n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", n)}, "Pages")
            for i in range(1,14):
                note = fromstring(z.read(f"ppt/notesSlides/notesSlide{i}.xml"))
                require(len(text(note)) > 150, f"Notes {i}")
        else:
            names = ["word/document.xml"]
            require(any(NOTICE in text(fromstring(z.read(f))) for f in z.namelist()
                        if re.fullmatch(r"word/header\d+.xml", f)), "Word notice")
        tables = []
        for name in names:
            page = fromstring(z.read(name))
            if slides:
                require(NOTICE in text(page), name+" notice")
            tables.extend(rows(t) for t in page.findall(".//{*}tbl"))
        require(len(tables) == (6 if slides else 14), "Table inventory")
        charts(z, expected, 2 if slides else 6)
        return [None] + tables


def verified(base, name):
    raw = (base/name).read_bytes()
    require(sha256(raw).hexdigest() == PINS[name], "Changed "+name)
    return raw


def verify(base=BASE):
    d = json.loads(verified(base,"evidence/summary.json"))
    checks = json.loads(verified(base,"word/checks.json"))
    paired, methods = d["paired"], d["methods"]
    pair = ("scalar","conditional")
    stress = ["aux_union","aux_correlated","aux_double_hot","aux_more_use","aux_lower_caps"]
    delta = [[paired[k]["mean"] for k in ("base","shift","reversal")]]
    frequency = [[100*methods[m][k] for k in stress] for m in pair]
    tail = [[methods[m]["aux_es95_k"] for m in pair]]
    w = read_document(base/WORD, False, [delta,frequency])
    s = read_document(base/SLIDES, True, [delta,tail])
    scores = csv.DictReader(verified(base,"evidence/scores.csv").decode("utf8").splitlines())
    rows_by_id = {(int(r["index"]), r["method"]):r for r in scores if r["method"] in pair}
    require(len(rows_by_id)==2000, "Paired rows")
    count = 0

    def check(cells, *values, digits=2):
        nonlocal count
        need_digits = [digits]*len(values) if type(digits) is int else digits
        for field, expected, places in zip(cells, values, need_digits, strict=True):
            require(field.count(",")==int(places>0) and
                    (not places or len(field.split(",")[-1].rstrip("%"))==places), "Precision "+field)
            x = float(field.rstrip("%").replace(".","").replace(",",".").replace("−","-"))
            require(isfinite(x) and abs(x-expected)<.5001*10**-places, field+" vs "+str(expected))
            count += 1

    def triple(key, pos=None, scale=1):
        a,b = [scale * float((methods[m] if pos is None else rows_by_id[pos,m])[key]) for m in pair]
        return a,b,b-a

    for i,k in enumerate(("score","reserve_pct","event","aux_es95_k"),1):
        check(w[1][i][1:], *triple(k,scale=1000 if k=="event" else 1), digits=0 if k=="event" else 2)
    for i,m in enumerate(pair,1):
        gate = d["gates"]["risk"]["arms"][m]
        x, p, u = gate["events"], gate["p"], gate["upper95"]
        check(w[4][i][1:], x,x/10,p,100*u, digits=[0,2,6,3])
        check(s[2][i][1:], x,x/10,100*u,p, digits=[0,2,2,6])
        require(s[1][3][i].split()[0] == str(d["fallback_counts"][m]), "Fallback")
    for i,k in enumerate(("avg_net_k","fee_k","avg_shortfall_k","score"),1):
        check(w[5][i][1:], *triple(k), digits=3 if i==3 else 2)
    events = Counter(tuple(int(rows_by_id[i,m]["event"]) for m in pair) for i in range(1,1001))
    for i,bits in enumerate(((0,0),(1,1),(0,1),(1,0)),1):
        check(w[6][i][2:], events[bits], digits=0)
    for i,k in enumerate(("score","aux_es95_k","reserve_pct"),1):
        check(w[7][i][1:], *triple(k,19))
    for i,pos in enumerate((19,757),1):
        check(s[3][i][:3], pos,triple("score",pos)[2],triple("aux_es95_k",pos)[2],digits=[0,2,2])
    for i,k in enumerate(["aux_union","aux_total",*(f"aux_region{j}" for j in range(4))],1):
        check(w[8][i][1:], *triple(k,scale=100),digits=3)
    for i,k in enumerate(("aux_shortfall_k","aux_es95_k"),1):
        check(w[9][i][1:], *triple(k),paired[k]["se"])
    for i,k in enumerate(("wide_score","penalty0","penalty2","weight0","weight50"),1):
        check(w[10][i][1:], paired[k]["mean"], paired[k]["se"])
    for i,k in enumerate(("proof","origin","strict"),1):
        require(checks[k]["report"]["tail_sha256"]==d["tail_sha256"],"Tail "+k)
        check(w[11][i][2:],checks[k]["elapsed_s"]/60,checks[k]["exit"],digits=[1,0])
    for i,idx in enumerate([0,2,1,3,4],1):
        check(s[4][i][1:], frequency[0][idx],frequency[1][idx])
    for i,alt in enumerate((10,8,9,10),1):
        for items in (w[12][i],s[6][i]):
            require([f.replace(" ","") for f in items[1:]]==["10/10",f"{alt}/10"],"Platform")
    finite = json.loads((BASE.parents[1]/"quality/reserve_finite/evidence.json").read_bytes())
    for i,x in enumerate((38,39),1):
        row = next(r for r in finite["examples"] if r["hypothetical_count"]==x)
        a,b = [float(row[k]["left_at_five_percent"]) for k in ("protocol_binomial","finite_hypergeometric")]
        check(w[13][i][:3],x,a,b,digits=[0,8,8])
        check(s[5][i][:3],x,100*a,100*b,digits=[0,6,6])
    for name in (SLIDES,WORD):
        verified(base,name)
    return dict(notice=NOTICE, tables=20, chart_caches=4, sheets=4, speaker_notes=13, numeric_cells=count)
