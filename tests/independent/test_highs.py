"""Regression for SciPy/HiGHS process-global scheduler initialization (Q-001)."""
from pathlib import Path
import os
import subprocess
import sys

PROBE = """
from pathlib import Path
import warnings
from retail_lab.doctor import doctor
from scipy.optimize import milp, LinearConstraint
assert doctor(Path.cwd()) == 0
with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message="Unrecognized options detected: .*threads.*")
    answer = milp([-1., -2.], integrality=1,
                  constraints=LinearConstraint([[1, 1]], 0, 1), options={'threads': 1})
assert answer.success, (answer.status, answer.message)
assert answer.fun == -2.
"""


def test_doctor_and_solver_in_fresh_process():
    root = Path(__file__).resolve().parents[2]
    process = subprocess.run([sys.executable, "-c", PROBE], cwd=root, text=True,
                             capture_output=True, timeout=30,
                             env=dict(os.environ, PYTHONPATH=str(root / "src"),
                                      MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
                                      OPENBLAS_NUM_THREADS="1", PYTHONUTF8="1"))
    assert process.returncode == 0, process.stdout + process.stderr
