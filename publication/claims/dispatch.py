"""Select the best forecast among five comparators before looking at realization."""

from collections import Counter, defaultdict
from statistics import mean

from . import close, read, require, signed_plan, table
from .cohorts import compact
from .statistics import compare

ORDER = ("protect", "value", "incremental", "density", "rebuild", "candidate")
SCENES = ("absence", "withdrawals", "contraction", "combined")
COLUMNS = (
    "score",
    "realized",
    "contacts",
    "gross",
    "spend",
    "reserve",
    "gain",
    "friction",
    "kept",
    "moved",
    "changed",
    "dropped",
    "added",
    "withdrawn",
    "calls",
    "sms",
    "app",
    "minutes",
    "bound",
)


def contrast(book):
    require(set(book) == set(ORDER), "dispatch methods")
    for key in ("input_hash", "bound", "strategy", "reference", "recommendation"):
        require(len({r[key] for r in book.values()}) == 1, "mixed dispatch case")
    winner = max(ORDER[:-1], key=lambda name: book[name]["score"])
    offer = max((winner, "candidate"), key=lambda name: book[name]["score"])
    a, b = book["candidate"], book[winner]
    require(
        a["reference"] == winner and a["recommendation"] == offer,
        "look-ahead or tie order",
    )
    old = set()
    for row in book.values():
        charge = 600 * row["dropped"] + 200 * row["changed"] + 50 * row["moved"]
        old.add(row["contacts"] - row["added"] + row["dropped"] + row["withdrawn"])
        require(
            row["friction"] == charge
            and row["contacts"]
            == row["kept"] + row["moved"] + row["changed"] + row["added"]
            and row["contacts"] == row["calls"] + row["sms"] + row["app"]
            and row["score"] == row["gain"] - charge
            and row["score"] <= row["bound"]
            and row["realized"] == row["gross"] - row["spend"] - charge
            and 0 <= row["spend"] <= row["reserve"],
            "dispatch ledger",
        )
    require(len(old) == 1, "same original schedule")
    fee = b["friction"] - a["friction"]
    return dict(
        plan=a["score"] - b["score"],
        delta=a["realized"] - b["realized"],
        fee=fee,
        old=old.pop(),
        ref=winner,
        gap=a["bound"] - a["score"],
    )


def dispatch():
    seeds = signed_plan("dispatch/evidence/seeds.json", "dispatch/plan.sha256")
    require(
        len(seeds) == len(set(seeds)) == 100 and 3701 not in seeds, "dispatch seeds"
    )
    meta = read("dispatch/evidence/summary.json")
    raw = table("dispatch/evidence/observations.csv", meta["table_sha256"], 2400)
    stats = meta["statistics"]
    books = defaultdict(dict)
    for row in raw:
        s, c = int(row["seed"]), row["scenario"]
        key = row["method"]
        require(
            s in seeds and c in SCENES and key not in books[s, c], "dispatch pairing"
        )
        books[s, c][key] = {**row, **{k: int(row[k]) for k in COLUMNS}}
    require(
        len(books) == meta["scenarios"] == 400
        and meta["samples"] == 100
        and meta["rows"] == 2400,
        "dispatch scope",
    )
    effects = {k: contrast(rows) for k, rows in books.items()}
    for s in seeds:
        require(
            len({effects[s, c]["old"] for c in SCENES}) == 1, "dispatch original count"
        )
    result = {}
    for scene in SCENES:
        reported = stats["scenarios"][scene]
        local = [effects[s, scene] for s in seeds]
        reversals = [
            s
            for s, r in zip(seeds, local, strict=True)
            if r["plan"] > 0 and r["delta"] < 0
        ]
        require(
            reversals == reported["reversed"]
            and dict(Counter(r["ref"] for r in local)) == reported["references"],
            "dispatch ranks",
        )
        series = {}
        for key in ("plan", "delta"):
            series[key] = compare(
                [r[key] for r in local],
                reported[key],
                scene + " " + key,
                eps=0,
                interval=False,
            )
        for method in ORDER[:-1]:
            compare(
                [
                    books[s, scene]["candidate"]["realized"]
                    - books[s, scene][method]["realized"]
                    for s in seeds
                ],
                reported["vs"][method],
                scene + " " + method,
                eps=0,
                interval=False,
            )

        m = mean(r["delta"] for r in local)
        fee = mean(r["fee"] for r in local)
        close(m - fee, reported["free"], "dispatch no fee")
        close(m + fee, reported["double"], "dispatch double fee")
        reached = sum(r["gap"] == 0 for r in local)
        close(mean(r["gap"] for r in local), reported["average_gap"], "gap")
        require(
            max(r["gap"] for r in local) == reported["max_gap"]
            and reached == reported["reached"],
            "dispatch bound count",
        )
        result[scene] = dict(
            delta=m,
            forecast=mean(r["plan"] for r in local),
            reversals=len(reversals),
            p10=round(series["delta"]["p10"], 6),
            reached_bound=reached,
            free=round(m - fee, 6),
            double=round(m + fee, 6),
        )
    deltas = [mean(effects[s, c]["delta"] for c in SCENES) for s in seeds]
    primary = compare(deltas, stats["primary"], "dispatch primary", eps=0)
    fee = mean(item["fee"] for item in effects.values())
    free = primary["mean"] - fee
    require(
        fee > 0 > free
        and seeds[deltas.index(max(deltas))] == stats["best_seed"]
        and seeds[deltas.index(min(deltas))] == stats["worst_seed"],
        "dispatch extremes",
    )
    return dict(
        seeds=len(seeds),
        cases=len(books),
        scores_in_csv=len(raw),
        unit=stats["unit"],
        primary=compact(primary),
        p=round(primary["p_two_sided"], 12),
        fee_saved=fee,
        median=primary["median"],
        p10=round(primary["p10"], 6),
        references=dict(Counter(r["ref"] for r in effects.values())),
        initial_loss=round(free, 6),
        double=round(primary["mean"] + fee, 6),
        break_even_pct=round(-100 * free / fee, 8),
        reversals=sum(r["reversals"] for r in result.values()),
        scenarios=result,
    )
