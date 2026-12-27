"""Isolated predeclared regression case. This is not part of a confirmation sample."""

import json
from pathlib import Path
import warnings

import numpy as np
from scipy import __version__
from scipy.optimize import Bounds, LinearConstraint, milp

from pilots.deposits import planner, validator
from retail_lab import DISCLAIMER

from . import api, solver

INCIDENT = 135912259


def compare_legacy(prog, disable):
    """Replicate the published MILP matrix, recording primal and dual separately."""
    selected = np.flatnonzero(
        (prog.raw.max(axis=0) > 0) & (prog.use <= prog.limits[:, None]).all(axis=0)
    )
    k = len(selected)
    h = len(prog.quota)
    ncurves = len(prog.price)
    matrix = np.zeros((16 + h + ncurves, k + h + 1))
    for j, col in enumerate(selected):
        matrix[prog.labels[col][0], j] = 1
    matrix[12:16, :k] = prog.use[:, selected] / prog.limits[:, None]
    matrix[16 : 16 + h, :k] = prog.volume[:, selected]
    matrix[16 : 16 + h, k:-1] = -np.eye(h)
    matrix[-ncurves:, :k] = -prog.raw[:, selected]
    matrix[-ncurves:, k:-1] = prog.price
    matrix[-ncurves:, -1] = 1.0
    rhs = np.r_[np.ones(16), prog.quota, np.zeros(ncurves)]
    lower = np.r_[np.zeros(k + h), -np.inf]
    upper = np.r_[np.ones(k), np.full(h + 1, np.inf)]
    opts = dict(
        threads=1,
        primal_feasibility_tolerance=1e-9,
        dual_feasibility_tolerance=1e-9,
        mip_rel_gap=0.0,
        mip_abs_gap=1e-7,
        mip_feasibility_tolerance=1e-9,
        node_limit=50000,
    )
    if disable:
        opts["presolve"] = False
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="Unrecognized options detected: .*threads.*"
        )
        mip = milp(
            np.r_[np.zeros(k + h), -1.0],
            integrality=np.r_[np.ones(k), np.zeros(h + 1)],
            bounds=Bounds(lower, upper),
            constraints=LinearConstraint(matrix, -np.inf, rhs),
            options=opts,
        )
    if not mip.success or mip.x is None:
        raise ArithmeticError("Diagnostic MILP did not return a solution")
    cols = selected[mip.x[:k] > 0.5].tolist()
    return dict(
        solver_success=bool(mip.success),
        status=int(mip.status),
        nodes=int(mip.mip_node_count),
        reported_gap=float(mip.mip_gap),
        incumbent_k=-float(mip.fun),
        bound_k=-float(mip.mip_dual_bound),
        recomputed_k=prog.score(cols),
        feasible=prog.feasible(cols),
        columns=cols,
    )


def incident():
    _, q, _ = validator._rebuild(INCIDENT)
    data = {}
    for robust in (False, True):
        name = "candidate" if robust else "reference"
        p = planner.build(q, curves=robust, common=robust)
        verifier = validator.Witness(q, robust)
        previous, old_cert = planner.optimize(p)
        first = compare_legacy(p, False)
        if first["columns"] != previous:
            raise ArithmeticError("Diagnostic and original profiles disagree")
        try:
            verifier.verify_bound(
                old_cert, verifier.value([p.labels[i] for i in previous])
            )
            rejection = None
        except ValueError as exc:
            rejection = str(exc)
        selected, cert, work = solver.solve(p)
        keys = [p.labels[i] for i in selected]
        value = verifier.value(keys)
        if not verifier.fits(keys) or abs(value - p.score(selected)) > solver.GUARD:
            raise ArithmeticError("Independent objective discrepancy")
        nodes, leaves = verifier.verify_bound(cert, value)
        data[name] = dict(
            original=first,
            original_rejection=rejection,
            presolve_off=compare_legacy(p, True),
            price_join=dict(
                objective_k=p.score(selected),
                columns=selected,
                groups=keys,
                work=work,
                original_audit_nodes=nodes,
                original_audit_leaves=leaves,
            ),
            objective_change_k=p.score(selected) - p.score(previous),
        )
    result = api.run(INCIDENT, "base")
    errors = api.audit(result)
    if errors:
        raise ArithmeticError(errors)
    return dict(
        disclaimer=DISCLAIMER,
        stage="quarantined_regression",
        seed=INCIDENT,
        scenario="base",
        scipy=__version__,
        planning_objectives_only=True,
        original_audit=errors,
        programs=data,
    )


if __name__ == "__main__":
    report = incident()
    Path(__file__).with_name("incident.json").write_text(
        json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(DISCLAIMER)
    for key, value in report["programs"].items():
        print(key, value["objective_change_k"])
