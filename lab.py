"""Local entry point. No services or credentials needed."""

import os
import sys
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if __name__ == "__main__":
    if sys.argv[1:] == ["doctor"]:
        from retail_lab.doctor import doctor

        raise SystemExit(doctor(ROOT))
    from retail_lab.cli import main

    raise SystemExit(main())
