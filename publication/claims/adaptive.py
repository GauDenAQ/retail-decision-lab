"""Check candidate-minus-reference, always pairing scenarios inside each seed."""

from collections import defaultdict
import json
from statistics import mean

from . import close, digest, lf, read, replacement, require, signed_plan, table
from .cohorts import FIVE, SCENES, adjusted, compact
from .statistics import compare


def cluster(case):
    cand = [case[scene]["candidate"] for scene in SCENES]
    ref = [case[scene]["reference"] for scene in SCENES]
    return mean(a - b for a, b in zip(cand, ref, strict=True)), min(cand) - min(ref)


def excluded_deposits(initial, qa):
    incident = read("pilots/round1/failure.json")
    diag = read("pilots/round1/diagnostic.json")
    require(
        incident["checked"] == 186
        and incident["state"] == "STOPPED"
        and initial["deposits"][62] == incident["seed"] == diag["seed"] == 135912259,
        "P03 old sample",
    )
    old, _, better, _ = diag["trials"]
    attempt = qa["excluded_initial_deposits"]
    close(attempt["reference"], old["evaluated_objective"], "P03 rejected solution")
    gap = attempt["challenger"] - old["evaluated_objective"]
    require(
        0 < gap < better["evaluated_objective"] - old["evaluated_objective"]
        and old["mip_gap"] == 0
        and old["status"] == 0
        and attempt["rejected"],
        "P03 gap",
    )
    close(-old["mip_dual_bound"], better["evaluated_objective"], "P03 better solution")
    return dict(
        discarded=incident["checked"],
        reported_gap=0,
        feasible_improvement_k=round(gap, 6),
        diagnostic_improvement_k=round(
            better["evaluated_objective"] - old["evaluated_objective"], 6
        ),
    )


def adaptive():
    baseline = signed_plan("pilots/round1/pilot-plan.json", "pilots/plan.sha256")
    plan = signed_plan("adaptive/pilot-plan.json", "pilots/plan-2.sha256")
    replacement(baseline, plan, FIVE, "deposits")
    summary = read("adaptive/summary.json")
    qa = read("quality/crosscheck/verified.json")
    old = excluded_deposits(baseline, qa)
    require(
        qa["plan_sha256"] == digest(lf("adaptive/pilot-plan.json")),
        "Adaptive reviewed plan",
    )
    require(
        qa["complete"]
        and qa["records"] == 1500
        and qa["scores"] == summary["rows"] == 8700
        and qa["clusters"] == 500
        and qa["max_abs_score_error"] < 1e-7,
        "Adaptive scope",
    )
    require(
        lf("docs/adaptive/observations.csv") == lf("adaptive/observations.csv")
        and lf("docs/adaptive/summary.json") == lf("adaptive/summary.json"),
        "adaptive web",
    )
    raw = table("adaptive/observations.csv", summary["observations_sha256"], 8700)
    cases = defaultdict(dict)
    stamps = {}
    for row in raw:
        k, s, c, m = row["study"], int(row["seed"]), row["scenario"], row["method"]
        role = m if m in ("candidate", "reference") else "alternative"
        require(
            k in FIVE
            and s in plan[k]
            and c in SCENES
            and row["role"] == role
            and m not in cases[k, s, c]
            and row["violations"] == "0",
            "Adaptive pairing",
        )
        require(
            stamps.setdefault((k, s, c), row["sha256"]) == row["sha256"],
            "Adaptive mixed record",
        )
        cases[k, s, c][m] = float(row["score"])
    require(len(cases) == len(set(stamps.values())) == 1500, "Adaptive unique cases")
    result, primary = {}, {}
    for k in FIVE:
        study = summary["studies"][k]
        prior = qa["studies"][k]
        identities = [[k, s, c, stamps[k, s, c]] for s in plan[k] for c in SCENES]
        require(
            digest(json.dumps(identities, separators=(",", ":")).encode())
            == prior["content_hash"],
            k + " reviewed records",
        )
        panels = {s: {c: cases[k, s, c] for c in SCENES} for s in plan[k]}
        equal, worst = zip(*(cluster(panels[s]) for s in plan[k]))
        primary[k] = compare(equal, study["primary"], k + " primary")
        lower = compare(worst, study["worst"], k + " worst")
        close(primary[k]["mean"], prior["primary"]["mean"], k + " QA")
        close(lower["mean"], prior["worst"]["mean"], k + " QA worst")
        result[k] = dict(
            unit=study["unit"],
            primary=compact(primary[k]),
            worst=compact(lower),
            smallest_seed=plan[k][equal.index(min(equal))],
        )

        for c in SCENES:
            saved = study["scenarios"][c]
            trial = prior["scenarios"][c]
            rows = [p[c] for p in panels.values()]
            require(
                all(row.keys() == saved["means"].keys() for row in rows),
                "missing comparator",
            )
            for method, posted in saved["means"].items():
                local = mean(r[method] for r in rows)
                close(local, posted, k + " mean")
                close(local, trial["means"][method], k + " QA mean")
                count = sum(r[method] < 0 for r in rows)
                require(
                    count
                    == saved["indicators"][method]["negative_scores"]
                    == trial["negative_scores"][method],
                    "negative scores",
                )
                if method != "candidate":
                    compare(
                        [r["candidate"] - r[method] for r in rows],
                        saved["paired"][method],
                        k + " " + c + " " + method,
                    )
            result[k][c] = dict(
                mean=round(mean(r["candidate"] - r["reference"] for r in rows), 6),
                negative=[
                    sum(r[name] < 0 for r in rows)
                    for name in ("candidate", "reference")
                ],
            )
    result["holm_p"] = adjusted(primary, summary["studies"])
    require(
        all(result["holm_p"][k] < 0.05 for k in FIVE)
        and [k for k in FIVE if primary[k]["mean"] < 0] == ["pricing"],
        "Adaptive decisions",
    )
    for m in ("candidate", "reference", "fixed_10"):
        rate = summary["studies"]["reserves"]["scenarios"]["shift"]["indicators"][m][
            "mean"
        ]["over_count"]
        audited = qa["studies"]["reserves"]["scenarios"]["shift"]["indicators"][m][
            "over_count"
        ]
        close(rate, audited, "P04 revisions")
        result["reserves"]["shift"][m + "_breaches_aggregate"] = round(rate * 100)
    return dict(
        seeds=500,
        cases=len(cases),
        scores_in_csv=len(raw),
        old_deposits=old,
        studies=result,
    )
