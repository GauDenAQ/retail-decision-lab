"""Read old and revised results side by side, excluding reused samples from confirmation."""

import json
from statistics import mean, stdev

from . import close, digest, lf, parse, read, require
from .cohorts import compact
from .statistics import stats


def historical(values, published):
    current = stats(values)
    for key in ("mean", "sd", "n", "wins", "ties", "losses"):
        close(current[key], published[key], key)
    for x, y in zip(current["ci95"], published["ci95"], strict=True):
        close(x, y, "retrospective interval")
    return compact(current)


def customer():
    data = read("research/customer_revision/reused.json")
    require(data["phase"] == "reused", "P05/P11 retrospective")
    journey = data["journey"]
    merchant = data["merchant"]
    for group, scenarios in (
        (merchant, {"cycling", "stable", "switch"}),
        (journey, {"base", "fast", "late_harm", "null"}),
    ):
        rows = group["rows"]
        require(
            len(rows) == len({r["seed"] for r in rows}) == 100
            and all(set(r["branches"]) == scenarios for r in rows),
            "retrospective panels",
        )

    series = []
    for row in journey["rows"]:
        for item in row["branches"].values():
            before, after = item["outside"]
            require(before == after, "P05 regular count")
        scores = row["branches"]["base"]["scores"]
        series.append(scores["candidate"] - scores["rolling"])
    gap = historical(series, journey["after"])
    require(
        gap == historical(series, journey["before"]) and gap["mean"] == 0.09,
        "P05 base policy",
    )
    fields = ("filtered_cells", "filtered_k")
    filtered = {k: sum(row[k] for row in merchant["rows"]) for k in fields}
    require(
        filtered == {k: merchant[k] for k in fields}
        and filtered["filtered_cells"] == 18162,
        "P11 filtered turnover",
    )
    out = {}
    for i, version in enumerate(("old_gap", "new_gap")):
        values = [
            mean(
                s["candidate"]["score"][i] - s["reference"]["score"][i]
                for s in r["branches"].values()
            )
            for r in merchant["rows"]
        ]
        out[version] = historical(values, merchant["summary"]["equal"][version])
    require(out["new_gap"]["mean"] < out["old_gap"]["mean"] < 0, "P11 unchanged sign")
    return {
        "P05": dict(base_vs_rolling=gap, regular_counts_checked=400),
        "P11": dict(**filtered, **out),
    }


def cashback():
    items = read("research/cashback_revision/development/pairs.json")["rows"]
    require(
        len(items) == len({r["seed"] for r in items}) == 30
        and all(set(r["cases"]) == {"base", "shift", "reversal", "iid"} for r in items),
        "P06 seeds",
    )
    reversal = [r["cases"]["reversal"] for r in items]
    out = {}
    for name in ("legacy", "candidate"):
        values = sorted(row[name] - row["reference"] for row in reversal)
        out[name] = dict(
            mean_vnd=round(mean(values), 6),
            worst3_loss_vnd=round(-mean(values[:3]), 6),
            wins=sum(v > 0 for v in values),
            ties=values.count(0),
            losses=sum(v < 0 for v in values),
        )
    new = out["candidate"]
    require(
        (new["wins"], new["ties"], new["losses"]) == (1, 3, 26)
        and [round(row["worst3_loss_vnd"] / 1e6, 3) for row in out.values()]
        == [16.479, 0.498],
        "P06 tail",
    )
    return out


def payload(key, source):
    record = read(f"research/trial_revision/{key}.json")
    body = record["payload"]
    compact_json = json.dumps(
        body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    require(
        digest(compact_json.encode()) == record["sha256"]
        and body["posthoc"]
        and body["source_sha256_lf"] == digest(source),
        "P12 revision identity",
    )
    return body


def cells(data):
    return {
        ".".join((group, world, name, metric)): fields
        for group in ("methods", "differences")
        for world, table in data[group].items()
        for name, row in table.items()
        for metric, fields in row.items()
    }


def changed(old, new):
    prior, after = cells(old), cells(new)
    require(
        prior.keys() == after.keys() and len(prior) == new["statistics"] == 1482,
        "P12 scope",
    )
    edits = {row["path"]: row for row in new["changed"]}
    seen = set()
    for path, a in prior.items():
        b = after[path]
        if a == b:
            continue
        seen.add(path)
        require(
            path in edits
            and path.endswith((".during_k", ".trial_loss_k"))
            and 0 < a["se"] < 1e-12
            and a["se"] == edits[path]["old_se"]
            and a["ci95"] == edits[path]["old_ci95"]
            and b == dict(a, se=0.0, ci95=None),
            "P12 corrections",
        )
    require(
        seen == edits.keys() and len(seen) == len(new["changed"]) == 27, "P12 count"
    )
    return len(seen)


def trials():
    source = lf("research/sequential/development.json")
    old = parse(source)
    corrected = payload("corrected", source)
    fixes = changed(old, corrected)
    drift = payload("drift", source)
    repeats = drift["replications"]
    traces = drift["traces"]
    require(
        repeats == 10000
        and len(traces) == len(set(old["seeds"])) == 30
        and [r["seed"] for r in traces] == old["seeds"]
        and [r["noise_hash"] for r in traces]
        == [r["noise_hash"] for r in old["traces"]]
        and drift["fields"]["null"][0] == "fwer",
        "P12 noise pairing",
    )
    field = old["fields"].index("trial_loss_k")
    losses = [r["trials"]["benefit"]["fixed"][field] for r in old["traces"]]
    first = corrected["methods"]["benefit"]["fixed"]["trial_loss_k"]
    close(stdev(losses), first["sd_seed"], "P12 different across seeds")
    require(first["sd_seed"] > 0 == first["se"], "P12 conditional uncertainty")
    result = {}
    for method in ("bands", "guard"):
        counts = []
        for row in traces:
            raw = row["cells"]["edge"]["null"][method][0] * repeats
            close(raw, round(raw), "P12 count")
            require(0 <= raw <= repeats, "P12 count range")
            counts.append(round(raw))
        rate = sum(counts) / (len(counts) * repeats)
        close(
            rate,
            drift["summary"]["edge.null"][method]["fwer"]["mean"],
            "P12 false alarm rate",
        )
        result[method] = dict(false_alarms=sum(counts), pct=round(100 * rate, 8))
    require(result["bands"]["pct"] < 5 < result["guard"]["pct"], "P12 edge")
    return dict(
        cells=corrected["statistics"],
        corrected=fixes,
        fixed_benefit_sd_across_seeds=round(stdev(losses), 6),
        seeds=len(traces),
        repeats_per_seed=repeats,
        edge=result,
    )


def revisions():
    return {**customer(), "P06": cashback(), "P12": trials()}
