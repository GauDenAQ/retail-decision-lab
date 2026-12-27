"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from . import build as b, pages, source


class PortableCourse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = source.read(b.core.DOCS)
        cls.prior = b.catalog.payload()
        with patch.object(b.catalog,"payload",return_value=cls.prior):
            cls.files = b.payload()

    def test_inventory_and_originals(self):
        self.assertEqual(len(self.files),83)
        self.assertEqual(len(self.prior),76)
        self.assertEqual(sha256(self.prior[b.SUMS]).hexdigest(),source.PREVIOUS)
        self.assertEqual([k for k in sorted(self.prior) if self.prior[k] != self.files[b.PREFIX+k]],
                         [b.SUMS,"index.html"])
        original = self.files[b.CATALOG].decode().replace(pages.BACK,pages.ORIGINAL)
        self.assertEqual(original.encode(),self.prior["index.html"])
        self.assertEqual(b.scripts(original),b.scripts(self.files[b.CATALOG].decode()))
        self.assertEqual(self.files[b.SUMS],b.manifest(self.files))
        self.assertEqual(b.digest(self.files[b.SUMS]),b.INVENTORY)
        for key in self.files:
            self.assertTrue(key.isascii())
            self.assertNotIn("..",key)
            # The v2.4.1 Excel-compatible data keeps its UTF-8 BOM and 336 CRLF rows.
            if key == "catalog/portfolio.csv":
                self.assertTrue(self.files[key].startswith(b"\xef\xbb\xbf"))
                self.assertEqual(self.files[key].count(b"\r\n"),336)
                self.assertEqual(self.files[key].count(b"\n"),336)
            else:
                self.assertEqual(self.files[key].count(b"\r"),0,key)

    def test_refuse_version_drift_even_if_manifests_updated(self):
        damaged = self.files.copy()
        damaged["catalog/portfolio.csv"] += b"\n"
        damaged["catalog/"+b.SUMS] = b.manifest({
            k[len(b.PREFIX):]:v for k,v in damaged.items() if k.startswith(b.PREFIX)
        })
        damaged[b.SUMS] = b.manifest(damaged)
        with self.assertRaisesRegex(ValueError,"Changed catalog"):
            b.verify(damaged)
        for name in source.LOCK:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError,"Unexpected source"):
                source.locked(name,self.src[name].encode()+b"\n")

    def test_cover_and_static_cases(self):
        home = self.files["index.html"].decode()
        self.assertIn("v2.7.0",home)
        self.assertNotIn("<script",home)
        self.assertIn("scheduling/index.html#open",home)
        js = b.scripts(self.files["scheduling/index.html"].decode())
        self.assertEqual(js[0],self.src["docs/scheduling/cases.js"])
        self.assertNotIn("function submit(",js[1])
        self.assertNotIn("async function run()",js[2])
        self.assertNotIn("Chạy trên máy",js[2])
        sample = source.unpack(js[0],'"use strict";\nglobalThis.ScheduleCases = ')["open"]["summary"]
        for key in ("score","upper","gap"):
            self.assertIn(format(sample["decision"][key],",").replace(",",".")+" đ",home)

    def test_workbook_keeps_data_and_grading(self):
        book,_ = source.inspect(self.src)
        js = b.scripts(self.files["practice/index.html"].decode())
        offline = source.unpack(js[0],"const WORKBOOK = ")
        self.assertEqual(list(offline["problems"]),list(book["problems"]))
        for key,p in book["problems"].items():
            q = offline["problems"][key]
            for field in p.keys()-{"ask","answer"}:
                self.assertEqual(p[field],q[field],key+" "+field)
            for field in ("ask","answer"):
                self.assertNotIn("href=",q[field])
        self.assertEqual(js[1].replace("Đường dẫn trong bản mã nguồn riêng · training/defense",
                                      pages.REPO+"tree/main/training/defense"),self.src["docs/practice/model.js"])
        self.assertEqual(js[2],self.src["docs/practice/app.js"])

    def test_stress_json_and_scripts(self):
        summary = self.files["stress/summary.json"]
        self.assertEqual(summary,self.src["quality/stress_release/summary.json"].encode())
        js = b.scripts(self.files["stress/index.html"].decode())
        self.assertEqual(js[0],self.src["docs/stress/data.js"])
        self.assertEqual(source.unpack(js[0],"const RESEARCH = "),json.loads(summary))
        damaged = dict(self.src)
        damaged["quality/stress_release/summary.json"] = "{}"
        with self.assertRaisesRegex(ValueError,"Study data"):
            source.inspect(damaged)

    def test_partial_replacement_and_routes(self):
        # The inherited bundle was independently reverted and checked in setUpClass.
        for key,old,new,reason in (
            ("index.html",b"catalog/index.html",b"unknown.html","Missing course entry"),
            ("index.html",b"#course",b"#unknown","Unknown local target"),
            ("scheduling/index.html",b"../index.html",b"../other.html","Missing link home"),
            ("stress/index.html",b"summary.json",b"https://invalid.example/","Unexpected external"),
            ("practice/index.html",b"<script>",b"<script>1;","Unexpected code"),
            ("practice/index.html",b"const WORKBOOK",b"fetch();const WORKBOOK","Unexpected external"),
            ("HUONG-DAN.txt",b"2.7.0",b"2.7.1","Unapproved edition"),
        ):
            with self.subTest(key=key,change=new):
                bad = self.files.copy()
                self.assertIn(old,bad[key])
                bad[key] = bad[key].replace(old,new,1)
                bad[b.SUMS] = b.manifest(bad)
                with self.assertRaisesRegex(ValueError,reason):
                    b.verify(bad)

    def test_archive_bytes_and_metadata(self):
        files = {"A.txt":b"one","z.txt":b"two"}
        raw = b.core.archive(files)
        self.assertEqual(b.checked_bytes(raw,files),files)
        self.assertEqual(raw,b.core.archive(dict(reversed(list(files.items())))))
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for item in z.infolist():
                self.assertEqual(item.date_time,(1980,1,1,0,0,0))
                self.assertEqual(item.create_system,3)
                self.assertEqual(item.external_attr>>16,0o100644)
        wrong = io.BytesIO()
        with zipfile.ZipFile(wrong,"w") as z:
            for key,value in files.items():
                z.writestr(key,value)
        for variant in [raw+b".",raw[:-6],wrong.getvalue(),b.core.archive(files|{"x.html":b"1"}),
                        b.core.archive(files|{"z.txt":b"too"}),b.core.archive({"../z":b"x"})]:
            with self.assertRaisesRegex(ValueError,"ZIP contents"):
                b.checked_bytes(variant,files)

    def test_existing_file_never_replaced(self):
        small = {"sample.txt":b"course",b.SUMS:b"sum"}
        with tempfile.TemporaryDirectory(dir=source.HERE) as d, patch.object(b,"payload",return_value=small):
            target = Path(d)/"Khóa học v2.7.0.zip"
            with self.assertRaises(ValueError):
                b.build(target,check=True)
            self.assertFalse(target.exists())
            result = b.build(target)
            before = target.stat().st_mtime_ns
            self.assertEqual(result,b.build(target))
            self.assertEqual(result,b.build(target,check=True))
            self.assertEqual(target.stat().st_mtime_ns,before)
            target.write_bytes(b"other edition")
            for check in (True, False):
                with self.assertRaises(ValueError):
                    b.build(target,check=check)
                self.assertEqual(target.read_bytes(),b"other edition")
            self.assertEqual(list(Path(d).glob("*.partial")),[])

    def test_exclusive_create_race(self):
        with tempfile.TemporaryDirectory(dir=source.HERE) as d:
            target = Path(d)/"course.zip"
            create = b.os.link
            def concurrent(src,dst):
                Path(dst).write_bytes(b"earlier writer")
                create(src,dst)
            with patch.object(b.os,"link",side_effect=concurrent), \
                    patch.object(b,"payload",return_value={"a.txt":b"a"}), \
                    self.assertRaises(FileExistsError):
                b.build(target)
            self.assertEqual(target.read_bytes(),b"earlier writer")
            self.assertEqual(list(Path(d).glob("*.partial")),[])

    def test_target_policy(self):
        for path in ("docs/course.zip","docs/practice/course.zip","anything.tar",
                     "Lab-offline-v2.4.1.zip","Lab-offline-v2.7.1.zip","v2.3.zip"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                b.destination(path,b.core.DOCS)
        self.assertEqual(b.destination("Lab-offline-v2.7.0.zip",b.core.DOCS).name,
                         "Lab-offline-v2.7.0.zip")


if __name__ == "__main__":
    unittest.main()
