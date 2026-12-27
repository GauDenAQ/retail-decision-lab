import unittest
from unittest.mock import patch

from . import build


class TestRosterPage(unittest.TestCase):
    def test_projection(self):
        payload = build.load()
        self.assertEqual([34, 27, 17], payload["early"])
        self.assertEqual(5, len(payload["rows"]))
        self.assertEqual([741, 9, 0, 0], payload["rows"][0][0][0])
        self.assertEqual(build.PAGE.read_text(encoding="utf8"), build.render())

    def test_inline_only(self):
        import re
        page = build.render()
        for tag in ("script", "style"):
            bodies = re.findall(f"<{tag}>(.*?)</{tag}>", page, re.S)
            self.assertEqual(1, len(bodies))
            self.assertIn(f"{tag}-src '{build.digest(bodies[0])}'", page)
        self.assertNotIn(" src=", page)
        self.assertNotIn("@@", page)

    def test_identity(self):
        bogus = dict.fromkeys(build.SOURCES, "0"*64)
        with patch.object(build, "SOURCES", bogus), self.assertRaisesRegex(ValueError, "Source"):
            build.load()

    def test_scope(self):
        with self.assertRaisesRegex(ValueError, "Scope"):
            build.reconcile([], {}, {})
