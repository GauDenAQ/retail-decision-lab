"""Corrupt only in-memory package copies. No dependencies outside the standard library."""
from contextlib import redirect_stdout, redirect_stderr
from io import BytesIO, StringIO
from unittest import TestCase, mock
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from . import __main__ as cli
from .core import W, data, WORD, DECK, word
from .math_check import cost
from .slides import check_deck


def patch(blob, part, change):
    out = BytesIO()
    with ZipFile(BytesIO(blob)) as source, ZipFile(out, "w", ZIP_DEFLATED) as dest:
        for name in source.namelist():
            raw = source.read(name)
            dest.writestr(name, change(raw) if name==part else raw)
        if part not in source.namelist():
            raise AssertionError(part)
    return out.getvalue()


def swap(blob, part, old, new):
    def mutate(raw):
        if old.encode() not in raw:
            raise AssertionError((part,old))
        return raw.replace(old.encode(), new.encode(),1)
    return patch(blob,part,mutate)


def table_edit(blob, label, i, j, value):
    def mutate(raw):
        root = ET.fromstring(raw)
        table, = [x for x in root.iter(W+"tbl")
                  if x.find("./{*}tblPr/{*}tblCaption").get(W+"val")==label]
        cell = table.findall(W+"tr")[i].findall(W+"tc")[j]
        p = cell.find(W+"p")
        p.clear()
        ET.SubElement(ET.SubElement(p,W+"r"),W+"t").text = value
        return ET.tostring(root,encoding="utf-8")
    return patch(blob,"word/document.xml",mutate)


class Claims(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = data()
        cls.doc, cls.deck = WORD.read_bytes(), DECK.read_bytes()
        cls.inputs, cls.scores = word(cls.doc,cls.cases)

    def reject(self, modified, diagnostic=None):
        with self.assertRaisesRegex(ValueError, diagnostic or ".+"):
            check_deck(modified,self.cases,self.inputs,self.scores)

    def test_official(self):
        check_deck(self.deck,self.cases,self.inputs,self.scores)
        self.assertEqual(sum(map(len,self.scores.values())),62)
        with redirect_stdout(StringIO()):
            self.assertEqual(cli.main(["--check"]),0)

    def test_cli_error_code(self):
        with mock.patch.object(cli,"DECK",mock.Mock(read_bytes=lambda: b"invalid")), \
             redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            self.assertEqual(cli.main(["--check"]),1)

    def test_wrong_web_data(self):
        fake = mock.Mock(read_bytes=lambda:b"const WORKBOOK = {};\n")
        with mock.patch("quality.practice_claims.core.publish.OUTPUT",fake):
            with self.assertRaisesRegex(ValueError,"Phiên bản"):
                data()

    def test_word_cases(self):
        for key,r,c,val in (
            ("QP05 data",1,5,"31"),("QP06 blanks",1,1,"15000"),("QP07 data",2,4,"0"),
            ("RP08 blanks",2,2,"triệu đồng"),("RP09 data",1,3,"4"),("RP10 data",1,2,"70"),
            ("AP11 results",2,1,"8"),("AP12 results",2,1,"0,0165"),("AP13 results",5,3,"Chốt"),
            ("QP14 data",3,1,"31"),("AP15 results",3,1,"2,2"),("AP16 results",3,2,"đồng"),
            ("Đường dẫn từng phiếu",6,3,"16"),("Thang tự đánh giá",1,2,"/ 30"),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                word(table_edit(self.doc,key,r,c,val),self.cases)

    def test_word_reveal_text_or_answer_leak(self):
        for before,after in [("Hệ thống đã làm mất mã","Hệ thống đã giữ mã"),
                             ("Giờ chốt","A lúc chốt = 0,15"),("Làm tròn 11/2","Làm tròn 12/2")]:
            with self.subTest(before=before),self.assertRaises(ValueError):
                word(swap(self.doc,"word/document.xml",before,after),self.cases)

    def test_slide_changes(self):
        cases = [
            (1,"Bốn tình huống","Ba tình huống"),
            (2,"Trang 11–12","Trang 11–13"),
            (3,"3 phút tiếp","4 phút tiếp"),
            (4,">8%<",">9%<"),
            (5,"5 triệu đồng","5 nghìn đồng"),
            (6,"sau 12 phút","sau 11 phút"),
            (7,"355 + 6 = 361","355 + 6 = 360"),
            (8,">78%<",">77%<"),
            (9,"74 − 70 − 6 = −2","74 − 70 − 6 = 2"),
            (9,"N chọn B ngày 1","N chọn A ngày 1"),
            (9,">40%<",">41%<"),
            (10,"1/1875","1/1876"),
            (10,"thêm của N","thêm của M"),
            (11,"phạt 5 nghìn","phạt 6 nghìn"),
            (12,"7 + 5 × (1 + 3) = 27","7 + 5 × (3 + 1) = 27"),
            (12,"4 bó ở D1","3 bó ở D1"),
            (13,"phút 350","phút 351"),
            (14,"10 / 15","15 / 15"),
            (15,"--reveal","--answer"),
            (15,"chưa được VietinBank","đã được VietinBank")]
        for i,a,b in cases:
            with self.subTest(i=i,a=a):
                self.reject(swap(self.deck,f"ppt/slides/slide{i}.xml",a,b))

    def test_notes(self):
        for i,a,b in [(5,"tăng từ 4 lên 8","tăng từ 8 lên 4"), (7,"mốc giả định","mốc thật"),
                      (9,"N trừ M","M trừ N"),(10,"12.763/60.000","12.764/60.000"),
                      (12,"32 nghìn","33 nghìn"),(14,"được 5 điểm","được 10 điểm")]:
            with self.subTest(i=i):
                self.reject(swap(self.deck,f"ppt/notesSlides/notesSlide{i}.xml",a,b))

    def test_chart_data_and_labels(self):
        for a,b in [("Chia đôi, ghép đúng","Chia đôi, ghép sai"),("<c:v>2<","<c:v>3<"),
                    ("$B$2:$B$4","$B$3:$B$5"),('showVal val="1"','showVal val="0"'),
                    ('max val="4"','max val="2"'),('idx="1"','idx="2"')]:
            with self.subTest(a=a):
                self.reject(swap(self.deck,"ppt/slides/charts/chart1.xml",a,b))

    def test_chart_book_only(self):
        sheet = "xl/worksheets/sheet1.xml"
        for name,a,b in [(sheet,"<x:v>3<","<x:v>2<"),(sheet,'r="B3"','r="B2"'),
                         (sheet,'t="n"','t="str"'),(sheet,'<x:v>2<','<x:f>1+4</x:f><x:v>2<'),
                         ("xl/sharedStrings.xml","Giữ X","Giữ Y")]:
            with self.subTest(a=a):
                self.reject(patch(self.deck,"ppt/slides/charts/embeddings/package.xlsx",
                                  lambda book:swap(book,name,a,b)))

    def test_relation_retarget(self):
        for name,a,b in [("ppt/slides/_rels/slide9.xml.rels","notesSlide9.xml","notesSlide8.xml"),
                         ("ppt/_rels/presentation.xml.rels","slide7.xml","slide6.xml"),
                         ("ppt/slides/charts/_rels/chart1.xml.rels","package.xlsx","absent.xlsx")]:
            with self.subTest(name=name):
                self.reject(swap(self.deck,name,a,b))

    def test_p13_empty_visit(self):
        for day in (0,1):
            self.assertEqual(cost((day,0),[0,0],7),(22,0,3))
        self.assertEqual(cost(None,[0,0],7),(15,0,3))
        self.assertEqual(cost((1,3),[0,0],9),(15,0,0))
        self.assertEqual(cost((1,3),[0,4],7),(27,1,3))
