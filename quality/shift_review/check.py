"""Review outputs use the same fixed decisions, never re-optimize on realized outcomes."""
import csv
import io
import json
import zipfile
from fractions import Fraction

from . import DEV, HERE, NOTICE, SCENES, UNIT, identical, require
from .audit import check
from .panel import load, measurements, read, record, replay, sha

LOCK = "f5ab6de45225bb7fbedc9c6d37a999f104bfeb2624f0b6265498ef87cf0aa59c"


def rounded(x):
    if isinstance(x,dict):
        return {k:rounded(v) for k,v in x.items()}
    if isinstance(x,list):
        return [rounded(v) for v in x]
    if isinstance(x,(Fraction,float)):
        return round(float(x),6)
    return x


def risk_report(results):
    """Keep modeled means and realized deltas in separate columns."""
    rows = []
    for seed in DEV:
        risk = results["risk"][seed]
        signal = results["predicted"][seed,"slowdown"]
        identical({k:str(v) for k,v in signal.items()},
                  {k:str(v) for k,v in results["predicted"][seed,"cluster"].items()}, "paired prior")
        def score(scene):
            pair = results["panel"][seed,scene]
            return pair["candidate"]["score"] - pair["reference"]["score"]
        row = dict(seed=seed, independent_mean=signal["independent"], common_mean=risk["mean"],
                   slowdown_realized=score("slowdown"),cluster_realized=score("cluster"),
                   p_loss=risk["loss"],p_tie=risk["tie"],p_win=risk["win"],
                   mean_shortfall=risk["downside"],minimum=risk["minimum"],maximum=risk["maximum"])
        require(row["p_loss"]+row["p_tie"]+row["p_win"]==1, "probabilities")
        rows.append(row)
    summary = {k:sum(r[k] for r in rows)/len(rows) for k in
               ("independent_mean","common_mean","p_loss","p_tie","p_win","mean_shortfall")}
    summary["reversals"] = [r["seed"] for r in rows if r["independent_mean"]>0>r["common_mean"]]
    summary["p_loss_above_half"] = [r["seed"] for r in rows if r["p_loss"]>Fraction(1,2)]
    summary["positive_mean_p_loss_above_half"] = [
        r["seed"] for r in rows if r["p_loss"]>Fraction(1,2) and r["common_mean"]>0]
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table,fieldnames=list(rows[0])+["unit","notice"],lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k:round(float(v),9) if isinstance(v,Fraction) else v for k,v in row.items()}
                        | dict(unit=UNIT,notice=NOTICE))
    return summary,table.getvalue().encode("utf-8")


def build():
    data, fingerprint = load()
    require(fingerprint==LOCK, "not the reviewed development manifest")
    metrics = measurements(data["timings.csv"])
    testing = replay(data)
    risk, table = risk_report(testing)
    from .posthoc import verify
    appendix = verify(testing,sha(data["records.zip"]))
    scenes = {}
    for scene in SCENES:
        result = testing["statistics"][scene]
        pairs = result["candidate_minus"]
        panels = [testing["panel"][s,scene] for s in DEV]
        winners = [o["candidate"]["score"]>o["reference"]["score"] for o in panels]
        def increased(field):
            return sum(w and o["candidate"][field]>o["reference"][field]
                       for w,o in zip(winners,panels,strict=True))
        scenes[scene] = dict(
            paired=pairs["reference"], mean_minus={name:pair["mean"] for name,pair in pairs.items()},
            from_screening=result["screen_minus_reference"]["mean"],
            mean_without_fee={k:v["mean"] for k,v in result["waived"].items()},
            bound_met={k:v["bound_met"] for k,v in result["policies"].items()},
            expected_delta=sum(testing["predicted"][s,scene]["independent"] for s in DEV)/len(DEV),
            nominal_delta=result["nominal_difference"]["mean"],
            wins_with_more_queued=increased("queued"), wins_with_more_guarded=increased("guarded"),
        )
    report = rounded(dict(notice=NOTICE,unit=UNIT,manifest_sha256=fingerprint,
                          risk_table_sha256=sha(table),archive_timings=metrics,
                          counts=testing["counts"],solvers=testing["solver_status"],
                          scenarios=scenes,cluster_post_hoc=risk))
    return ((json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
            .encode("utf-8"),table,appendix)


def validate():
    computed, risk, appendix = build()
    identical(appendix,json.loads(read(HERE/"appointments.json")),"fixed appointment cohort")
    require(read(HERE/"cluster.csv")==risk,"risk output")
    require(read(HERE/"findings.json")==computed,"review findings")
    return json.loads(computed)


def case(seed,scene):
    require(seed in DEV and scene in SCENES,"public development only")
    data,fingerprint = load()
    require(fingerprint==LOCK, "not the reviewed development manifest")
    with zipfile.ZipFile(io.BytesIO(data["records.zip"])) as z:
        obj = record(z.read(f"small-{seed}-{scene}.json"))
    identical([seed,scene,"small"],[obj["seed"],obj["scenario"],obj["profile"]],"record id")
    report = check(obj)
    current, other = (report["actual"][k] for k in ("candidate","reference"))
    def view(r):
        return {k:r[k] for k in ("worker","start","end","reason","net")}
    changed = [dict(id=a["id"],candidate=view(a),reference=view(b),delta=a["net"]-b["net"])
               for a,b in zip(current["items"],other["items"],strict=True) if a["net"] != b["net"]]
    stats = dict(seed=seed,scenario=scene,unit=UNIT,notice=NOTICE,
                 independent_mean=float(report["independent"]["candidate"]-report["independent"]["reference"]),
                 realized=current["score"]-other["score"],net_changes=changed)
    if scene=="cluster":
        from .oracle import paired_cluster
        from .ledger import Shift
        schedules = obj["decisions"]
        stats["conditional"] = paired_cluster(Shift(obj["problem"]),schedules["candidate"]["routes"],
                                               schedules["reference"]["routes"])
    return rounded(stats)

