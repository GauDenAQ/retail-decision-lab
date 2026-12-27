"""Probe mismatches on in-memory copies. No output or extra experiments."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from unittest import TestCase, main
from unittest.mock import patch

from commercial.atm_review import check as c


class Gate(TestCase):
    def test_rounding_does_not_depend_on_callers_context(self):
        from decimal import localcontext, Inexact, ROUND_UP
        original = c.check()
        with localcontext() as ctx:
            ctx.prec = 5
            ctx.rounding = ROUND_UP
            ctx.traps[Inexact] = True
            self.assertEqual(c.check(), original)
            self.assertEqual(ctx.prec, 5)
            self.assertTrue(ctx.traps[Inexact])

    def test_integer_boundary_and_rounding(self):
        self.assertTrue(c.served_enough(49,50))
        self.assertFalse(c.served_enough(97999,100000))  # 98.00% on a two-decimal screen
        for pair in [(1,0),(0,0),(6,5),(-1,10),(True,1),(49.0,50)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                c.served_enough(*pair)

    def test_all_directions_and_zero_violations(self):
        counts = dict(base=29,shift=29,reversal=29)
        self.assertTrue(c.eligible(counts,0))
        self.assertFalse(c.eligible(counts,1))
        # Pooled service across directions would pass. One direction fails.
        self.assertFalse(c.eligible(dict(base=32,shift=32,reversal=28),0))
        for bad in [dict(base=29),dict(counts,base=True),dict(counts,shift=33),dict(counts,shift=-1)]:
            with self.subTest(counts=bad), self.assertRaises(ValueError):
                c.eligible(bad,0)

    def test_tampered_public_file(self):
        original = Path.read_bytes
        for suffix,old,new in (("observations.csv",b"11683",b"11684"),
                               ("sample.json",b"11683",b"11684"),
                               ("P13.json",b"48557",b"48558")):
            def edited(path):
                raw = original(path)
                if path.name == suffix:
                    self.assertIn(old,raw)
                    return raw.replace(old,new,1)
                return raw
            with self.subTest(name=suffix), patch.object(Path,"read_bytes",edited):
                with self.assertRaisesRegex(ValueError, "Dấu tệp sai"):
                    c.inputs()

    def test_missing_evidence(self):
        with patch.object(Path,"is_file",return_value=False), redirect_stderr(StringIO()) as err:
            self.assertEqual(c.main(["--check"]),2)
            self.assertIn("Không đủ bằng chứng",err.getvalue())

    def test_links(self):
        links = re.findall(r"\]\(([^)]+)\)",c.README.read_text(encoding="utf-8"))
        self.assertGreater(len(links),10)
        for href in links:
            target = (c.README.parent/href).resolve()
            self.assertTrue(target.is_relative_to(c.ROOT) and target.is_file(),href)


class Case(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.Facts()

    def setUp(self):
        memo = patch.object(c,"Facts",return_value=self.data)
        memo.start()
        self.addCleanup(memo.stop)

    def test_valid_evidence_and_stop_are_compatible(self):
        for args,code in ((["--check"],0),([],3)):
            with self.subTest(args=args), redirect_stdout(StringIO()) as output:
                self.assertEqual(c.main(args),code)
                result = json.loads(output.getvalue())
                self.assertEqual(result["decision"],"DỪNG Ở DIỄN TẬP")
                self.assertEqual(result["cleared"],0)
                self.assertEqual(result["best_minimum"],23)
                self.assertEqual(result["primary"]["common"],19)
                self.assertEqual(result["primary"]["passed"],dict(base=26,reversal=23,shift=32))
                self.assertEqual(result["primary"]["weak_on_pass"]["reversal"],23)
                self.assertEqual(result["example"]["machine65"],[57,77])
                self.assertEqual(result["example"]["network"],[11453,11683])
                self.assertEqual(result["original_delta_k"],[-4383.4,1822.8])
                self.assertEqual(result["operating_delta_k_A_minus_B_J"]["reversal"],[2647,-271.46875])

    def test_met_flag_rechecked(self):
        with patch.dict(self.data.cards[c.H,c.W][0],met=False):
            with self.assertRaisesRegex(ValueError,"Nhãn đạt"):
                c.analyse(self.data)

    def test_machine_mismatch(self):
        obj,_ = c.inputs()
        for key in (c.W,c.X):
            obj["cases"][key]["days"][12][6] -= 1
        with self.assertRaisesRegex(ValueError,"Sổ máy 65"):
            c.example(self.data,obj)

    def test_stale_instructions_or_table(self):
        original = c.README.read_text(encoding="utf-8")
        for old,new in (("−271,47","+271,47"),("**57/77 bó**","**76/77 bó**")):
            self.assertIn(old,original)
            with self.subTest(value=old), patch.object(Path,"read_text",return_value=original.replace(old,new)), \
                    redirect_stderr(StringIO()), redirect_stdout(StringIO()) as out:
                self.assertEqual(c.main(["--check"]),2)
                self.assertEqual(out.getvalue(),"")


if __name__ == "__main__":
    main()
