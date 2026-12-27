"""Negative tests on private in-memory copies only."""

from io import BytesIO
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

from reports.portfolio.word import check, evidence


def altered(blob, entries, old, new):
    out = BytesIO()
    with ZipFile(BytesIO(blob)) as src, ZipFile(out, "w") as dest:
        if entries[0] not in src.namelist():
            raise AssertionError(entries[0])
        for member in src.namelist():
            data = src.read(member)
            if member == entries[0]:
                if len(entries)>1:
                    data = altered(data,entries[1:],old,new)
                elif old in data:
                    data = data.replace(old,new,1)
                else:
                    raise AssertionError((old,member))
            dest.writestr(member,data)
    return out.getvalue()


class PrintedFacts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blob = check.DOCX.read_bytes()
        cls.facts = evidence.collect()

    def test_published(self):
        self.assertEqual(check.verify(self.blob,self.facts),
                         {"sections":8,"tables":9,"links":23,"charts":2})
        self.assertEqual(check.MANIFEST.read_bytes().replace(b"\r\n",b"\n"),check.manifest(self.blob))
        self.assertEqual(self.facts["portfolio"]["tally"],[[15,0,1],[11,2,3],[10,3,3]])

    def reject(self, entries, old, new, reason):
        changed = altered(self.blob,entries,old,new)
        with self.assertRaisesRegex(ValueError,reason):
            check.verify(changed,self.facts)

    def test_body_value(self):
        self.reject(["word/document.xml"],b"905.026",b"905.027","Khối nội dung")

    def test_header(self):
        self.reject(["word/header1.xml"],b"VietinBank",b"Bank","Thông báo đầu trang")

    def test_demo_link_redirected_to_another_valid_page(self):
        self.reject(["word/_rels/document.xml.rels"],b"/scale/",b"/refill/","Đích hoặc nhãn")

    def test_point(self):
        self.reject(["word/charts/chart1.xml"],b"<c:v>15</c:v>",b"<c:v>14</c:v>","chart1 · val")

    def test_cell_reference(self):
        self.reject(["word/charts/chart2.xml"],b"Data!$B$2:$B$4",b"Data!$B$2:$B$5","chart2")

    def test_embedded_spreadsheet(self):
        self.reject(["word/embeddings/chart1.xlsx","xl/worksheets/sheet1.xml"],
                    b"<v>15</v>",b"<v>14</v>","chart1 · bảng tính")


class Inputs(TestCase):
    def changed(self, reader, key, mutate, collect, reason):
        original = getattr(evidence,reader)
        def edited(name):
            obj = original(name)
            if name==key:
                mutate(obj)
            return obj
        with patch.object(evidence,reader,side_effect=edited):
            with self.assertRaisesRegex(ValueError,reason):
                collect()

    def test_duplicate_keys(self):
        with patch.object(evidence,"raw",return_value=b'{"k":1,"k":2}'):
            with self.assertRaisesRegex(ValueError,"Khóa JSON lặp"):
                evidence.get("core")

    def test_failed(self):
        self.changed("get","P13",lambda o:o.update(state="FAILED"),evidence.portfolio,"P13")

    def test_appointment_weight(self):
        self.changed("rows","appointments",lambda x:x[0].update(fee="14001"),evidence.shifts,"Luật R30")

    def test_appointment_accounting(self):
        self.changed("rows","appointments",lambda x:x[824*4].update(d_utility="102153"),
                     evidence.shifts,"Hiệu P07")

    def test_scale_uses_actual_charged_seconds(self):
        self.changed("rows","scale",lambda x:x[-1].update(seconds_charged="0"),
                     evidence.scale,"Thời gian")

    def test_confusing_bound_with_forecast(self):
        self.changed("rows","scale",lambda x:x[-1].update(lower_gain_vnd="930942"),
                     evidence.scale,"10m")

    def test_inventory_chain(self):
        def corrupt(obj):
            obj["cases"]["p180-w75-c1-s1"]["days"][12][1] += 1
        self.changed("get","atm",corrupt,evidence.refill,"Tồn, nạp, giao")

    def test_reserve_pair(self):
        def corrupt(data):
            next(r for r in data if r["method"]=="conditional")["seed"]="other"
        self.changed("rows","capital",corrupt,evidence.reserve,"Ghép cặp P04")


if __name__=="__main__":
    main()
