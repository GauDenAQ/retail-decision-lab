"""Offline publication checks. Run with python -B -S -m unittest training.defense.test_publish."""

from contextlib import redirect_stderr, redirect_stdout
from html.parser import HTMLParser
import io
import json
import re
import unittest
from unittest.mock import patch

from . import manual, publish


class Reader(HTMLParser):
    """Independently reject any tag or attribute outside the exercise allowlist."""

    def __init__(self):
        super().__init__()
        self.stack, self.parts, self.links, self.regions = [], [], [], 0

    def handle_starttag(self, tag, attrs):
        known = {"p", "code", "strong", "div", "table", "thead", "tr", "th",
                 "tbody", "td", "a"}
        if tag not in known or len(dict(attrs)) != len(attrs):
            raise AssertionError((tag, attrs))
        attrs = dict(attrs)
        if tag == "a":
            href = attrs.pop("href")
            if not re.fullmatch(
                r"https://github\.com/GauDenAQ/retail-decision-lab/blob/main/"
                r"(?:projects/P\d{2}|training/impact)/[a-zA-Z_]+\.(?:py|md)", href
            ):
                raise AssertionError(href)
            self.links.append(href)
            expected = {"target": "_blank", "rel": "noopener noreferrer"}
        elif tag == "div":
            expected = {"class": "data", "tabindex": "0", "role": "region",
                        "aria-label": "Bảng dữ kiện"}
            self.regions += 1
        elif tag == "th":
            expected = {"scope": "col"}
        else:
            expected = {}
        if attrs != expected:
            raise AssertionError((tag, attrs))
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or tag != self.stack.pop():
            raise AssertionError(tag)
        if tag in ("p", "th", "td"):
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def source_text(markdown):
    """Independently flatten a worksheet, ignoring table separators and link destinations."""
    text = re.sub(r"^\|[-:|]+\|$", "", markdown, flags=re.M)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return " ".join(text.replace("**", "").replace("`", "").replace("|", " ").split())


class PracticePublish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = publish.OUTPUT.read_bytes()
        text = cls.js.decode("utf-8")
        cls.data = json.loads(text.removeprefix("const WORKBOOK = ").removesuffix(";\n"))
        cls.cases = cls.data["problems"]

    def test_portable_file(self):
        self.assertEqual(self.js, publish.javascript())
        self.assertTrue(self.js.startswith(b"const WORKBOOK = {"))
        self.assertTrue(self.js.endswith(b"};\n"))
        self.assertNotIn(b"\r", self.js)
        self.assertEqual(set(self.data), {"notice", "problems"})
        self.assertEqual(self.data["notice"], manual.NOTICE)
        self.assertEqual(list(self.cases), [f"P{n:02}" for n in range(5, 17)])

    def test_fields_follow_manual_and_reveal_order(self):
        cut = {"P08": 4, "P09": 0, "P10": 2, "P13": 4}
        self.assertEqual(sum(len(p["fields"]) for p in self.cases.values()), 62)
        for code, item in self.cases.items():
            with self.subTest(code=code):
                self.assertEqual(set(item), {"title", "topic", "ask", "decision", "lock",
                                             "reveal", "answer", "fields"})
                self.assertTrue(2 <= len(item["topic"].split()) <= 5)
                self.assertIn("lý do", item["decision"])
                self.assertEqual(item["lock"], cut.get(code, len(item["fields"])))
                self.assertEqual(bool(item["reveal"]), code in cut)
                for f in item["fields"]:
                    self.assertEqual(set(f), {"label", "unit", "answer"})
                    self.assertTrue(all(type(v) is str and v.strip() for v in f.values()))
                self.assertEqual([f"{f['label']} = {f['answer']}" for f in item["fields"]],
                                 manual.check(code))

    def test_visible_text_tables_and_links(self):
        source = {key: manual.sections(doc + ".md") for key, doc in
                  (("ask", "questions"), ("reveal", "reveal"), ("answer", "answers"))}
        link_count = 0
        for code, item in self.cases.items():
            for key, original in source.items():
                with self.subTest(code=code, key=key):
                    block = original.get(code, "")
                    reader = Reader()
                    reader.feed(item[key])
                    reader.close()
                    self.assertEqual(reader.stack, [])
                    self.assertEqual(reader.regions, int("|" in block))
                    self.assertNotIn("reveal.md", item[key])
                    visible = "".join(reader.parts)
                    if key == "ask":
                        self.assertTrue(block.startswith(f"**{item['title']}**"))
                        self.assertNotIn(item["title"], visible)
                        visible = item["title"] + " " + visible
                        self.assertNotIn("<code>", item[key])
                    self.assertEqual(" ".join(visible.split()), source_text(block))
                    link_count += len(reader.links)
        self.assertEqual(link_count, 25)

    def test_units_at_decision_boundaries(self):
        for code, i, unit, answer in (
            ("P05", 3, "tỷ lệ (0–1)", "0,5"), ("P06", 4, "đồng/thẻ", "10000"),
            ("P08", 0, "điểm", "2"), ("P08", 1, "triệu đồng", "5"),
            ("P09", 0, "mốc phút", "353"), ("P09", 1, "phút", "6"),
            ("P10", 2, "điểm Brier", "1/1875"), ("P10", 4, "nghìn đồng", "-2"),
            ("P11", 1, "nghìn đồng/đơn vị", "4"),
            ("P12", 1, "xác suất (0–1)", "119/7200"), ("P12", 4, "xác suất (0–1)", "59/60"),
            ("P13", 0, "chỉ số ngày", "1"), ("P13", 3, "chuyến", "0"),
            ("P13", 4, "bó", "1"), ("P15", 2, "điểm", "-2,2"),
        ):
            field = self.cases[code]["fields"][i]
            self.assertEqual((field["unit"], field["answer"]), (unit, answer), (code, i))

    def test_escape_text_not_markup(self):
        fragment = publish.render('**A < B** & `<i>` <tag> "x" [<nhãn>](reveal.md#p09)')
        self.assertEqual(fragment, '<p><strong>A &lt; B</strong> &amp; <code>&lt;i&gt;</code> '
                         '&lt;tag&gt; &quot;x&quot; &lt;nhãn&gt;</p>')
        self.assertNotIn("<b>", publish.render("| <b> |\n|---|\n| <b> |"))
        for path in ("https://example.invalid/", "//external.invalid", "../../unknown",
                     "../../projects/P05/../../other.md", "reveal.md#p05"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                publish.render(f"[x]({path})")
        for malformed in ("| x | y |\n|---|\n| 5 |", "**X", "[x](foo"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                publish.render(malformed)

    def test_changed_order_or_leaked_solution_rejected(self):
        check, sections = manual.check, manual.sections

        def reorder(code, root):
            result = check(code, root)
            if code == "P10":
                result[1], result[2] = result[2], result[1]
            return result

        def leaked(filename, root):
            blocks = sections(filename, root)
            if filename == "questions.md":
                blocks["P06"] += " `Cam kết = 45000`"
            return blocks

        with patch.object(manual, "check", reorder), self.assertRaises(ValueError):
            publish.workbook()
        with patch.object(manual, "sections", leaked), self.assertRaises(ValueError):
            publish.workbook()

    def test_cli_check_does_not_write(self):
        with patch.object(publish, "OUTPUT") as out, patch.object(publish, "javascript",
                 return_value=self.js), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            out.is_file.return_value = False
            self.assertEqual(publish.main([]), 1)
            out.is_file.return_value = True
            out.read_bytes.return_value = self.js.replace(b"\n", b"\r\n")
            self.assertEqual(publish.main([]), 1)
            out.write_bytes.assert_not_called()
            out.read_bytes.return_value = self.js
            self.assertEqual(publish.main(["--write"]), 0)
            out.write_bytes.assert_called_once_with(self.js)


if __name__ == "__main__":
    unittest.main()
