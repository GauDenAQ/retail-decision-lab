"""Copy only the learner brief and grader. Reference implementation stays separate."""

import shutil

from .engine import ROOT, new_run


def prepare(pid):
    if pid != "P01":
        raise ValueError("Only P01 has an executable student kit")
    folder = new_run("exercise") / "P01"
    shutil.copytree(
        ROOT / "training" / "starter", folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
    )
    print("Sửa", (folder / "student.py").relative_to(ROOT))
    print("python", (folder / "grade.py").relative_to(ROOT))
    return 0
