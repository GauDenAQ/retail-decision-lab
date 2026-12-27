"""Offline bundle regression tests. No server, live data, network or optimizer."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.offline import build as core
from tools.portable_desk import SUMS, manifest
from tools.portable_course import build as course
from . import build as b
from . import pages, sources


class TestSources(unittest.TestCase):
    def test_allowlist_lf_and_rejected_changes(self):
        expected = {"reserve": 5, "refill": 37, "shift": 5, "appointments": 6, "roster": 1}
        for k, count in expected.items():
            with self.subTest(k):
                raw = sources.read(k)
                self.assertEqual(len(raw), count)
                self.assertNotIn(b"\r", raw["index.html"])
                with self.assertRaisesRegex(ValueError, "Sai tập"):
                    sources.checked(k, {**raw, "notes.txt": b"extra"})
                with self.assertRaisesRegex(ValueError, "thay đổi"):
                    sources.checked(k, {**raw, "index.html": raw["index.html"] + b"\n"})

    def test_scale_absent_is_explicit_or_checked_locally(self):
        if (core.DOCS / "scale").is_dir():
            src = sources.checked("scale", sources.read("scale"))
            files = pages.page("scale", src)
            self.assertIn(b"cases.json", files["scale/index.html"])
            self.assertIn(b'"reviewed":', files["scale/cases.json"])
        else:
            with self.assertRaisesRegex(ValueError, "docs/scale/"):
                sources.read("scale")
        self.assertNotIn("scale", sources.modules(False))

    def test_cover_independent_replay_and_mixed_periods(self):
        src = sources.checked("refill", sources.read("refill"))
        sample, _ = sources.extract(src["data/p01.js"], "window.AtmLoad(", ");\n")
        sources.cover(sample)
        other = deepcopy(sample)
        other["scenes"]["reversal"]["demand"][65][13] += 1
        with self.assertRaisesRegex(ValueError, "máy 65"):
            sources.cover(other)
        other = deepcopy(sample)
        other["scenes"]["reversal"]["methods"]["p180-w75-c1-s1"]["score"]["below90"] += 1
        with self.assertRaisesRegex(ValueError, "không khớp"):
            sources.cover(other)
        src["data/p01.js"] = src["data/p02.js"]
        with self.assertRaisesRegex(ValueError, "nhận dạng"):
            next(sources.periods(src))

    def test_no_unapproved_destinations(self):
        with self.assertRaises(ValueError):
            b.destination(core.DOCS / "study.zip")
        with self.assertRaises(ValueError):
            b.destination("study.html")


class TestBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.with_scale = (core.DOCS / "scale").is_dir()
        cls.files = b.payload(cls.with_scale)

    def test_inventory_and_course_reversal(self):
        trial = b.trial_note(self.files)
        self.assertEqual(len(self.files), 93 if self.with_scale else 91)
        self.assertEqual(self.files[SUMS], manifest(self.files))
        self.assertEqual(sha256(self.files[SUMS]).hexdigest(), b.INVENTORIES[self.with_scale, trial])
        nested = {name[7:]: raw for name, raw in self.files.items() if name.startswith("course/")}
        self.assertEqual(len(nested), 83)
        self.assertEqual(nested[SUMS], manifest(nested))
        nested["index.html"] = nested["index.html"].replace(pages.COURSE_NAV.encode(), pages.OLD_NAV.encode())
        self.assertEqual(sha256(manifest(nested)).hexdigest(), course.INVENTORY)
        self.assertIn("11.453 / 11.683".encode(), self.files["index.html"])
        self.assertEqual(b"scale/index.html" in self.files["index.html"], self.with_scale)
        self.assertEqual("tóm tắt thử nghiệm 1.024 ca".encode() in self.files["index.html"], trial)
        self.assertIn("30 hạt phát triển".encode(), self.files["HUONG-DAN.txt"])

    def test_rewritten_payload_does_not_accept_an_edited_course(self):
        fake = dict(self.files)
        key = "course/practice/index.html"
        fake[key] = fake[key].replace(b"</html>", b" </html>")
        fake["course/" + SUMS] = manifest(
            {n[7:]: value for n, value in fake.items() if n.startswith("course/")})
        fake[SUMS] = manifest(fake)
        with self.assertRaisesRegex(ValueError, "bản nền"):
            b.verify(fake, self.with_scale)

    def test_csp_links_and_period_guards(self):
        for name, old, new in [
            ("shift", "<script>", "<script>void 0;"),
            ("roster", "../index.html", "../other.html"),
            ("refill", 'id="period-32"', 'id="period-31"'),
            ("appointments", "../shift/index.html", "https://example.invalid/"),
            ("reserve", core.NOTICE, "Khuyết nhãn"),
        ]:
            with self.subTest(name):
                key = name + "/index.html"
                text = self.files[key].decode()
                self.assertIn(old, text)
                with self.assertRaises(ValueError):
                    b.inspect_page(key, text.replace(old, new))

    def test_changed_evidence_and_resigned_manifest(self):
        tampered = dict(self.files)
        key = "refill/index.html"
        tampered[key] = tampered[key].replace(b'"served_bundles":11453', b'"served_bundles":11454', 1)
        self.assertNotEqual(tampered[key], self.files[key])
        with self.assertRaisesRegex(ValueError, "bảng SHA"):
            b.verify(tampered, self.with_scale)
        tampered[SUMS] = manifest(tampered)
        # Skip only the unrelated, already checked base layer to keep mutations quick.
        with patch.object(b, "verify_course"):
            with self.assertRaisesRegex(ValueError, "ấn bản"):
                b.verify(tampered, self.with_scale)


    def test_no_network_or_solver_paths(self):
        for name in sources.modules(self.with_scale):
            text = self.files[name + "/index.html"].decode()
            self.assertNotIn("<script defer", text)
            self.assertNotIn("<iframe", text)
            self.assertNotIn("fetch(", text)
            self.assertIn("connect-src 'none'", text)
            self.assertIn(core.NOTICE, text)
            self.assertIn('href="../index.html"', text)
        shift = self.files["shift/index.html"]
        for marker in (b"setupLocal", b"/api/", b"Open_Lab", b"live-", b'id="runbox"'):
            self.assertNotIn(marker, shift)
        self.assertNotIn(b"script.src=", self.files["refill/index.html"])

    def test_no_overwrite_no_extra_files_and_detached_reader(self):
        # A small canonical file set exercises the atomic writer and collision handling.
        tiny = {"appointments/index.html": core.NOTICE.encode()}
        tiny[SUMS] = manifest(tiny)
        with TemporaryDirectory(prefix="Thử bộ học ", dir=Path(__file__).parent) as tmp:
            target = Path(tmp, "Thực hành trên máy.zip")
            with patch.object(b, "payload", return_value=tiny):
                with self.assertRaises(ValueError):
                    b.build(target, check=True)
                self.assertFalse(target.exists())
                info = b.build(target)
                self.assertEqual(info, b.build(target, check=True))
                original = target.read_bytes()
                self.assertEqual(original, core.archive(tiny))
                with self.assertRaises(FileExistsError):
                    b.create(target, tiny)
                self.assertEqual(target.read_bytes(), original)
                with self.assertRaises(ValueError):
                    b.files_for_test(target)
                with ZipFile(target, "a") as bundle:
                    bundle.writestr("scratch.txt", b"leftover")
                changed = target.read_bytes()
                for check in (False, True):
                    with self.assertRaises(ValueError):
                        b.build(target, check=check)
                self.assertEqual(target.read_bytes(), changed)
                self.assertEqual(list(Path(tmp).iterdir()), [target])


if __name__ == "__main__":
    unittest.main()
