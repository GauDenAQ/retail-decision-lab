"""Recover v1 by reproducing the v2 record digest. Do not borrow timings from other trials."""
import argparse
import os
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[name] = "1"

from dispatch import audit, market, optimizer
from quality.components_review import market as ledger, panel
from research.portfolio_components import cases
from research.portfolio_solver import review, solver

from . import EXPECTED, MAIN, NOTICE, UNIT, V1, compare, digest, dump, must


def extract(problem, source, row):
    expected = row["v2"]
    must(market.stamp(problem)==row["problem_sha256"], "Different problem")
    chosen, record = solver.run(problem, mode="guard", strict=True)
    must(not record["errors"] and market.stamp(chosen)==expected["plan_sha256"]
         and market.stamp(record)==expected["record_sha256"], "Different v2 record")
    review.verify(problem,chosen,record)
    if "v0" in record["solutions"]:
        must(market.stamp(record["solutions"]["v0"])==row["v0"]["plan_sha256"],
             "Different v0 in record")
    plan = record["solutions"]["v1"]
    audit.audit(problem,plan)
    if source is not None:
        market.source_check(problem,source,plan["rows"])
    identity = ledger.evaluate(problem,plan)
    must(market.stamp(problem)==row["problem_sha256"], "Changed problem")
    must(identity["score"] <= expected["score"], "v1 beats strict v2")
    # Only the public v1 ceiling belongs to this plan. Extra checks within v2
    # use other limits, and must not be passed off as standalone v1 results.
    return dict(problem_sha256=row["problem_sha256"], record_sha256=expected["record_sha256"],
                plan_sha256=market.stamp(plan), status=plan["status"], **identity)


def recover():
    must(digest(MAIN)==EXPECTED,"Changed v3 development panel")
    source = panel.read(MAIN)
    panel.check_panel(source)
    before = panel.fingerprint(source)
    rows = source["rows"]
    out = []
    for i in range(0,30,2):
        a,b = rows[i:i+2]
        problem, original = market.eligible(a["seed"],a["profile"])
        must(market.stamp(problem)==a["problem_sha256"], "Development input")
        initial = optimizer.solve(problem)
        must(market.stamp(initial)==a["v0"]["plan_sha256"], "Different v0 prior")
        out.append(extract(problem,original,a))
        revised = ledger.revised(problem,initial["rows"],a["seed"])
        out.append(extract(revised,original,b))
        print(len(out),a["profile"],a["seed"],flush=True)
    for (_,_,_,problem,_),row in zip(cases.panels(),rows[30:],strict=True):
        out.append(extract(problem,None,row))
    must(len(out)==63 and before==panel.fingerprint(panel.read(MAIN)), "Evidence drift")
    return dict(disclaimer=NOTICE,unit=UNIT,development_sha256=EXPECTED,
                recover_sha256=digest(Path(__file__)),rows=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true",help="Create missing evidence exactly once")
    args = parser.parse_args()
    print(NOTICE,flush=True)
    must(not (args.record and V1.exists()),"Evidence already exists")
    result = recover()
    compare(V1,dump(result),record=args.record)
    print("Matched", len(result["rows"]), "v2 archives and v1 plans")


if __name__=="__main__":
    main()

