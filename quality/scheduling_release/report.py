"""One row per original v3 input. Keep public ceilings and post-hoc optima separate."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN
import csv
import io
import re

from quality.components_review.certificate import stamp

from . import EXPECTED, HERE, NOTICE, UNIT, V1, digest, dump, must
from .sources import PIN, checked_inputs, historical, identity, pinned

RECOVERED = "7c1dcf8b98fe6f101db02e4f5bcdf1d9b659eccadcae33ae478ab7660cadbd0b"
METHODS = ("v0","v1","v2","v3")
CSV = HERE/"comparison.csv"
SUMMARY = HERE/"summary.json"


def natural(data, indexed, i, row):
    review = data["market"]["markets"][i]
    must(identity(review)==identity(row), "Campaign not paired")
    for method in ("v0","v2","v3"):
        for field in ("score","ceiling"):
            must(type(review[method][field]) is int and review[method][field]==row[method][field],
                 "Campaign ledger mismatch")
    plan = row["v3"]
    if plan["certificate"]!="open":
        must(plan["upper"]==plan["score"], "Unproved closed campaign")
        return plan["score"],"v3_bound",None
    label = "-".join(map(str,identity(row)))
    must(label not in indexed,"Residual repeated")
    indexed.add(label)
    check = data["final"]["checks"][label]
    proof = data["final"]["proofs"][label]
    start = data["starting"]["cases"][label]["plan"]
    must(stamp(start)==plan["plan_sha256"],"Residual baseline")
    optimum = check["score"]
    must(type(optimum) is int and type(check["upper"]) is int
         and check["baseline"]==plan["score"]==start["score"]
         and check["upper"]==optimum==proof["score"]
         and check["delta"]==optimum-start["score"]>=0,"Residual optimum")
    improved = check["delta"]>0
    must(type(check["changed"]) is int and (check["changed"]>0)==improved
         and (proof["rows"] is not None)==improved,"Residual movements")
    after = dict(start, rows=proof["rows"] if improved else start["rows"], score=optimum,
                 strategy="posthoc", status="BOUND_MET" if optimum==plan["ceiling"] else "FEASIBLE")
    must(stamp(after)==check["plan"],"Residual plan digest")
    return optimum,"residual",check["changed"]


def controls(row, known, mixed, proofs):
    plan = row["v3"]
    if row["profile"]=="mixed":
        seed = row["seed"]
        check,proof = mixed.pop(seed),proofs.pop(str(seed))
        must(proof["problem"]==row["problem_sha256"] and check["exact"] is True
             and row["known_optimum"] is None and check["v3"]==plan["score"]
             and check["score"]==proof["score"]==proof["upper"]==check["upper"]
             and check["advantage"]==check["score"]-plan["score"],"Mixed certificate")
        return check["score"],"mixed_tree",None
    check = known.pop(identity(row))
    must(type(row["known_optimum"]) is int and check["exact"]==row["known_optimum"]
         and check["gap"]==check["exact"]-plan["score"]
         and check["proved"] is (plan["upper"]==plan["score"]), "Control optimum")
    return check["exact"],"control",None


def make_row(row, first, i, outcome):
    optimum, source, moved = outcome
    must(first["problem_sha256"]==row["problem_sha256"]
         and first["record_sha256"]==row["v2"]["record_sha256"]
         and type(first["plan_sha256"]) is str
         and re.fullmatch(r"[0-9a-f]{64}", first["plan_sha256"]),"Unpaired v1")
    must(type(optimum) is int, "Optimum type")
    plans = {m:first if m=="v1" else row[m] for m in METHODS}
    must(all(type(x[k]) is int for x in plans.values() for k in ("score","ceiling")), "Score type")
    for name, x in plans.items():
        public = "BOUND_MET" if x["score"]==x["ceiling"] else "FEASIBLE"
        must(x["status"]==public,"Public label")
        upper = x["upper"] if name in ("v2","v3") else x["ceiling"]
        must(type(upper) is int and x["score"]<=optimum<=upper<=x["ceiling"],"Invalid interval")
    must(first["score"]<=row["v2"]["score"], "v1 exceeds portfolio")
    if row["v2"]["winner"]=="v1":
        must(first["score"]==row["v2"]["score"],"Winner mismatch")
    plan = row["v3"]
    closed = plan["upper"]==plan["score"]
    must((plan["certificate"]!="open")==closed,"Unproved claim")
    return dict(source_row=i+1,panel="campaign" if i<30 else "constructed",
                profile=row["profile"],seed=row["seed"],case=row["case"],
                clients=row["n"],offers=row["offers"],staff=row["staff"],
                **{k+"_"+m:x[k] for k in ("score","ceiling","status") for m,x in plans.items()},
                upper_v2=row["v2"]["upper"],upper_v3=plan["upper"],
                proof_v3=plan["certificate"],upper_gap_v3=plan["upper"]-plan["score"],
                exact_score=optimum,exact_source=source,loss_v3=optimum-plan["score"],
                changed_clients=moved,
                **{"seconds_"+m:row["seconds"][m] for m in ("v0","v2","v3")},
                problem_sha256=row["problem_sha256"],unit=UNIT,notice=NOTICE)


def join(data, recovered):
    rows = data["main"]["rows"]
    review = data["review"]
    must(recovered["disclaimer"]==NOTICE and recovered["unit"]==UNIT
         and recovered["development_sha256"]==EXPECTED
         and recovered["recover_sha256"]==digest(HERE/"recover.py"), "Recovered scope")
    must(len(data["market"]["markets"])==30 and len(rows)==review["observations"]==63,
         "Panel size")
    known = {(k["family"],k["seed"],k["case"]):k for k in review["known"]}
    mixed = {k["seed"]:k for k in review["mixed"]}
    proofs = dict(review["proofs"])
    must(len(known)==len(review["known"])==28 and len(mixed)==len(review["mixed"])==5,
         "Duplicate control")
    checked = set()
    output = []
    for i,(r,f) in enumerate(zip(rows,recovered["rows"],strict=True)):
        score = (natural(data,checked,i,r) if i<30 else controls(r,known,mixed,proofs))
        output.append(make_row(r,f,i,score))
    must(not known and not mixed and not proofs, "Unused control")
    must(len(checked)==6 and checked==set(data["final"]["checks"])==set(data["final"]["proofs"])
         ==set(data["starting"]["cases"]), "Residual coverage")
    must(len({r["problem_sha256"] for r in output})==63, "Repeated problem")
    return output


def seconds(rows, method):
    total = sum(Decimal(str(row["seconds_"+method])) for row in rows)
    return float(total.quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN))


def progress(rows):
    proof = Counter(x["proof_v3"] for x in rows)
    public = sum(x["status_v3"]=="BOUND_MET" for x in rows)
    auxiliary = sum(x["status_v3"]!="BOUND_MET" and x["proof_v3"]!="open" for x in rows)
    later = sum(x["proof_v3"]=="open" and x["loss_v3"]==0 for x in rows)
    better = sum(x["loss_v3"]>0 for x in rows)
    must(public+auxiliary+later+better==len(rows), "Overlapping groups")
    return dict(n=len(rows),contract_v3=public,auxiliary_only_v3=auxiliary,
                certificates=dict(proof),opened=proof["open"],later_equal=later,
                later_better=better,remaining_unknown=len(rows)-public-auxiliary-later-better,
                hits={m:sum(x["score_"+m]==x["exact_score"] for x in rows) for m in METHODS},
                seconds={m:seconds(rows,m) for m in ("v0","v2","v3")},
                vs_v2={key:sum(sign(x["score_v3"]-x["score_v2"]) for x in rows)
                       for key,sign in (("wins",lambda x:x>0),("ties",lambda x:x==0),
                                        ("losses",lambda x:x<0))})


def build():
    data = checked_inputs()
    recovered = pinned(V1, RECOVERED)
    rows = join(data,recovered)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer,fieldnames=tuple(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    stats = dict(disclaimer=NOTICE,unit=UNIT,development_sha256=EXPECTED,
                 inputs_sha256=PIN,v1_sha256=RECOVERED,history=historical(data),
                 campaign=progress(rows[:30]),constructed=progress(rows[30:]),
                 partition=progress(rows))
    # Do not pool effectiveness or time across the operational and constructed panels.
    for key in ("vs_v2","seconds","hits"):
        del stats["partition"][key]
    return {CSV:buffer.getvalue().encode(),SUMMARY:dump(stats)}

