from io import BytesIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from .verify import BASE, WORD, SLIDES, verify


def replaced(data, path, old, new):
    output = BytesIO()
    folder, _, child = path.partition("|")
    with ZipFile(BytesIO(data)) as src, ZipFile(output,"w") as dst:
        assert folder in src.namelist()
        for member in src.namelist():
            raw = src.read(member)
            if member == folder:
                if child:
                    raw = replaced(raw, child, old, new)
                else:
                    assert old in raw
                    raw = raw.replace(old, new)
            dst.writestr(member,raw)
    return output.getvalue()


class OfficeReadback(unittest.TestCase):
    def test_release(self):
        self.assertEqual(verify()["numeric_cells"],123)

    def check_change(self, target, member, old, new, reason):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in (WORD,SLIDES,"evidence/summary.json","evidence/scores.csv","word/checks.json"):
                (root/name).parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(BASE/name, root/name)
            altered = replaced((root/target).read_bytes(),member,old,new)
            (root/target).write_bytes(altered)
            with self.assertRaisesRegex(ValueError,reason):
                verify(root)

    def test_table(self):
        self.check_change(WORD,"word/document.xml",b"900,76",b"900,78","900,78")

    def test_slides(self):
        self.check_change(SLIDES,"ppt/slides/slide9.xml",b"900,76",b"800,76","800,76")

    def test_word_excel(self):
        self.check_change(WORD,"word/embeddings/chart1.xlsx|xl/worksheets/sheet1.xml",
                          b"117.357668",b"117.357688","chart1.xlsx")

    def test_chart_values(self):
        self.check_change(SLIDES,"ppt/slides/charts/chart2.xml",b"853.07",b"854.07","chart2.xml")

    def test_workbook(self):
        self.check_change(SLIDES,"ppt/slides/charts/embeddings/package.xlsx|xl/worksheets/sheet1.xml",
                          b"52.82",b"51.82","package.xlsx")

    def test_disclaimer(self):
        self.check_change(SLIDES,"ppt/slides/slide1.xml",b"VietinBank",b"Bank","notice")
