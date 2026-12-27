"""Static artifact and offline boundary tests, using only Python's standard library."""
import json
import re
import unittest

from .build import COST, HERE, TARGET, NOTICE, compare, payload, read, split


class Appointments(unittest.TestCase):
    def test_checkout_and_locked_digest(self):
        files = payload()
        compare(files)
        self.assertEqual(len(files),6)
        files["app.js"] += b"\n"
        with self.assertRaises(ValueError):
            compare(files)

    def test_signal_split_and_absent_pair(self):
        source = json.loads(read(COST/"cases.json"))
        public, result = split(source)
        self.assertEqual(len(public["menus"]),30)
        self.assertEqual(len(result["results"]),30)
        self.assertNotIn("realized",json.dumps(public))
        self.assertNotIn("cluster",json.dumps(public))
        self.assertNotIn("plans",json.dumps(result))
        pair = next(x for x in source["cases"] if x["scenario"]=="cluster")
        pair["plans"]["candidate"]["I"]["score"] = "0"
        with self.assertRaisesRegex(ValueError,"cùng tín hiệu"):
            split(source)
        source["cases"].remove(pair)
        with self.assertRaises(ValueError):
            split(source)

    def test_local_script_chain_and_links(self):
        page = (TARGET/"index.html").read_text(encoding="utf-8")
        self.assertIn(NOTICE,page)
        ids = re.findall(r'\bid="([^"]+)"',page)
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(re.findall(r'<script defer src="([^"]+)"',page),
                         ["signals.js","model.js","outcomes.js","app.js"])
        for href in re.findall(r'(?:href|src)="([^"]+)"',page):
            if href.startswith("#"):
                self.assertIn(href[1:],ids)
            else:
                self.assertFalse(href.startswith(("/", "http", "file:")))
                path = TARGET/href
                self.assertTrue((path/"index.html" if path.is_dir() else path).is_file())
        for label in re.findall(r'aria-(?:labelledby|describedby|controls)="([^"]+)"',page):
            self.assertIn(label,ids)
        self.assertIn("connect-src 'none'",page)
        self.assertNotRegex(page,r"(?i)\son\w+=|<style\b|<iframe\b|\sstyle=")
        for file in ("app.js","model.js"):
            text = (HERE/file).read_text(encoding="utf-8")
            self.assertNotRegex(text,r"fetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|"
                                     r"sessionStorage|localStorage|document\.cookie|import\s*\(")

    def test_mobile_and_keyboard_hooks(self):
        css = read(TARGET/"app.css").decode("utf-8")
        for token in ("[hidden]",":focus-visible","@media(max-width:520px)",
                      "@media print","overflow:auto"):
            self.assertIn(token,css)
        page = (TARGET/"index.html").read_text(encoding="utf-8")
        self.assertIn('type="number"',page)
        self.assertIn('type="range"',page)
        self.assertIn('id="after" aria-labelledby="observedTitle" hidden',page)
        self.assertIn('aria-expanded="false"',page)


if __name__=="__main__":
    unittest.main()
