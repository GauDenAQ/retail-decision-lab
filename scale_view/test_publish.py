"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from fractions import Fraction
from io import StringIO
import json
from math import ceil, floor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import approved, build as b, publish as p


class Campaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = b.read_pinned(b.REPORT, b.REPORT_SHA)
        cls.source = b.reviewed(cls.raw, b.REPORT_SHA)
        cls.projection = json.loads(p.lf(b.OUTPUT).decode().split("const SCALE_DATA = ")[1].strip()[:-1])
        cls.receipts = approved.receipts()

    def test_full_projection_matches_separate_public_files(self):
        bundle = self.projection["reviewed"]
        self.assertEqual(bundle["receipts"], approved.PINS)
        self.assertEqual([len(g["rows"]) for g in bundle["groups"]], [30, 3, 1])
        self.assertEqual(bundle["primary"]["hits"], 30)
        self.assertTrue(bundle["primary"]["confirmed"])
        self.assertEqual(bundle["head"], self.raw["head"])
        independent, delivery, claims, records = self.receipts
        seen = blocks = 0
        for g in bundle["groups"]:
            for j, row in enumerate(g["rows"]):
                replay = independent["cases"][seen]
                record, item = records[seen], delivery["cases"][seen]
                self.assertEqual(int(record["position"]), j+1)
                self.assertEqual(int(record["n"]), g["n"])
                self.assertEqual(replay["index"], j)
                self.assertEqual(row["prefix"], replay["prefix"])
                self.assertEqual(row["final"], replay["final"])
                self.assertEqual(row["steps"], item["gap_saved_vnd_steps"])
                self.assertEqual(sum(row["steps"]), replay["g0"] - replay["g1"])
                self.assertEqual([row["elapsed"], row["peak"], row["cpu"]],
                                 [float(record[k]) for k in ("seconds_charged", "peak_mib", "cpu_s")])
                self.assertEqual(row["temp"]+row["bytes"], int(record["disk_bytes"]))
                original, new = map(int, row["ticks"])
                c0, c1 = [int(record[k+"_contacts"]) for k in ("v0", "pooled")]
                low = Fraction(new, original+c0) - 1
                high = Fraction(new+c1, original) - 1
                self.assertEqual(floor(low*10**11) / 10**9, float(record["model_delta_low_pct"]))
                self.assertEqual(ceil(high*10**11) / 10**9, float(record["model_delta_high_pct"]))
                self.assertEqual(row["lower"]["v0"], original//10**6)
                self.assertEqual(row["lower"]["pooled"], new//10**6)
                blocks += len(row["steps"])
                seen += 1
        self.assertEqual((seen, blocks), (34, 1600))
        self.assertEqual(blocks, claims["campaign"]["blocks"])
        self.assertEqual(bundle["groups"][-1]["rows"][0]["ticks"],
                         ["17162716787378425", "17163621813727386"])
        for key in ("seed", "history", "commit", "time_ns", "plan", "machine", "private"):
            self.assertNotIn('"'+key+'":', b.canonical(bundle).decode())

    def test_untrusted_cross_checks(self):
        # Ignore file pins only inside these fixtures to reach the accounting checks.
        changes = (
            ("independent receipt", lambda independent, d, s, rows: independent.update(verified=False)),
            ("independent outcome", lambda independent, d, s, rows: independent["cases"][33].update(g1=0)),
            ("identity", lambda a, d, s, rows: d.update(head="ab"*32)),
            ("resource", lambda a, d, s, rows: d["cases"][0]["resources"].update(charged_s=1.5)),
            ("wrong constraints", lambda a, d, s, rows: d["cases"][0].update(required_limit_violations=1)),
            ("missing measure", lambda a, d, s, rows: d["cases"].pop()),
            ("bad step", lambda a, d, s, rows: d["cases"][33]["gap_saved_vnd_steps"].__setitem__(999, 0)),
            ("wrong unit", lambda a, d, s, rows: s.update(ticks_per_vnd=1000)),
            ("wrong mean", lambda a, d, s, rows: s["stages"]["1m"]["distribution"]["lower_gain_pct"].update(mean=0.5)),
            ("wrong total", lambda a, d, s, rows: s["stages"]["10m"]["total"].update(weak_blocks=0)),
            ("inflated sample", lambda a, d, s, rows: s["campaign"].update(sample_size=34)),
            ("wrong position", lambda a, d, s, rows: rows[1].update(position="1")),
            ("wrong cost", lambda a, d, s, rows: rows[2].update(pooled_cash_vnd="0")),
            ("wrong rate", lambda a, d, s, rows: rows[33].update(lower_gain_pct=rows[33]["gap_reduction_pct"])),
            ("single lost tick", lambda a, d, s, rows: rows[33].update(v0_ticks="17162716787378424")),
            ("wrong interval", lambda a, d, s, rows: rows[33].update(model_delta_low_pct="0.005273196")),
        )
        for label, change in changes:
            objects = deepcopy(self.receipts)
            change(*objects)
            with self.subTest(label=label), patch.object(approved, "receipts", return_value=objects):
                with self.assertRaises(ValueError):
                    approved.enrich(deepcopy(self.source))

    def test_pins_and_read_only_build(self):
        for file in approved.PINS:
            with self.subTest(file=file), patch.dict(approved.PINS, {file: "ab"*32}):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    p.package()
        with patch.object(Path, "write_bytes", side_effect=AssertionError("unexpected write")):
            with redirect_stdout(StringIO()):
                self.assertEqual(b.main(["--check"]), 0)
                self.assertEqual(p.main(["--check"]), 0)

    def test_stale_source_projection(self):
        original = p.lf

        def read(file):
            raw = original(file)
            if file == b.OUTPUT:
                self.assertIn(b'"g0":989519', raw)
                return raw.replace(b'"g0":989519', b'"g0":989518')
            return raw
        with patch.object(p, "lf", side_effect=read):
            with self.assertRaisesRegex(ValueError, "cases.js differs"):
                p.package()


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = p.package()

    def test_published_page(self):
        self.assertEqual(sorted(x.name for x in p.DEST.iterdir()), sorted(p.FILES))
        for name, raw in self.files.items():
            self.assertEqual(raw, p.lf(p.DEST/name))
        html = self.files["index.html"].decode()
        self.assertEqual(html.count('href="../"'), 1)
        self.assertEqual(html.replace(p.HOME, "<!-- home -->").encode(), p.lf(b.HERE / "index.html"))
        self.assertIn(b.NOTICE, html)
        self.assertNotIn("doanh thu", html.lower())

    def test_bad_relative_path_and_unexpected_load(self):
        html = self.files["index.html"].decode()
        for old, new in (('href="../"', 'href="/index.html"'),
                         ('src="./model.js"', 'src="https://invalid.example/model.js"'),
                         ('href="#gate"', 'href="#missing"'), ('id="gate"', 'id="cost"'),
                         ("default-src 'none'", "default-src 'self'"),
                         ('<body>', '<body onclick="void(0)">'), ('<body>', '<body><script></script>'),
                         (b.NOTICE, "")):
            with self.subTest(change=old), self.assertRaises(ValueError):
                p.Assets().validate(html.replace(old, new))

    def test_local_sync_missing_extra_changed_or_crlf(self):
        with TemporaryDirectory(dir=b.HERE) as tmp:
            parent = Path(tmp)
            (parent / "index.html").write_bytes(b"Portal\n")
            target = parent / "scale"
            with patch.object(p, "DEST", target), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(p.main(["--check"]), 1)
                self.assertFalse(target.exists())
                self.assertEqual(p.main([]), 0)
                self.assertEqual(p.main(["--check"]), 0)
                case = target / "cases.js"
                raw = case.read_bytes()
                case.write_bytes(raw.replace(b"\n", b"\r\n"))
                self.assertEqual(p.main(["--check"]), 0)
                case.write_bytes(raw.replace(b'"g0":989519', b'"g0":989518'))
                self.assertEqual(p.main(["--check"]), 1)
                self.assertNotEqual(case.read_bytes(), raw)
                self.assertEqual(p.main([]), 0)
                self.assertEqual(case.read_bytes(), raw)
                case.unlink()
                self.assertEqual(p.main(["--check"]), 1)
                extra = target/"other.txt"
                extra.write_bytes(b"untouched")
                self.assertEqual(p.main([]), 1)
                self.assertEqual(extra.read_bytes(), b"untouched")
                self.assertFalse(case.exists())
                self.assertEqual((parent/"index.html").read_bytes(), b"Portal\n")


if __name__ == "__main__":
    unittest.main()
