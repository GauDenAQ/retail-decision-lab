"""Recreate the six v3 incumbents tied with v2. No access to evaluation data."""

# ruff: noqa: E402
import json
import os
from pathlib import Path

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

from dispatch import optimizer
from research.portfolio_solver import solver as archive

from .. import NOTICE, panel, market
from ..certificate import stamp
from ..oracle import need

HERE = Path(__file__).resolve().parent
BOOK = HERE / "incumbents.json"


def key(r):
    return f"{r['profile']}-{r['seed']}-{r['case']}"


def grid():
    f = panel.read(panel.REPORT)
    panel.check_panel(f)
    before = panel.fingerprint(f)
    replay = panel.read(panel.HERE / "market.json")
    need(replay["sources"] == stamp(before), "Prior review drift")
    result = []
    for i, r in enumerate(f["rows"][:30]):
        if r["v3"]["certificate"] == "open":
            need(r["v3"]["winner"] == "v2", "Not tied")
            result.append((r, replay["markets"][i]["v3"]))
    need(len(result) == 6, "Wrong follow-up set")
    return result


def subject(r, x, *, with_source=False):
    p, s = market.market.eligible(r["seed"], r["profile"])
    if r["case"] == "combined":
        p = market.revised(p, x, r["seed"])
    need(stamp(p) == r["problem_sha256"], "Different problem")
    return (p, s) if with_source else p


def save():
    print(NOTICE, flush=True)
    if BOOK.exists():
        raise FileExistsError("Incumbent capture already exists")
    out = {}
    for r, baseline in grid():
        print(key(r), flush=True)
        prior = []
        if r["case"] == "combined":
            original, s = market.market.eligible(r["seed"], r["profile"])
            del s
            prior = optimizer.solve(original)["rows"]
        p = subject(r, prior)
        b, e = archive.run(p, mode="guard", strict=True)
        need(
            stamp(b) == r["v2"]["plan_sha256"] and stamp(e) == r["v2"]["record_sha256"],
            "Archive drift",
        )
        plan = dict(b, strategy=r["v3"]["strategy"])
        need(
            stamp(plan) == r["v3"]["plan_sha256"] and market.evaluate(p, plan) == baseline,
            "Saved v3 does not match claimed tie",
        )
        out[key(r)] = dict(prior=prior, plan=plan)
    with BOOK.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(
            dict(disclaimer=NOTICE, cases=out),
            file,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        file.write("\n")


if __name__ == "__main__":
    save()
