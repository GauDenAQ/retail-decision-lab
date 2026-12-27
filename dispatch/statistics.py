"""Prespecified paired comparisons with one row per synthetic portfolio in inference."""

from collections import Counter
from math import sqrt
from statistics import fmean, median, stdev

from scipy.stats import t

from .market import SCENARIO, stamp

METHODS = ("protect", "value", "incremental", "density", "rebuild", "candidate")
CHANGES = ("kept", "moved", "changed", "dropped", "added", "withdrawn")


def observations(data):
    seed = data["book"]["seed"]
    for name in SCENARIO:
        r = data["scenarios"][name]
        c = r["policy"]
        for method in METHODS:
            x = r["methods"][method]
            yield dict(
                seed=seed,
                scenario=name,
                method=method,
                reference=c["reference"],
                recommendation=c["recommendation"],
                **{
                    k: x[k]
                    for k in (
                        "score",
                        "realized",
                        "contacts",
                        "gross",
                        "spend",
                        "reserve",
                        "gain",
                        "friction",
                    )
                },
                **{k: x["changes"][k] for k in CHANGES},
                calls=x["usage"][0],
                sms=x["usage"][1],
                app=x["usage"][2],
                minutes=sum(x["loads"]),
                bound=c["ceiling"],
                strategy=c["strategy"],
                input_hash=r["input_hash"],
                rows_hash=stamp(c["plans"][method]),
            )


def describe(values, primary=False):
    x = sorted(values)
    n = len(x)
    if n < 2:
        raise ValueError("At least two clusters required")
    avg = fmean(x)
    j, k = divmod(n - 1, 10)
    p10 = (x[j] * (10 - k) + x[j + 1] * k) / 10
    result = dict(
        n=n,
        mean=avg,
        lowest=x[0],
        p10=p10,
        median=median(x),
        highest=x[-1],
        wins=sum(v > 0 for v in x),
        ties=x.count(0),
        losses=sum(v < 0 for v in x),
    )
    if primary:
        sd = stdev(x)
        se = sd / sqrt(n)
        delta = float(t.ppf(0.975, n - 1)) * se
        result.update(
            sd=sd,
            ci95=[avg - delta, avg + delta] if sd else None,
            p_two_sided=float(2 * t.sf(abs(avg) / se, n - 1)) if sd else None,
        )
    return result


def summarize(rows, seeds):
    index = {(x["seed"], x["scenario"], x["method"]): x for x in rows}
    if (
        len(seeds) != len(set(seeds))
        or len(index) != len(rows)
        or len(rows) != len(seeds) * len(SCENARIO) * len(METHODS)
    ):
        raise ValueError("Incomplete population")
    differences = {}
    by_case = {}
    for name in SCENARIO:
        diffs = []
        labels = Counter()

        def metric(k):
            return fmean([k(a, b) for a, b in diffs])

        independent_failures = []
        for s in seeds:
            batch = [index[s, name, m] for m in METHODS]
            x = batch[-1]
            if (
                len(
                    {
                        (
                            i["reference"],
                            i["recommendation"],
                            i["input_hash"],
                            i["bound"],
                            i["strategy"],
                        )
                        for i in batch
                    }
                )
                != 1
            ):
                raise ValueError("Inconsistent decision metadata")
            y = max(batch[:-1], key=lambda i: i["score"])
            z = max(batch, key=lambda i: i["score"])
            if (
                x["reference"] != y["method"]
                or x["recommendation"] != z["method"]
                or z["score"] > x["bound"]
            ):
                raise ValueError("Policy selection differs")
            for i in batch:
                if (
                    i["realized"] != i["gross"] - i["spend"] - i["friction"]
                    or i["score"] != i["gain"] - i["friction"]
                    or i["spend"] > i["reserve"]
                    or i["contacts"] != i["calls"] + i["sms"] + i["app"]
                    or i["contacts"] != sum(i[k] for k in ("added", "moved", "changed", "kept"))
                    or i["friction"] != i["dropped"] * 600 + i["changed"] * 200 + i["moved"] * 50
                ):
                    raise ValueError("Ledger identities differ")
            labels[x["reference"]] += 1
            diffs.append((x, y))
            differences[s, name] = x["realized"] - y["realized"]
            if x["score"] > y["score"] and x["realized"] < y["realized"]:
                independent_failures.append(s)

        by_case[name] = dict(
            delta=describe([x["realized"] - y["realized"] for x, y in diffs]),
            plan=describe([x["score"] - y["score"] for x, y in diffs]),
            references=dict(labels),
            reversed=independent_failures,
            average_gap=metric(lambda a, b: a["bound"] - a["score"]),
            max_gap=max(a["bound"] - a["score"] for a, b in diffs),
            reached=sum(a["bound"] == a["score"] for a, b in diffs),
            free=metric(lambda a, b: a["realized"] - b["realized"] + a["friction"] - b["friction"]),
            double=metric(
                lambda a, b: a["realized"] - b["realized"] - a["friction"] + b["friction"]
            ),
            vs={
                m: describe(
                    [
                        index[s, name, "candidate"]["realized"] - index[s, name, m]["realized"]
                        for s in seeds
                    ]
                )
                for m in METHODS[:-1]
            },
            indicators={
                m: {
                    key: fmean(index[s, name, m][key] for s in seeds)
                    for key in [
                        "gain",
                        "realized",
                        "spend",
                        "reserve",
                        "friction",
                        "contacts",
                        "minutes",
                        *CHANGES,
                    ]
                }
                for m in METHODS
            },
        )
    clusters = {s: fmean(differences[s, c] for c in SCENARIO) for s in seeds}
    return dict(
        primary=describe(clusters.values(), True),
        scenarios=by_case,
        worst_seed=min(clusters, key=clusters.get),
        best_seed=max(clusters, key=clusters.get),
        unit="đồng / danh mục 1.000 khách trong 30 ngày",
    )
