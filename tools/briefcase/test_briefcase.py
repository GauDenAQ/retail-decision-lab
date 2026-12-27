"""Regression tests. All damaged sources are simulated in memory."""
from contextlib import contextmanager, redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from . import build as b
from .__main__ import main


@contextmanager
def output_folder():
    # Temporary paths may use a short name on Windows or a symlink on POSIX.
    # Canonicalize only the fresh fixture. The writer must still reject redirects.
    with TemporaryDirectory(prefix="kit-") as tmp:
        yield Path(tmp).resolve(strict=True)


def change(path, transform):
    original = Path.read_bytes

    def revised(self):
        data = original(self)
        return transform(data) if self == path else data

    return patch.object(Path, "read_bytes", revised)


class TestInputs(unittest.TestCase):
    def test_only_pinned_sources_and_order(self):
        pairs = json.loads((b.HERE / "materials.json").read_bytes())["pairs"]
        docs = b.materials()
        self.assertEqual(len(pairs), 14)
        self.assertEqual(len(docs), 28)
        for i, pair in enumerate(pairs, 1):
            for role in ("word", "slides"):
                item = pair[role]
                path = b.ROOT / item["path"]
                actual = docs[f"tai-lieu/{i:02d}/{path.name}"]
                self.assertEqual(actual, path.read_bytes())
                self.assertEqual(sha256(actual).hexdigest(), item["sha256"])
        pairs.reverse()
        with change(b.HERE / "materials.json", lambda _: json.dumps(pairs).encode()):
            with self.assertRaisesRegex(ValueError, "danh mục"):
                b.materials()
        with change(b.ROOT / "README.md", lambda x: x.replace(b"Portfolio_Review.docx", b"extra.docx")):
            with self.assertRaisesRegex(ValueError, "README"):
                b.materials()

    def test_changed_binary_and_reference_files(self):
        for relative, fn in [("reports/Retail_Decision_Lab.docx", b.materials),
                             ("reports/impact/slides/Impact_Brief.pptx", b.materials),
                             ("runs/summary.csv", b.extras), ("docs/replay/index.html", b.extras)]:
            with self.subTest(name=relative), change(b.ROOT / relative, lambda x: x + b" "):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    fn()

    def test_missing_target_or_wrong_destination(self):
        for path in [b.core.DOCS / "briefcase.zip", b.HERE / "fake.txt"]:
            with self.assertRaises(ValueError):
                b.build(path, check=True)
        with output_folder() as folder, redirect_stderr(StringIO()) as error:
            target = folder / "missing" / "absent.zip"
            self.assertEqual(main(["--out", str(target), "--check"]), 1)
            self.assertIn("Không tìm thấy ZIP để kiểm", error.getvalue())
            self.assertFalse(target.parent.exists())


class TestKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = b.payload()

    def test_exact_inventory_and_subtree(self):
        files = self.files
        top = {k for k in files if not k.startswith(("hoc/", "tai-lieu/"))}
        self.assertEqual(top, {"index.html", "doi-chieu.html", "bang-diem.csv", b.SUMS})
        self.assertEqual(len(files), 125)
        self.assertEqual(len(files[b.SUMS].splitlines()), 124)
        for name, path in [("index.html", b.HERE / "home.html"),
                           ("doi-chieu.html", b.ROOT / "docs/replay/index.html"),
                           ("bang-diem.csv", b.ROOT / "runs/summary.csv")]:
            self.assertEqual(files[name], path.read_bytes())
        nested = {k[4:]: v for k, v in files.items() if k.startswith("hoc/")}
        self.assertEqual(len(nested), 93)
        self.assertEqual(sha256(nested[b.SUMS]).hexdigest(), b.studies.INVENTORIES[True, True])
        for item in (files, nested):
            sums = {line[66:]: line[:64] for line in item[b.SUMS].decode().splitlines()}
            self.assertEqual(sums, {k: sha256(v).hexdigest() for k, v in item.items() if k != b.SUMS})
        nested["index.html"] += b" "
        nested[b.SUMS] = b.manifest(nested)
        with patch.object(b.studies, "payload", return_value=nested):
            with self.assertRaisesRegex(ValueError, "93"):
                b.lessons()

    def test_misleading_bar_and_example_rejected(self):
        home = self.files["index.html"]
        for old, new in (("flex:165","flex:166"),("240 ít hơn","240 nhiều hơn"),
                         ("54 ca","55 ca"),("giảm 221","giảm 222"),("xem ca 824","xem ca 825"),
                         ("#P13/9001","#P13/3127"),("#P13/9001","")):
            self.assertIn(old.encode(), home)
            with self.subTest(change=new), self.assertRaises(ValueError):
                b.check_home(home.replace(old.encode(), new.encode()), self.files)

    def test_home_routes_and_no_remote_action(self):
        home = self.files["index.html"]
        b.check_home(home, self.files)
        for key in [k for k in self.files if k.startswith("tai-lieu/")] + [
                "bang-diem.csv", "doi-chieu.html", "hoc/index.html"]:
            self.assertIn(key.encode(), home)
            with self.subTest(key=key), self.assertRaises(ValueError):
                b.check_home(home.replace(key.encode(), b"SHA256SUMS.txt"), self.files)
        extra = '<span id="kit-test"></span><a href="#kit-test">X</a>'
        b.check_home(home + extra.encode(), self.files)
        for fragment in ['<a href="https://example.invalid/">x</a>', '<a href="//example.invalid">x</a>',
                         '<a href="../file.docx">x</a>', '<a href="#missing-anchor">x</a>',
                         '<a href="hoc/unknown.html">x</a>', '<a href="javascript:void(0)">x</a>',
                         '<script>1</script>', '<meta http-equiv="refresh" content="0">',
                         '<a href="//somewhere" href="bang-diem.csv">x</a>']:
            with self.subTest(fragment=fragment), self.assertRaises(ValueError):
                b.check_home(home + fragment.encode(), self.files)
        for token in [b.STATIC, b.core.NOTICE]:
            with self.assertRaises(ValueError):
                b.check_home(home.replace(token.encode(), b""), self.files)

    def test_swapped_links_still_have_full_inventory(self):
        home = self.files["index.html"]
        a, c = b"tai-lieu/01/Portfolio_Review.docx", b"tai-lieu/02/Retail_Decision_Lab.docx"
        swapped = home.replace(a, b"PLACEHOLDER").replace(c, a).replace(b"PLACEHOLDER", c)
        with self.assertRaisesRegex(ValueError, "nhãn tài liệu"):
            b.check_home(swapped, self.files)

    def test_reproducible_zip_and_checked_contents(self):
        # Reuse the exact suite already generated by setUpClass, never a substitute inventory.
        with output_folder() as folder, patch.object(b, "payload", return_value=self.files):
            target = Path(folder, "Bộ hồ sơ.zip")
            info = b.build(target)
            self.assertEqual(info, b.build(target, check=True))
            self.assertEqual(info["sha256"], sha256(target.read_bytes()).hexdigest())
            self.assertEqual((info["pairs"], info["studies"], info["files"]), (14, 93, 125))
            with ZipFile(target) as packed:
                self.assertEqual(packed.namelist(), sorted(self.files))
                for entry in packed.infolist():
                    self.assertEqual(entry.date_time, (1980, 1, 1, 0, 0, 0))
                    self.assertEqual(packed.read(entry), self.files[entry.filename])
            self.assertEqual(list(Path(folder).iterdir()), [target])


class TestAtomicWriter(unittest.TestCase):
    def test_no_clobber_and_tamper_in_small_archives(self):
        # Keep fault injection quick. Use the same atomic writer and verifier as the real ZIP.
        files = {"index.html": b"home", "hoc/SHA256SUMS.txt": b"sample"}
        files[b.SUMS] = b.manifest(files)
        with output_folder() as folder, patch.object(b, "payload", return_value=files):
            target = Path(folder, "kit.zip")
            b.build(target)
            original = target.read_bytes()
            self.assertEqual(b.build(target), b.build(target, check=True))
            with self.assertRaises(FileExistsError):
                b.studies.create(target, files)
            self.assertEqual(target.read_bytes(), original)
            for broken in [original + b"extra", original[:-1], b"unrelated",
                           b.core.archive(dict(files, extra=b"unknown")),
                           b.core.archive({**files, "../outside": b"bad"}),
                           b.core.archive({**files, "index.html": b"changed"})]:
                target.write_bytes(broken)
                for check in (False, True):
                    with self.assertRaises(ValueError):
                        b.build(target, check=check)
                    self.assertEqual(target.read_bytes(), broken)
            self.assertEqual(list(Path(folder).iterdir()), [target])


if __name__ == "__main__":
    unittest.main()
