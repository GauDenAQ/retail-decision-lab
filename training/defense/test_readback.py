"""Read the actual practice page data without importing the publisher or its oracle.

Independent hand derivations. Changing a teaching case requires re-reading the
visible terms, not copying answers from the workbook to update the test.
"""
from fractions import Fraction as F
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest


class Display(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.cells, self.text = [], []
        self.cell = None
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.cell = []

    def handle_data(self, text):
        self.text.append(text)
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if tag == "td":
            self.cells.append("".join(self.cell))
            self.cell = None

    def visible(self):
        return " ".join(" ".join(self.text).split())


# Row-major snapshots transcribed from the displayed case tables, excluding headings.
ROWS = {
    "P05": "A 48 24 20 70 30 B 2 0 30 55 100",
    "P06": "A 1000000 199 B 2000399 200 C 0 0",
    "P07": "X 20 100 0 0 Y 20 98 1 8",
    "P08": "S1 0 8 S2 0 8 S3 8 0 S4 8 0",
    "P09": "A 0 330 11 360",
    "P10": "A 70 78 70 80 84 80 B 30 36 31 40 50 41",
    "P11": "A 2 40 B 2 38",
    "P12": "G 2 40 8 1 4 119",
    "P13": "D0 0 D1 0",
    "P14": "A 0 1 B 10 1 C 30 1 D 110 0",
    "P15": "T1 -4 4 T2 -4 4 T3 4 -4 T4 4 -4",
    "P16": "A1 4 3 1 9 A2 4 1 3 9 B1 4 1 3 6",
}
OPENED = {"P09": "B 1 350 5 360", "P10": "A 70 74 70 B 30 40 31", "P13": "D0 0 D1 4"}
K, M, POINT = "nghìn đồng", "triệu đồng", "điểm"
PROB = "xác suất (0–1)"
UNITS = {
    "P05": ["mức tăng (0–1)", "lượt kỳ vọng", "lượt kỳ vọng", "tỷ lệ (0–1)", "lượt kỳ vọng"],
    "P06": ["đồng"] * 4 + ["đồng/thẻ"],
    "P07": [K] * 5,
    "P08": [POINT, M, M, POINT, M, POINT],
    "P09": ["mốc phút", "phút", "mốc phút", "hồ sơ", "hồ sơ"],
    "P10": [K, K, "điểm Brier", "điểm Brier", K, K, K],
    "P11": [K, "nghìn đồng/đơn vị", K, K],
    "P12": ["ngày", PROB, K, K, PROB],
    "P13": ["chỉ số ngày", "bó", K, "chuyến", "bó", "bó", K, K],
    "P14": ["người", "người", "chỗ", "m"],
    "P15": [K, K, POINT],
    "P16": [M] * 5,
}


def hand_answers():
    uplift_a = F(70-20, 100)
    a, b = F(30, 100) * uplift_a, F(55-30, 100)
    group_total = (1_000_000-199 + 2_000_399-200) // 200
    # Conditional chance of the second round is 1 minus both first-round tails.
    tail = F(1, 20 * 3 * 2)
    again = 1 - 2 * tail
    # Brier at the true probability is the expected variance of six binary labels.
    truths = (70, 74, 70, 30, 40, 31)
    floor = sum(F(p*(100-p), 10000) for p in truths) / 6
    assert floor == F(12763, 60000)
    # Sum over success and failure rather than squaring the calibration error.
    def excess(forecast):
        total = sum(p*(100-q)**2 + (100-p)*q**2 for p, q in zip(truths, forecast, strict=True))
        return F(total, 6*100**3) - floor
    # Net profits for the two maximal calendars, then the new resource envelope.
    a_first = 9*4 + 6*3 - 12
    b_first = 6*5 + 9*3 - 12
    new = 4*(9+6) - 12
    return {
        "P05": [uplift_a, a, b, b/uplift_a, b-a],
        "P06": [group_total, (2_000_399-200)//200, 3*15000, 3*15000-30000, 30000//3],
        "P07": [100 + F(17*90, 20), 100, 100-40, 100+90-80, 90-80],
        "P08": [10-4-8//2, 10-4-1, 4, 5-4//2, 8, 5-8//2],
        "P09": [330+11+12, (11+1)//2, max(350+5, 353)+6, 1, 1+int(350+4+6 <= 360)],
        "P10": [78-70-6, 50-40-6, excess((70,78,70,30,36,31)), excess((80,84,80,40,50,41)),
                74-70-6, 40-30-6, (40-30)-(74-70)],
        "P11": [40-2*15, (38-30)//2, 3*4+(10-8), 38-2*15],
        "P12": [40//8, tail*(1+again), (40+4*5)*(1+again), 2*(40+4*5), again],
        "P13": [1, 3, 7+2*3, int(9+2*3 < 3*5), 4-3, 3, 7+5*(1+3), 5*(4+3)],
        "P14": [(3+1)//2, 1, 1+2, (70-30)+(110-70)],
        "P15": [5-4, 5-4-4, -2-F(1,5)],
        "P16": [a_first, b_first, b_first-a_first, new, new-b_first],
    }


class Readback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[2] / "docs/practice/exercises.js"
        data = path.read_text(encoding="utf-8").removeprefix("const WORKBOOK = ").removesuffix(";\n")
        cls.cases = json.loads(data)["problems"]

    def test_inputs_units_and_62_exact_values(self):
        expected = hand_answers()
        self.assertEqual(set(self.cases), set(expected))
        self.assertEqual(sum(len(row) for row in expected.values()), 62)
        for code, p in self.cases.items():
            with self.subTest(case=code):
                self.assertEqual(Display(p["ask"]).cells, ROWS[code].split())
                self.assertEqual(Display(p["reveal"]).cells, OPENED.get(code, "").split())
                self.assertEqual([f["unit"] for f in p["fields"]], UNITS[code])
                actual = [F(f["answer"].replace(",", ".")) for f in p["fields"]]
                self.assertEqual(actual, expected[code])
                named = re.findall(r"<code>([^<]+? = [^<]+)</code>", p["answer"])
                self.assertCountEqual(named, [f["label"]+" = "+f["answer"] for f in p["fields"]])

    def test_post_lock_information_is_not_in_first_round(self):
        for code, boundary, markers in [
            ("P08", 4, ["mất mã cú sốc", "bảng ghép sai"]),
            ("P09", 0, ["350", "A cần sửa một lần", "tạm bỏ giới hạn cuối ca"]),
            ("P10", 2, ["M hỗ trợ A ngày 1", "N hỗ trợ B ngày 1", "74"]),
            ("P13", 4, ["nạp đầu ngày D1 đến 3 bó"]),
        ]:
            q = self.cases[code]
            self.assertEqual(q["lock"], boundary)
            first = q["title"] + q["decision"] + Display(q["ask"]).visible()
            for marker in markers:
                self.assertNotIn(marker, first)
                self.assertIn(marker, Display(q["reveal"]).visible())
        self.assertNotIn("thiếu một nghìn", self.cases["P12"]["title"])
        self.assertNotIn("14 nghìn", self.cases["P11"]["ask"])

    def test_post_lock_fixed_answers_and_private_reflections(self):
        for code, phrases in {
            "P08": ["danh mục chia đôi", "bất kể bạn đã chọn"],
            "P09": ["chỉ dùng những gì đã biết", "Khi B kết thúc", "không khởi động việc vượt ca"],
            "P10": ["trừ Brier kỳ vọng khi dự báo đúng", "lãi chấm N trừ lãi chấm M", "nhận xét riêng"],
            "P13": ["Lịch chuẩn", "theo nhu cầu vừa mở", "nhận xét riêng"],
        }.items():
            text = Display(self.cases[code]["reveal"]).visible()
            for phrase in phrases:
                self.assertIn(phrase, text)
        # A reader who chose differently should not replace the standard score.
        self.assertNotEqual(40-30-6, hand_answers()["P10"][4])
        self.assertNotEqual(7+5*(2+3), hand_answers()["P13"][6])
        self.assertIn("32 nghìn", self.cases["P13"]["answer"])
        self.assertIn("0,21325", self.cases["P10"]["answer"])
        self.assertIn("13363/60000", self.cases["P10"]["answer"])


if __name__ == "__main__":
    unittest.main()
