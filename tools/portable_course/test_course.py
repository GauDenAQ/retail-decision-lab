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
        cls.original_zip = b.core.archive(cls.prior)
        with patch.object(b.catalog,"payload",return_value=cls.prior):
            cls.files = b.payload()

    def test_inventory_and_originals(self):
        self.assertEqual(len(self.files),83)
        self.assertEqual(len(self.prior),76)
        self.assertEqual(sha256(self.prior[b.SUMS]).hexdigest(),source.PREVIOUS)
        self.assertEqual([k for k in sorted(self.prior) if self.prior[k] != self.files[b.PREFIX+k]],
                         [b.SUMS,"index.html"])
        original = b.catalog_page(self.files[b.CATALOG],modern=False)
        self.assertEqual(original,self.prior["index.html"])
        self.assertEqual(self.files[b.CATALOG],b.catalog_page(original,modern=True))
        restored = {k[len(b.PREFIX):]:v for k,v in self.files.items() if k.startswith(b.PREFIX)}
        restored["index.html"] = original
        restored[b.SUMS] = b.manifest(restored)
        self.assertEqual(b.core.archive(restored),self.original_zip)
        self.assertEqual(b.core.archive(self.prior),self.original_zip)
        old, = b.scripts(original.decode())
        modern, = b.scripts(self.files[b.CATALOG].decode())
        self.assertEqual(b.digest(old.encode()),b.OLD_SCRIPT)
        self.assertEqual(b.digest(modern.encode()),b.NEW_SCRIPT)
        self.assertNotEqual(old,modern)
        self.assertEqual(b.transform(modern,modern=False),old)
        self.assertEqual(b.transform(old,modern=True),modern)
        self.assertIn(pages.BACK,self.files[b.CATALOG].decode())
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

    def test_reject_catalog_drift_even_with_fresh_hashes(self):
        page = self.files[b.CATALOG].decode()
        js, = b.scripts(page)
        policy = b.core.policy([js])
        old, = b.scripts(self.prior["index.html"].decode())
        changed = js.replace("m.excess_loss","m.excess_capital")
        tag = '<meta http-equiv="Content-Security-Policy" content="'+policy+'">'
        self.assertIn(tag,page)
        self.assertNotEqual(changed,js)
        for bad,reason in (
            (page.replace(policy,b.core.policy([old])),"Catalog CSP"),
            (page.replace(tag,tag+tag),"Catalog CSP"),
            (page.replace("connect-src 'none'","connect-src *"),"Catalog CSP"),
            (page.replace(js,changed),"Catalog CSP"),
            (page.replace(js,changed).replace(policy,b.core.policy([changed])),"Catalog script mismatch"),
            (page.replace(js,old).replace(policy,b.core.policy([old])),"Catalog script mismatch"),
            (page+"<script>1</script>","Catalog script count"),
            (page.replace("v2.7.0</title>","v2.4.1</title>"),"Source edit not unique"),
        ):
            with self.subTest(reason=reason):
                self.assertNotEqual(bad,page)
                files = dict(self.files)
                files[b.CATALOG] = bad.encode()
                files[b.PREFIX+b.SUMS] = b.manifest({
                    k[len(b.PREFIX):]:v for k,v in files.items() if k.startswith(b.PREFIX)
                })
                files[b.SUMS] = b.manifest(files)
                with self.assertRaisesRegex(ValueError,reason):
                    b.verify(files)

    def test_p04_shocks_follow_evidence_not_plan_violations(self):
        projects = json.loads(self.files["catalog/catalog.json"])["projects"]
        cases = next(p for p in projects if p["pid"] == "P04")["snapshots"]
        self.assertEqual(len(cases),9)
        found = []
        for case in cases:
            result = case["result"]
            saved = json.loads(self.files[b.PREFIX+result["evidence"]])
            self.assertEqual(saved["methods"],result["methods"])
            self.assertEqual(saved["violations"],result["violations"])
            proposal = saved["methods"]["solve"]
            for metric in ("capital","loss"):
                cap = saved["params"][metric+"_each"] * saved["n"]
                self.assertAlmostEqual(max(0,proposal["realized_"+metric]-cap),proposal["excess_"+metric])
            if case["params"] == {"capital_each":125,"pd_shock":4}:
                found.append((result["evidence"],result["violations"],
                              round(proposal["excess_loss"],2),proposal["excess_capital"]))
        self.assertEqual(found,[("evidence/P048.json",0,12272.41,0)])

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
            ("index.html",b'catalog/index.html"',b'unknown.html"',"Missing course entry"),
            ("index.html",b"catalog/index.html#lab",b"catalog/index.html#home","Missing course entry"),
            ("index.html",b"catalog/index.html#P04",b"catalog/index.html#P01","Missing course entry"),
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
