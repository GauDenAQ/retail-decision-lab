"""Exercise semantic failures without invoking the document digest check. No disk mutations."""
from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from .claims import WORD, PPT, verify_content
from .data import Facts, H, X

DOC = "word/document.xml"
CHART = "ppt/slides/charts/"
SHEET = "xl/worksheets/sheet1.xml"


def alter(blob,path,old,new):
    part,_,nested = path.partition("!")
    result = BytesIO()
    with ZipFile(BytesIO(blob)) as src, ZipFile(result,"w") as dest:
        if part not in src.namelist():
            raise AssertionError(part)
        for name in src.namelist():
            value = src.read(name)
            if name == part:
                if nested:
                    value = alter(value,nested,old,new)
                else:
                    if old.encode() not in value:
                        raise AssertionError(old)
                    value = value.replace(old.encode(),new.encode(),1)
            dest.writestr(name,value)
    return result.getvalue()


class TestReadback(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = Facts()
        cls.doc,cls.ppt = WORD.read_bytes(),PPT.read_bytes()

    def reject(self,part,old,new,reason):
        slides = part.startswith("ppt/")
        changed = alter(self.ppt if slides else self.doc,part,old,new)
        with self.assertRaisesRegex(ValueError,reason):
            verify_content(changed,slides,self.a)

    def test_originals(self):
        total = [verify_content(self.doc,False,self.a),verify_content(self.ppt,True,self.a)]
        self.assertEqual([sum(x) for x in zip(*total)],[451,42])

    def test_word_cost_sign(self):
        self.reject(DOC,"+2.647,00","−2.647,00","Trang 1, bảng")

    def test_word_label(self):
        self.reject(DOC,"Thêm kỳ đạt","Bớt kỳ đạt","Trang 1, bảng")

    def test_word_machine_ratio(self):
        self.reject(DOC,"74,026%","74,260%","Word 1")

    def test_word_direction(self):
        self.reject(DOC,"Lấy lịch chính trừ lịch bỏ cả hai","Lấy lịch bỏ cả hai trừ lịch chính","Word 7")

    def test_word_claim(self):
        self.reject(DOC,"Chưa có xác nhận ngoài mẫu","Đã có xác nhận ngoài mẫu","Word 1")

    def test_word_notice(self):
        self.reject("word/header1.xml","chưa được","đã được","Đầu trang")

    def test_slide_row(self):
        self.reject("ppt/slides/slide8.xml","Chỉ định giá tồn","Chỉ cân hai hướng","Trang 8, bảng")

    def test_slide_unit(self):
        self.reject("ppt/slides/slide8.xml","nghìn đồng","triệu đồng","Trang 8, bảng")

    def test_slide_rounding(self):
        self.reject("ppt/slides/slide8.xml","55.518,78","55.518,79","Trang 8, bảng")

    def test_slide_competitor(self):
        self.reject("ppt/slides/slide10.xml","Chi phí lịch cũ","Chi phí lịch chính","Trang 10, bảng")

    def test_slide_cost_claim(self):
        self.reject("ppt/slides/slide10.xml","271,47","2.647,00","Slide 10")

    def test_slide_bound(self):
        self.reject("ppt/slides/slide12.xml","8 trong 9","9 trong 9","Slide 12")

    def test_notes_comparator(self):
        self.reject("ppt/notesSlides/notesSlide10.xml","joint-180-150","menu-72-150","Ghi chú 10")

    def test_notes_cost(self):
        self.reject("ppt/notesSlides/notesSlide10.xml","271,46875","271,48675","Ghi chú 10")

    def test_series(self):
        self.reject(CHART+"chart1.xml","Đã giao","Tồn cuối","Biểu đồ")

    def test_categories(self):
        self.reject(CHART+"chart2.xml","Bật tăng","Thấp kéo dài","Biểu đồ")

    def test_cache(self):
        self.reject("word/charts/chart1.xml","<c:v>14</c:v>","<c:v>41</c:v>","Biểu đồ")

    def test_formula(self):
        self.reject(CHART+"chart3.xml","$D$2:$D$4","$B$2:$B$4","Vùng Excel")

    def test_relationship(self):
        self.reject(CHART+"_rels/chart2.xml.rels","package2.xlsx","package3.xlsx","Sổ Excel")

    def test_word_excel(self):
        self.reject("word/embeddings/chart1.xlsx!"+SHEET,"<v>14</v>","<v>15</v>","Sổ Excel")

    def test_ppt_excel(self):
        self.reject(CHART+"embeddings/package3.xlsx!"+SHEET,"<x:v>26</x:v>","<x:v>25</x:v>","Sổ Excel")

    def test_ppt_shared_strings(self):
        self.reject(CHART+"embeddings/package3.xlsx!xl/sharedStrings.xml","Lịch chính","Lịch cũ","Sổ Excel")

    def test_hidden_values(self):
        self.reject(CHART+"chart2.xml",'<c:showVal val="1"','<c:showVal val="0"',"Nhãn cột")

    def test_unchanged_report_with_altered_cost(self):
        # The documents are unchanged. Only the comparison data moves by 1 per period.
        row = self.a.cards[H,X][0]
        saved = row["operating_k"]
        try:
            row["operating_k"] += 32
            with self.assertRaisesRegex(ValueError,"Trang 1, bảng"):
                verify_content(self.doc,False,self.a)
            with self.assertRaisesRegex(ValueError,"Trang 8, bảng"):
                verify_content(self.ppt,True,self.a)
        finally:
            row["operating_k"] = saved
