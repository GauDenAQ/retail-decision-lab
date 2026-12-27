"""Check the sequence and actual XML relationships of the 15-slide teaching brief."""
from __future__ import annotations

from .core import (A, RID, NOTICE, package, xml, txt, refs, one, require, equal, digest)

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def check_chart(z, slide, root, scores):
    chart = one(z, slide, "chart")
    equal([refs(z,slide,"chart")[e.attrib[RID]] for e in root.iter(C+"chart")], [chart], "Liên kết P08")
    x = xml(z, chart)
    series, = x.iter(C+"ser")
    bar, = x.iter(C+"barChart")
    require(series in list(bar) and bar.find(C+"barDir").get("val")=="col", "Loại biểu đồ")
    labels, = x.iter(C+"dLbls")
    require(labels.find(C+"showVal").get("val")=="1" and labels.find(C+"numFmt").get("formatCode")=="0"
            and labels.find(C+"numFmt").get("sourceLinked")=="0"
            and x.find(".//"+C+"dLbl") is None and x.find(".//"+A+"t") is None, "Nhãn biểu đồ P08")
    for setting in ("showPercent","showCatName","showSerName"):
        equal(labels.find(C+setting).get("val"),"0","Nhãn P08 "+setting)
    axis, = x.iter(C+"valAx")
    equal(axis.find(C+"numFmt").get("formatCode"),"0","Đơn vị trục P08")
    equal(axis.find(C+"majorUnit").get("val"),"1","Bước trục P08")
    for part, val in (("orientation", "minMax"), ("min", "0"), ("max", "4")):
        equal(axis.find("./{*}scaling/"+C+part).get("val"), val, "Trục P08 "+part)
    categories = ["Giữ X","Chia đôi, ghép đúng","Chia đôi, ghép sai"]
    pts = [str(scores[i]) for i in (0,3,5)]
    for name, cells, expected in (("tx","$B$1",["Điểm xếp hạng"]), ("cat","$A$2:$A$4",categories),
                                  ("val","$B$2:$B$4",pts)):
        child = series.find(C+name)
        ref, = list(child)
        typ = "num" if name == "val" else "str"
        equal(ref.tag, C+typ+"Ref", "Kiểu dữ liệu "+name)
        equal(ref.findtext(C+"f"), "'Chart Data'!"+cells, "Vùng dữ liệu "+name)
        cache = ref.find(C+typ+"Cache")
        equal(cache.find(C+"ptCount").get("val"), str(len(expected)), "Số nhãn "+name)
        if name=="val":
            equal(cache.findtext(C+"formatCode"),"0","Định dạng điểm P08")
        equal([(p.attrib["idx"],p.findtext(C+"v")) for p in cache.findall(C+"pt")],
              [(str(i),v) for i,v in enumerate(expected)], "Bộ nhớ biểu đồ "+name)
    embed = one(z,chart,"package")
    equal([refs(z,chart,"package")[v.attrib[RID]] for v in x.iter(C+"externalData")], [embed], "Gắn Excel")
    with package(z.read(embed)) as book:
        workbook = one(book, "", "officeDocument")
        sheet, = xml(book, workbook).iter(X+"sheet")
        equal(sheet.get("name"), "Chart Data", "Tên trang Excel")
        table = xml(book, refs(book, workbook, "worksheet")[sheet.attrib[RID]])
        shared = [txt(s,X) for s in xml(book,one(book,workbook,"sharedStrings")).iter(X+"si")]
    equal(shared, ["Điểm xếp hạng",*categories], "Bảng chuỗi Excel")
    require(table.find(".//"+X+"f") is None, "Công thức ngoài dự kiến trong Excel")
    out = {}
    for row in table.iter(X+"row"):
        for cell in row.findall(X+"c"):
            addr = cell.attrib["r"]
            require(addr not in out and addr[1:]==row.get("r"), "Trùng hoặc lệch ô "+addr)
            val = cell.findtext(X+"v")
            if cell.get("t")=="s":
                require(val is not None and val.isdigit() and int(val)<len(shared), "Ô chuỗi "+addr)
                val = shared[int(val)]
            if addr in ("B2","B3","B4"):
                equal(cell.get("t"), "n", "Kiểu số "+addr)
            out[addr] = val
    expected = {"A1":"Phương án", "B1":"Điểm xếp hạng", "B6":None,
                "A6":"Nguồn từ training/defense/answers.md, P08. Điểm bằng lãi bình quân trừ nửa mức lỗ đuôi.\n"+NOTICE}
    for j,(label,value) in enumerate(zip(categories,pts,strict=True),2):
        expected["A"+str(j)] = label
        expected["B"+str(j)] = value
    require(out == expected, "Dữ liệu Excel nhúng không khớp điểm, nhãn hoặc nguồn P08")


def read_deck(blob, scores):
    slides, tables, notes = {}, {}, {}
    with package(blob) as z:
        entry = one(z, "", "officeDocument")
        pres = xml(z,entry)
        rel = refs(z,entry,"slide")
        names = [rel[n.attrib[RID]] for n in pres.findall("./{*}sldIdLst/"+P+"sldId")]
        equal(names, [f"ppt/slides/slide{i}.xml" for i in range(1,16)], "Thứ tự trang chiếu")
        equal(len(rel), 15, "Quan hệ trang chiếu")
        for i, part in enumerate(names,1):
            s = xml(z,part)
            require(s.get("show","1")=="1", f"Trang ẩn {i}")
            note = one(z,part,"notesSlide")
            equal(note, f"ppt/notesSlides/notesSlide{i}.xml", f"Quan hệ ghi chú {i}")
            equal(one(z,note,"slide"),part,f"Đích ghi chú {i}")
            notes[i] = [txt(p,A) for p in xml(z,note).iter(A+"p") if txt(p,A)]
            equal(notes[i][0],"Notes", f"Ghi chú {i}")
            require("Sources" in notes[i],f"Nguồn ghi chú {i}")
            objects = []
            for sp in s.iter(P+"sp"):
                name = sp.find(".//"+P+"cNvPr").attrib["name"]
                paragraphs = [txt(p,A) for p in sp.iter(A+"p")]
                objects.append((name," ".join(paragraphs)))
            equal([v for k,v in objects if k=="Disclosure"], [NOTICE],f"Nhãn trang {i}")
            slides[i] = objects
            grid = list(s.iter(A+"tbl"))
            if grid:
                t, = grid
                tables[i] = [[txt(c,A) for c in r.findall(A+"tc")] for r in t.findall(A+"tr")]
            if i==5:
                check_chart(z,part,s,scores["P08"])
            else:
                require(not refs(z,part,"chart") and s.find(".//"+C+"chart") is None, f"Thừa biểu đồ {i}")
            # Reject extra text outside the selected shape and table paragraphs.
            equal(sum(len(txt(node,A)) for node in [*s.iter(P+"sp"),*s.iter(A+"tbl")]),
                  len(txt(s,A)), f"Đối tượng lạ {i}")
    equal(list(tables),[2,4,7,8,9,12,13,14],"Vị trí bảng")
    equal(sum(n.index("Sources")-1 for n in notes.values()),60,"Số ý thuyết trình")
    return slides,tables,notes


def pins(slides,tables,notes):
    return {i: (digest((objects,tables.get(i))),digest(notes[i])) for i,objects in slides.items()}


def check_deck(blob, cases, inputs, scores):
    from .pins import SLIDE_TEXT
    from .math_check import claims
    slides,tables,notes = read_deck(blob,scores)
    claims(slides,tables,notes,cases,inputs,scores)
    for i,(face,note) in pins(slides,tables,notes).items():
        equal(face,SLIDE_TEXT[i][0],f"Trang {i} có câu chữ hoặc bảng mới, cần thẩm định")
        equal(note,SLIDE_TEXT[i][1],f"Ghi chú trang {i} thay đổi, cần thẩm định")
