"""Office Open XML readback. Follow each relationship and both cached and editable series."""
from collections import defaultdict
from io import BytesIO
from posixpath import dirname, basename, join, normpath
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

from .data import need, NOTICE

RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def text(node):
    return "".join(t.text or "" for t in node.findall(".//{*}t")).strip()


def xml(z,name):
    return fromstring(z.read(name))


def rel(z,source,kind,element=None):
    path = join(dirname(source),"_rels",basename(source)+".rels")
    links = [r for r in xml(z,path) if r.get("Type").endswith("/"+kind)
             and (element is None or r.get("Id")==element.get(RID))]
    need(len(links)==1 and not links[0].get("TargetMode"), f"Liên kết {kind} tại {source}")
    return normpath(join(dirname(source),links[0].get("Target"))).lstrip("/")


def sheet(blob,slides):
    with ZipFile(BytesIO(blob)) as book:
        key = "xl/workbook.xml"
        sheets = xml(book,key).findall(".//{*}sheet")
        need(len(sheets)==1 and sheets[0].get("name")==("Chart Data" if slides else "Data"),"Tên trang tính")
        tree = xml(book,rel(book,key,"worksheet",sheets[0]))
        shared = [text(a) for a in xml(book,"xl/sharedStrings.xml")] if slides else []
        cells = {}
        for c in tree.findall(".//{*}c"):
            addr,kind = c.get("r"),c.get("t","n")
            need(addr not in cells and c.find("{*}f") is None,"Ô trùng hoặc công thức ngoài mẫu")
            v = c.findtext("{*}v")
            if kind=="s":
                need(0<=int(v)<len(shared),"Chỉ mục chuỗi")
                v = shared[int(v)]
            elif kind=="inlineStr":
                v = text(c)
            elif kind=="n" and v is not None:
                v = int(v)
            else:
                need(kind=="str" or v is None,"Kiểu ô")
            cells[addr] = v
        need(any(NOTICE in str(v) for v in cells.values()),"Nhãn sổ")
        return cells


def chart(z,part,slides,expected):
    axis,cats,names,values = expected
    tree = xml(z,part)
    ext = tree.findall(".//{*}externalData")
    need(len(ext)==1,"Sổ nhúng")
    book = rel(z,part,"package",ext[0])
    cells = sheet(z.read(book),slides)
    bar = tree.find(".//{*}barChart")
    need(bar is not None and bar.find("{*}grouping").get("val")=="clustered"
         and bar.find("{*}barDir").get("val")=="col" and len(bar.findall("{*}ser"))==2,"Kiểu biểu đồ")
    labels = bar.find("{*}dLbls")
    need(labels.find("{*}numFmt").get("formatCode")=="0" and labels.find("{*}showVal").get("val")=="1"
         and not tree.findall(".//{*}dLbl"),"Nhãn cột")
    scale = tree.find(".//{*}valAx/{*}scaling")
    need(scale.find("{*}min").get("val")=="0" and scale.find("{*}max").get("val")==
         ("18" if axis=="Ngày" else "36"),"Trục")
    prefix = "'Chart Data'!" if slides else "Data!"
    for j,ser in enumerate(bar.findall("{*}ser")):
        need(all(ser.find("{*}"+a).get("val")==str(j) for a in ("order","idx")),"Thứ tự chuỗi")
        x,y = (("A","B"),("C","D") if slides else ("A","C"))[j]
        need(cells[x+"1"]==axis,"Nhãn trục trong Excel")
        for tag,col,start,seq in (("tx",y,1,[names[j]]),("cat",x,2,cats),("val",y,2,values[j])):
            item = ser.find("{*}"+tag)
            address = f"${col}${start}" + (f":${col}${len(seq)+1}" if start==2 else "")
            need(item.findtext(".//{*}f")==prefix+address,f"Vùng Excel {part} {tag}")
            points = item.findall(".//{*}pt")
            need(len(points)==int(item.find(".//{*}ptCount").get("val"))==len(seq),"Độ dài chuỗi")
            for i,(pt,value) in enumerate(zip(points,seq)):
                addr = col+str(start+i)
                need(pt.get("idx")==str(i) and pt.findtext("{*}v")==str(value),f"Biểu đồ {part} {addr}")
                need(cells.get(addr)==value,f"Sổ Excel {book} {addr}")
    return book


def readback(blob,slides,charts):
    prose,notes = {},{}
    tables,links = defaultdict(list),defaultdict(list)
    with ZipFile(BytesIO(blob)) as z:
        need(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,"Gói Office")
        if slides:
            master = "ppt/presentation.xml"
            seq = [rel(z,master,"slide",e) for e in xml(z,master).findall(".//{*}sldId")]
            need(seq==[f"ppt/slides/slide{i}.xml" for i in range(1,15)],"Thứ tự slide")
            for i,path in enumerate(seq,1):
                root = xml(z,path)
                prose[i] = " ".join(text(e) for e in root.findall(".//{*}sp"))
                need(NOTICE in prose[i] and root.get("show","1")=="1",f"Phạm vi slide {i}")
                note = rel(z,path,"notesSlide")
                need(note==f"ppt/notesSlides/notesSlide{i}.xml","Ghép ghi chú")
                notes[i] = text(xml(z,note))
                need("Sources" in notes[i] and len(notes[i])>200,f"Ghi chú {i}")
                tables[i].extend(root.findall(".//{*}tbl"))
                links[i].extend(rel(z,path,"chart",e) for e in root.findall(".//{*}chart"))
        else:
            path = "word/document.xml"
            root = xml(z,path)
            head = root.find(".//{*}headerReference")
            need(head is not None and text(xml(z,rel(z,path,"header",head)))==NOTICE,"Đầu trang")
            i = 0
            for node in root.find("{*}body"):
                if node.tag.endswith("}tbl"):
                    tables[i].append(node)
                elif node.tag.endswith("}p"):
                    style=node.find("./{*}pPr/{*}pStyle")
                    if style is not None and next(iter(style.attrib.values())) in ("Heading1","Title"):
                        i += 1
                    prose[i] = prose.get(i,"")+" "+text(node)
                    links[i].extend(rel(z,path,"chart",e) for e in node.findall(".//{*}chart"))
            need(i==12,"Đề mục Word")
        linked = {i:items for i,items in links.items() if items}
        need(linked.keys()==charts.keys() and all(len(v)==1 for v in linked.values()),"Vị trí biểu đồ")
        books = {chart(z,linked[i][0],slides,spec) for i,spec in charts.items()}
        need(len(books)==len(charts) and books=={p for p in z.namelist() if p.endswith(".xlsx")},"Liên kết sổ")
        return prose,notes,{i:[[[text(c) for c in row.findall("{*}tc")] for row in t.findall("{*}tr")]
                              for t in group] for i,group in tables.items() if group}
