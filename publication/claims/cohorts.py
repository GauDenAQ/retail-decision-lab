"""Re-pair Studio and Adaptive, preserving the population replacement boundaries."""

from statistics import mean

from . import close, read, replacement, require, signed_plan, table
from .statistics import compare, holm

SIX = ("capital", "portfolio", "queueing", "retention", "inventory", "coordination")
FIVE = ("pricing", "deposits", "reserves", "shifts", "refill")
SCENES = ("base", "shift", "reversal")


def compact(effect):
    return {
        k: round(v, 6) if type(v) is float else v
        for k, v in effect.items()
        if k in ("n", "mean", "wins", "ties", "losses")
    } | dict(ci95=[round(y, 6) for y in effect["ci95"]] if effect.get("ci95") else None)


def adjusted(effects, summary):
    result = holm(effects)
    for study, p in result.items():
        close(p, summary[study]["holm_p"], study + " Holm p", atol=0, rtol=1e-9)
    return {k: float(f"{p:.9g}") for k, p in result.items()}


def studio():
    old = signed_plan("evidence/round1/confirmation-plan.json", "studies/plan.sha256")
    plan = signed_plan("evidence/confirmation-plan.json", "studies/plan-v2.sha256")
    replacement(old, plan, SIX, "coordination")
    interruption = read("evidence/round1/failure.json")
    require(
        interruption["checked"] == 173
        and interruption["state"] == "FAILED"
        and old["coordination"][86] == 1905665684,
        "Studio exclusion",
    )
    reference = read("evidence/summary.json")
    qa = read("quality/decisions/replay.json")
    screen = read("docs/studio/data.json")
    require(
        qa["archive_sha256"] == reference["archive"]["sha256"]
        and qa["records"] == reference["rows"] == 1200
        and qa["scores_recomputed"] == 5200,
        "Studio scope",
    )
    raw = table("evidence/paired.csv", reference["paired_sha256"], 1200)
    entries = {}
    for line in raw:
        k, scene, s = line["study"], line["scenario"], int(line["seed"])
        require(
            k in SIX
            and scene in SCENES[:2]
            and s in plan[k]
            and (k, s, scene) not in entries,
            "Studio pair",
        )
        values = [
            float(line[m])
            for m in (
                "baseline",
                "reference",
                "candidate",
                "delta",
                "solve_s",
                "audit_s",
            )
        ]
        close(values[2] - values[1], values[3], "Studio delta", atol=1e-12)
        require(
            line["code_hash"] == reference["studies"][k]["code_hash"], "Studio version"
        )
        entries[k, s, scene] = (
            [s, scene, *values, line["record_hash"]],
            line["input_hash"],
        )
    result, primary = {}, {}
    total = 0
    for k in SIX:
        src = reference["studies"][k]
        archive = qa["studies"][k]
        total += archive["scores_recomputed"]
        expected = screen["studies"][k]["rows"]
        rendered = [entries[k, s, scene][0] for s in plan[k] for scene in SCENES[:2]]
        require(rendered == expected, k + " web data")
        split = sum(
            entries[k, s, "base"][1] != entries[k, s, "shift"][1] for s in plan[k]
        )
        require(
            split == (100 if k in ("coordination", "queueing") else 0),
            k + " input pairing",
        )
        result[k] = {"different_input_hash": split}
        delta = {}

        for scene in SCENES[:2]:
            rows = [entries[k, s, scene][0] for s in plan[k]]
            summary = src["summary"][scene]
            q = archive["metrics"][scene]
            require(
                set(summary["seeds"]) == set(plan[k]) and summary["violations"] == 0,
                k + " samples",
            )
            for method, i in (("candidate", 4), ("reference", 3), ("baseline", 2)):
                score = mean(r[i] for r in rows)
                close(score, summary["means"][method]["score"], k + " aggregate")
                close(score, q["means"][method], k + " reviewed aggregate")
                for field, observed in q.get(method, {}).items():
                    close(
                        observed,
                        summary["means"][method][field],
                        k + " reviewed " + field,
                    )
            delta[scene] = [r[4] - r[3] for r in rows]
            stats = compare(
                delta[scene], summary["paired"]["reference"], k + " " + scene
            )
            basic = compare(
                [r[4] - r[2] for r in rows],
                summary["paired"]["baseline"],
                k + " baseline",
            )
            close(stats["mean"], q["delta_vs_reference"], k + " QA")
            if scene == "base":
                primary[k] = stats
            result[k][scene] = dict(
                compact(stats),
                vs_baseline=round(basic["mean"], 6),
                negative=sum(r[4] < 0 for r in rows),
                unit=summary["unit"],
            )
            close(
                result[k][scene]["negative"], q["candidate_negative"], k + " negative"
            )
        compare(
            [x - y for x, y in zip(delta["shift"], delta["base"], strict=True)],
            src["shift_effect"],
            k + " shift",
        )
    require(total == 5200, "Studio reviewed scores")
    for scene in SCENES[:2]:
        caps = reference["studies"]["capital"]["summary"][scene]["means"]
        result["capital"][scene]["breaches_aggregate"] = {
            m: round(100 * caps[m]["over_count"]) for m in ("candidate", "reference")
        }
        portfolio = reference["studies"]["portfolio"]["summary"][scene]["means"]
        profit, cvar = (
            portfolio["candidate"][j] - portfolio["reference"][j]
            for j in ("profit", "cvar")
        )
        close(
            profit - 0.45 * cvar,
            result["portfolio"][scene]["mean"],
            "P08 score",
            atol=5e-7,
        )
        result["portfolio"][scene].update(
            profit_delta_aggregate=round(profit, 6), cvar_delta_aggregate=round(cvar, 6)
        )
    shift = reference["studies"]["queueing"]["summary"]["shift"]["means"]
    qa_shift = qa["studies"]["queueing"]["metrics"]["shift"]["means"]
    close(shift["adaptive_edf"]["score"], qa_shift["adaptive_edf"], "P09 reviewed EDF")
    result["queueing"]["shift"].update(
        on_time_aggregate={
            k: round(shift[k]["score"], 2)
            for k in ("baseline", "candidate", "reference", "adaptive_edf")
        },
        vs_edf_aggregate=round(
            shift["candidate"]["score"] - qa_shift["adaptive_edf"], 6
        ),
        long_wait_delta_aggregate=round(
            shift["candidate"]["long_wait_count"]
            - shift["adaptive_edf"]["long_wait_count"],
            6,
        ),
    )
    result["holm_p"] = adjusted(primary, reference["studies"])
    require(
        {k for k in SIX if result["holm_p"][k] < 0.05}
        == {"portfolio", "queueing", "retention", "inventory"},
        "Studio decisions",
    )
    return dict(
        seeds=600,
        cases=len(entries),
        scores_in_csv=3 * len(entries),
        archived_qa_scores=total,
        discarded_coordination=interruption["checked"],
        studies=result,
    )
