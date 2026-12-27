"""Reproduce the rejected result with and without presolve, without writing files."""

import lab  # noqa: F401
from pilots.deposits import api, planner
from unittest.mock import patch
from workbench.pilots import DISCLAIMER, versions
import json
from scipy.optimize import milp

print(DISCLAIMER, versions())
trials = []
for presolve in (True, False):

    def diagnostic(*a, **kw):
        kwargs = dict(kw)
        kwargs["options"] = dict(kw["options"], presolve=presolve)
        res = milp(*a, **kwargs)
        trials.append(
            dict(
                presolve=presolve,
                method="reference" if len(trials) % 2 == 0 else "candidate",
                fun=float(res.fun),
                mip_gap=float(res.mip_gap),
                nodes=int(res.mip_node_count),
                mip_dual_bound=float(res.mip_dual_bound),
                status=int(res.status),
            )
        )
        return res

    with patch.object(planner, "milp", diagnostic):
        result = api.run(135912259, "base")
        print(api.audit(result))
    for method in ("reference", "candidate"):
        row = trials[-2 if method == "reference" else -1]
        row["evaluated_objective"] = result["decisions"][method]["objective"]
        row["simulated_score"] = result["methods"][method]["score"]
print(json.dumps(trials))
