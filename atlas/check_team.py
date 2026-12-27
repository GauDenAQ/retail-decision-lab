"""Kiểm phiếu, đường dẫn và lỗi đầu vào bằng Python chuẩn. Không ghi vào atlas."""
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import team


def run(*args, root=HERE):
    return subprocess.run(
        [sys.executable, "-B", "-I", "-S", "-X", "utf8", str(root / "team.py"), *args],
        encoding="utf8", capture_output=True, timeout=15,
    )


@contextmanager
def scratch():
    """Tách hẳn bản ghi tạm và giữ nguyên nguồn đang kiểm."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for filename in (*team.SHA256, "team.py", "receipts/check.py",
                         "invoices/README.md", "invoices/study.py"):
            target = folder / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((HERE / filename).read_bytes())
        yield folder


@contextmanager
def altered(name, text):
    """Giả lập biên tập lại có cập nhật dấu để thử riêng bộ đọc bên trong."""
    with scratch() as folder:
        data = text.encode("utf8")
        (folder / name).write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        with patch.object(team, "ROOT", folder), patch.dict(team.SHA256, {name: digest}):
            yield


class TestCatalog(unittest.TestCase):
    def test_all_locations_and_cards(self):
        result = run("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        exported = json.loads(result.stdout)
        self.assertEqual(exported["notice"], team.NOTICE)
        jobs = exported["records"]
        expected = [f"{p}{i:02d}" for p, n in (("B", 32), ("C", 30), ("O", 32))
                    for i in range(1, n + 1)]
        self.assertEqual([t["code"] for t in jobs], expected)
        self.assertEqual(len(Counter(t["chapter"] for t in jobs)), 26)
        books = {"B": "BALANCE.md", "C": "CUSTOMERS.md", "O": "OPERATIONS.md"}
        for t in jobs:
            code = t["code"]
            with self.subTest(code=code):
                self.assertEqual(set(t), set("code chapter decision data candidate criterion prior shock source".split()))
                file, lineno = t["source"].split("#L")
                self.assertEqual(file, books[code[0]])
                line = (HERE / file).read_text(encoding="utf8").splitlines()[int(lineno) - 1]
                self.assertTrue(line.startswith("| " + code + " "))
                for key in ("decision", "candidate", "criterion", "prior"):
                    self.assertIn(t[key], line)
                if code[0] != "C":
                    self.assertIn(t["data"], line)
                body = team.card(t)
                for phrase in (*t.values(), team.NOTICE, "evidence.md", "protocol.md", "verdict.md"):
                    self.assertIn(phrase, body)

    def test_task_details(self):
        phrases = {
            "C17": ("receipts/check.py", "điểm tối ưu", "đề cương A"),
            "C24": ("30/64", "Đã dừng", "invoices/study.py --check", "Không chọn lại ngưỡng"),
            "O14": ("chuyển nội bộ", "lợi ích ròng không được dương", "đề cương B"),
            "O17": ("kỹ năng hiếm", "quay lại", "sau lượt xử lý đầu"),
            "O32": ("sai nội dung", "hỏi lại", "đề cương C"),
        }
        for code, needles in phrases.items():
            result = run("--task", code.lower())
            self.assertEqual(result.returncode, 0, result.stderr)
            for text in needles:
                self.assertIn(text, result.stdout)
            self.assertNotIn("đóng một điểm thay thế", result.stdout)

    def test_cli(self):
        a, b = run("--find", "HOÁ ĐƠN"), run("--find", "hoa don")
        self.assertEqual(a.returncode, 0)
        self.assertEqual(a.stdout, b.stdout)
        self.assertIn("C24 ", a.stdout)
        self.assertEqual(run("--find", "zzzz98765").returncode, 1)
        for args in (("--task", ""), ("--task", "C00"), ("--find", " "), ("--find", ""),
                     ("--task", "O14", "--json")):
            result = run(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertFalse(result.stdout)

    def test_line_endings_and_integrity(self):
        baseline = run("--json")
        with scratch() as folder:
            for name in team.SHA256:
                file = folder / name
                lf = file.read_bytes().replace(b"\r\n", b"\n")
                file.write_bytes(lf.replace(b"\n", b"\r\n"))
            self.assertEqual(run("--json", root=folder).stdout, baseline.stdout)
            self.assertEqual(run("--check", root=folder).returncode, 0)
            for name in team.SHA256:
                file = folder / name
                old = file.read_bytes()
                file.write_bytes(old + b" ")
                args = ("--check", "--json") if name.endswith(".md") else ("--check",)
                for key in args:
                    result = run(key, root=folder)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(name, result.stderr)
                    self.assertFalse(result.stdout)
                file.write_bytes(old)
            (folder / "invoices/README.md").unlink()
            self.assertNotEqual(run("--check", root=folder).returncode, 0)

    def test_structural_errors_even_after_rehash(self):
        name = "CUSTOMERS.md"
        text = team.checked_text(name)
        source = text.splitlines(keepends=True)
        row = next(x for x in source if x.startswith("| C17 |"))
        last = next(x for x in source if x.startswith("| C05 |"))
        shifted = text.replace(last, "").replace("| C06 |", last + "| C06 |")
        variants = (
            text.replace(row, ""), text.replace(row, row + row.replace("| C17 |", "|C17|")),
            text.replace(" C17 ", " C17-lỗi "), text.replace(row, row.rstrip() + " ô thừa\n"),
            text.replace(row, row.replace("Mới", "P99")), text.replace(team.NOTICE, ""),
            shifted,
        )
        for i, value in enumerate(variants):
            self.assertNotEqual(value, text)
            with self.subTest(i=i), altered(name, value), self.assertRaises(ValueError):
                team.catalog()

    def test_c24_even_after_rehash(self):
        named = "invoices/outputs.csv"
        jobs = team.catalog()
        team.check_c24(jobs)
        lines = team.checked_text(named).splitlines(keepends=True)
        self.assertEqual(len(lines), 577)
        # Chuyển dòng phòng ngừa đầu tiên thành bản sao của điểm danh nghĩa
        # vẫn giữ đủ khóa duy nhất và phép tính tiền, nhưng số trận thắng thay đổi.
        self.assertTrue(lines[2].startswith("74101,24,nominal,"))
        self.assertTrue(lines[3].startswith("74101,24,robust,"))
        coherent = lines[2].replace(",nominal,", ",robust,")
        for change in ("", lines[2], lines[3].replace(",2815,", ",2816,"), coherent):
            data = "".join(lines[:3] + [change] + lines[4:])
            self.assertNotEqual(data, "".join(lines))
            with altered(named, data), self.assertRaises(ValueError):
                team.check_c24(jobs)
        label = jobs["C24"]["criterion"]
        for old, new in [("30/64", "99/64"), ("README.md", "MISSING.md")]:
            jobs["C24"]["criterion"] = label.replace(old, new)
            with self.assertRaises(ValueError):
                team.check_c24(jobs)


if __name__ == "__main__":
    print(team.NOTICE, flush=True)
    unittest.main(verbosity=2)
