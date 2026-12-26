import json
import platform
import shutil
import sys
from importlib.metadata import version
from pathlib import Path

import psutil
from scipy.optimize import LinearConstraint, milp
from threadpoolctl import threadpool_info


def doctor(root: Path) -> int:
    checks = {}
    for line in (root / "requirements.lock").read_text().splitlines():
        name, pin = line.split("==")
        checks[name] = version(name) == pin
    import warnings

    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        result = milp(
            [-1.0, -2.0],
            integrality=1,
            constraints=LinearConstraint([[1, 1]], 0, 1),
            options={"threads": 1},
        )
    checks["highs"] = result.success and abs(float(result.fun) + 2) < 1e-8
    checks["runtime"] = sys.version_info >= (3, 10)
    print(
        json.dumps(
            dict(
                python=platform.python_version(),
                os=platform.system(),
                cores=psutil.cpu_count(),
                available_MiB=psutil.virtual_memory().available // 2**20,
                disk_MiB=shutil.disk_usage(root).free // 2**20,
                threads=[x["num_threads"] for x in threadpool_info()],
                checks=checks,
            ),
            indent=2,
        )
    )
    return int(not all(checks.values()))
