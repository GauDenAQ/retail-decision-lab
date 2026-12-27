"""Process-only launcher when a portable Python ignores the current working directory."""
from pathlib import Path
import os
import runpy
import sys

if __name__=="__main__":
    root = Path(__file__).resolve().parents[2]
    if Path.cwd().resolve()!=root:
        raise SystemExit("Run from repository root")
    for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        os.environ[name]="1"
    sys.path[:0] = [str(root),str(root/"src")]
    sys.stdout.reconfigure(encoding="utf8")
    if sys.argv[1:]==["test"]:
        import pytest
        raise SystemExit(pytest.main(["-p","no:cacheprovider","-q","--tb=short",
                                     str(Path(__file__).parent)]))
    if sys.argv[1:]==["verify"]:
        sys.argv=["cli","verify"]
        runpy.run_module("research.cashback_revision.cli",run_name="__main__",alter_sys=True)
    elif sys.argv[1:]==["extra"]:
        sys.argv=["extra"]
        runpy.run_module("research.cashback_revision.extra",run_name="__main__",alter_sys=True)
    elif sys.argv[1:]==["sample"]:
        sys.argv=["cli","run","5107","reversal"]
        runpy.run_module("research.cashback_revision.cli",run_name="__main__",alter_sys=True)
    else:
        raise SystemExit("Choose test, verify, extra or sample")

