"""Independent checks. The --check mode reuses integer trees, not a MILP status."""

# ruff: noqa: E402

import argparse
import json
import os

for env in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[env] = "1"

from research.portfolio_components import cases

from . import NOTICE, certificate, controls, panel, probes
from .oracle import need

EVIDENCE = panel.HERE / "evidence.json"


def controls_review(rows, old=None):
    """All generated problems carry hashes. Only the 5 mixed require a new tree."""
    known = []
    proofs = {}
    mixed = []
    if old is not None:
        need(set(old) == {str(s) for s in range(7601, 7606)}, "Mixed grid")
    for r, (family, name, seed, p, label) in zip(rows, cases.panels(), strict=True):
        need((family, name, seed) == (r["profile"], r["case"], r["seed"]), "Control identity")
        need(
            (p["n"], len(p["staff"]), len(p["offers"])) == (r["n"], r["staff"], r["offers"]),
            "Control dimensions",
        )
        need(certificate.stamp(p) == r["problem_sha256"], "Control problem digest")
        need(r["known_optimum"] == label, "Control label")
        current = r["v3"]["score"]
        if family == "mixed":
            need(label is None, "Expected no prior label")
            if old is None:
                from .mixed import build

                proof = build(p)
            else:
                proof = old[str(seed)]
            verdict = certificate.verify(p, proof)
            mixed.append(
                dict(seed=seed, v3=current, advantage=verdict["score"] - current, **verdict)
            )
            proofs[str(seed)] = proof
            lo, hi = proof["score"], proof["upper"]
        else:
            opt = controls.exact_control(p, family, name)
            need(type(r["known_optimum"]) is int and opt == label, f"Disputed optimum {name}")
            known.append(
                dict(
                    family=family,
                    case=name,
                    seed=seed,
                    exact=opt,
                    gap=opt - current,
                    proved=current == r["v3"]["upper"],
                )
            )
            lo = hi = opt
        for method in panel.METHODS:
            need(
                r[method]["score"] <= hi and lo <= r[method]["upper"],
                f"Bound failure {name} {seed}",
            )
    need(len(known) == 28 and len(mixed) == 5, "Control grid")
    return dict(known=known, mixed=mixed, proofs=proofs)


def run(old=None):
    report = panel.read(panel.REPORT)
    before = panel.fingerprint(report)
    tables = panel.check_panel(report)
    findings = controls_review(report["rows"][30:], old)
    challenges = dict(
        tiny=probes.tiny(),
        cash=probes.joins(),
        traps=probes.stresses(),
        real_entry=probes.end_to_end(),
    )
    need(panel.fingerprint(panel.read(panel.REPORT)) == before, "Sources changed during review")
    return dict(
        disclaimer=NOTICE,
        unit=panel.UNITS,
        versions=report["versions"],
        sources=before,
        observations=63,
        summary_digest=certificate.stamp(tables),
        challenges=challenges,
        **findings,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="Build the first reviewed copy once.")
    group.add_argument(
        "--check", action="store_true", help="Recheck all numeric claims and saved proofs."
    )
    group.add_argument(
        "--rebuild", action="store_true", help="Search for new trees in memory only."
    )
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if args.write and EVIDENCE.exists():
        raise FileExistsError("The review has already been recorded")
    old = panel.read(EVIDENCE) if args.check else None
    data = run(old["proofs"] if old is not None else None)
    if args.check:
        need(certificate.stamp(data) == certificate.stamp(old), "Evidence changed")
    elif args.write:
        with EVIDENCE.open("x", encoding="utf-8", newline="\n") as file:
            json.dump(
                data,
                file,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            )
            file.write("\n")
    print("Checked", data["observations"], "rows.")
    print("Controls matched", sum(k["gap"] == 0 for k in data["known"]), "/", len(data["known"]))
    print("Mixed", json.dumps(data["mixed"], ensure_ascii=False))
    print("Challenges", json.dumps(data["challenges"], ensure_ascii=False))


if __name__ == "__main__":
    main()
