import subprocess
import sys
from shutil import copyfile, copytree

from retail_lab.engine import ROOT


def test_student_and_reference(tmp_path):
    for name, valid in [("Bài nộp trống", False), ("Lời giải đúng", True)]:
        dest = copytree(ROOT / "training/starter", tmp_path / name)
        if valid:
            copyfile(ROOT / "training/answers/p01.py", dest / "student.py")
        proc = subprocess.run(
            [sys.executable, "-B", "grade.py"], cwd=dest, capture_output=True, text=True, timeout=10
        )
        assert proc.returncode == (0 if valid else 1), proc.stderr
        assert ("30/30 passed" in proc.stdout) == valid
