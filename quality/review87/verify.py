"""Read the single withdrawn record locally. No other confirmation data is used."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from .exact import exact_check, require


SNAPSHOT = "14f10de7c62049a9401bbdfa234098a2031254f2cdd12f0108f13bade0e8534f"
ROOT = Path(__file__).resolve().parents[2]


def verify():
    import lab  # noqa: F401
    from studies.coordination.api import run, audit

    raw = (ROOT / "evidence/round1/repro87.json").read_bytes().replace(b"\r\n",b"\n")
    require(sha256(raw).hexdigest() == SNAPSHOT, "Unexpected withdrawn record")
    before = json.loads(raw)
    old_errors = audit(before)
    require(old_errors == ["invalid termination"], "Unexpected previous finding")
    exact = exact_check(before)
    require(exact["matches"], "Better forecast found")
    target = exact["evaluated_forecast"]
    require(before["methods"]["candidate"]["forecast"] == target, "Ledger disagrees")
    after = run(before["seed"], "shift")
    require(not audit(after), "Revised record failed the original audit")
    for key in ("input_hash", "comparator_hash", "decisions", "methods"):
        require(before[key] == after[key], f"Changed {key}")
    old = before["certificate"]
    new = after["certificate"]
    require(old["reason"] == new["reason"] == "solved", "No proof of termination")
    require(old["reported_bound"] - target > 1e-7, "Unable to reproduce original discrepancy")
    require(abs(new["reported_bound"] - target) <= 1e-7, "New bound too far from forecast")
    edited = deepcopy(after)
    edited["certificate"]["reported_bound"] = old["reported_bound"]
    require(audit(edited) == old_errors, "Restored incorrect bound must still fail")
    return dict(
        disclaimer=before["disclaimer"],
        scope="withdrawn coordination round 1, pair 87, shift only",
        unit=before["unit"],
        snapshot_sha256=SNAPSHOT,
        old_audit=old_errors,
        old_bound=old["reported_bound"],
        old_mip_gap=old["reported_bound"] - target,
        new_audit=[],
        new_bound=new["reported_bound"],
        new_mip_gap=new["reported_bound"] - target,
        dual_gap=after["methods"]["candidate"]["absolute_gap"],
        decision_and_methods_unchanged=True,
        old_bound_restored_rejected=True,
        exact_check=exact,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, allow_nan=False, indent=2))
