"""An exercise in planning under change. This service only knows generated examples."""

from __future__ import annotations

from pathlib import Path
import re

from dispatch.engine import prepare, run, verify
from dispatch.market import SCENARIO, change_set, ordering, overview, revise, stamp
from dispatch.statistics import METHODS
from dispatch.trial import DISCLAIMER, lock, require
from quality.replan import inspect

from .ledger import HOLDS, Ledger

SCHEMA = "rdl.rehearsal.1"
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "runs" / "desk" / "cases.sqlite3"
ID = re.compile("[a-f0-9]{32}")
PUBLIC_SEEDS = (3701, 3702, 3703)


class Invalid(ValueError):
    """Client supplied unexpected options."""


def check(ok):
    if not ok:
        raise Invalid("Invalid exercise settings")


def integer(v, limit):
    return type(v) is int and 0 <= v <= limit


def indices(v, limit):
    return (
        type(v) is list
        and len(v) <= limit
        and all(integer(x, limit - 1) for x in v)
        and v == sorted(set(v))
    )


def options(recipe):
    check(
        type(recipe) is dict
        and integer(recipe.get("seed"), 2**31 - 1)
        and type(recipe.get("scenario")) is str
    )
    seed = recipe["seed"]
    scenario = recipe["scenario"]
    if scenario in SCENARIO:
        check(set(recipe) == {"seed", "scenario"})
        return change_set(scenario, 1000, seed)
    check(
        scenario == "custom"
        and set(recipe) == {"seed", "scenario", "pct", "absent", "withdraw", "exclude"}
    )
    check(integer(recipe["pct"], 100) and integer(recipe["withdraw"], 100))
    check(
        indices(recipe["absent"], 8)
        and indices(recipe["exclude"], 1000)
        and len(recipe["exclude"]) <= 100
    )
    removed = ordering(1000, seed, "withdraw")[: 10 * recipe["withdraw"]]
    return dict(
        pct=recipe["pct"],
        absent=recipe["absent"][:],
        blocked=sorted(set(removed).union(recipe["exclude"])),
    )


def simulate(recipe, *, prepared=None):
    change = options(recipe)
    identity = lock()
    book = prepare(recipe["seed"]) if prepared is None else prepared
    require(book["seed"] == recipe["seed"] and book["profile"] == "small", "Wrong source")
    record = run(book, change)
    verify(book, record)
    inspect(book, record)
    require(identity == lock(), "Model changed while running")
    return dict(schema=SCHEMA, code=identity, book=book, record=record, recipe=recipe)


def schedule(problem, rows):
    # Deliberate allow list. Never copy raw source rows, future draws or ex post totals.
    limits = overview(problem, rows)
    selected = []
    for j, person in rows:
        o = problem["offers"][j]
        selected.append(
            [
                o["client"],
                o["product"],
                o["region"],
                o["channel"],
                person,
                o["minutes"],
                o["gain"],
                o["reserve"],
            ]
        )
    return dict(rows=sorted(selected), checksum=stamp(rows), **limits)


def view(data):
    book, record = data["book"], data["record"]
    c = record["policy"]
    p = book["original"]
    old = book["proposed"]["rows"]
    d = revise(p, old, **record["change"])
    require(data["schema"] == SCHEMA and record["input_hash"] == stamp(d), "Exercise changed")
    return dict(
        schema=SCHEMA,
        code=data["code"],
        notice=DISCLAIMER,
        recipe=data["recipe"],
        input_hash=record["input_hash"],
        change=record["change"],
        n=d["n"],
        capacity=d["capacity"],
        original_budget=p["budget"],
        budget=d["budget"],
        staff=d["staff"],
        penalties=d["penalties"],
        original=schedule(p, old),
        reference=c["reference"],
        recommendation=c["recommendation"],
        ceiling=c["ceiling"],
        strategy=c["strategy"],
        plans={m: schedule(d, c["plans"][m]) for m in METHODS},
    )


def outcomes(data):
    return {
        m: {k: data["record"]["methods"][m][k] for k in ("gross", "spend", "realized")}
        for m in METHODS
    }


def present(row):
    result = {k: row[k] for k in ("id", "version", "created", "decided", "choice")}
    result["exercise"] = view(row["payload"])
    if row["choice"] is not None:
        result["outcomes"] = outcomes(row["payload"])
    return result


def check_payload(data, *, resolve=False):
    require(data["code"] == lock() and data["schema"] == SCHEMA, "Version mismatch")
    b, r = data["book"], data["record"]
    recipe = data["recipe"]
    require(
        stamp(options(recipe)) == stamp(r["change"])
        and recipe["seed"] == b["seed"]
        and b["profile"] == "small",
        "Settings mismatch",
    )
    if resolve:
        require(stamp(prepare(b["seed"])) == stamp(b), "Fresh starting schedule differs")
    verify(b, r, resolve=resolve)
    inspect(b, r)


class Exercises:
    def __init__(self, path=DEFAULT_PATH):
        self.ledger = Ledger(path)

    def start(self, body):
        check(type(body) is dict and set(body) == {"key", "recipe"})
        check(type(body["key"]) is str and ID.fullmatch(body["key"]))
        data = simulate(body["recipe"])
        return present(self.ledger.create(body["key"], data))

    def decide(self, body):
        check(type(body) is dict and set(body) == {"key", "id", "version", "choice"})
        check(all(type(body[k]) is str and ID.fullmatch(body[k]) for k in ("key", "id")))
        check(integer(body["version"], 2) and type(body["choice"]) is str and
              (body["choice"] in METHODS or body["choice"] in HOLDS))
        check_payload(self.ledger.get(body["id"])["payload"])
        return present(self.ledger.decide(body["key"], body["id"], body["version"], body["choice"]))

    def get(self, i):
        check(type(i) is str and ID.fullmatch(i))
        return present(self.ledger.get(i))

    def history(self, *, detail=False):
        def describe(data):
            r = data["recipe"]
            options(r)
            return {"seed": r["seed"], "scenario": r["scenario"], "pct": r.get("pct")}

        return dict(
            schema=SCHEMA,
            local=True,
            history=self.ledger.history(describe=describe if detail else None),
        )

    def recent(self):
        return self.history(detail=True)

    def replay(self, i):
        check(type(i) is str and ID.fullmatch(i))
        row = self.ledger.get(i)
        check_payload(row["payload"], resolve=True)
        return present(row)
