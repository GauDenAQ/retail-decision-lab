"""Read, verify and build the static P07 cases or compute a single local shift."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROFILES = {"smoke": 48, "small": 144, "standard": 288}
SCENARIOS = ("base", "absence", "slowdown", "cluster")
HAND = ("deadline", "locked", "spill")
PATH = Path(__file__).resolve().parents[1] / "docs" / "shift" / "cases.js"
HEADER = b"window.ShiftCases="
FOOTER = b";\n"
SEED = 19701


def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("Duplicate field")
    return out


def parse(data: bytes) -> dict:
    q = json.loads(data.decode("utf8"), object_pairs_hook=unique)
    if (type(q) is not dict or q.keys() != {"seed", "profile", "scenario"}
            or type(q["seed"]) is not int or not 0 <= q["seed"] <= 2147483647
            or type(q["scenario"]) is not str or q["scenario"] not in SCENARIOS
            or type(q["profile"]) is not str or q["profile"] not in PROFILES):
        raise ValueError("Expected a P07 case definition")
    return q


def encode(d):
    return json.dumps(d, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf8")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare(record, recipe):
    require(record.get("schema") == "shift-assignment/1", "Unexpected shift schema")
    require(all(record.get(key) == v and type(record.get(key)) is type(v)
                for key, v in recipe.items()), "Wrong case returned")
    if recipe["profile"] in PROFILES:
        require(record["n"] == PROFILES[recipe["profile"]], "Wrong case size")


PAIR = ("slowdown", "cluster")
LOSS = "small-absence-19727"


def scenarios(target):
    return PAIR if target in PAIR else (target,)


def verify_result(result, recipe=None, *, audit=True):
    """Check paired schedules, including case identifiers, before returning a live result."""
    require(type(result) is dict and result.keys() == {"requested", "records"},
            "Expected a shift package")
    target = result["requested"]
    records = result["records"]
    require(type(target) is str and target in (*SCENARIOS, *HAND), "Unknown scenario")
    require(type(records) is dict and records.keys() == set(scenarios(target)),
            "Missing or unexpected scenario")
    first = records[target]
    require(type(first) is dict, "Invalid record")
    if recipe is None:
        recipe = (dict(seed=None, profile="gold", scenario=target) if target in HAND else
                  parse(encode({k: first.get(k) for k in ("seed", "profile", "scenario")})))
    require(target == recipe["scenario"], "Wrong target")
    for name, record in records.items():
        require(type(record) is dict, "Expected a record")
        compare(record, {**recipe, "scenario": name})
        for field in ("problem", "decisions", "input_hash", "decisions_hash",
                      "proof", "diagnostics"):
            require(encode(record.get(field)) == encode(first.get(field)),
                    f"Different plans in noise pair ({field})")
        if audit:
            from research.shift_assignment import api
            errors = api.audit(record)
            require(not errors, f"{name} failed audit: {errors[:2]}")
    return records


def coupled(seed, profile, scenario):
    from research.shift_assignment import api, market
    source = scenarios(scenario)[0]
    original = api.run(seed, source, profile)
    records = {source: original}
    if scenario in PAIR:
        # Both shocks are invisible at decision time. Never start a second solve.
        problem, times = market.prepare(seed, "cluster", profile)
        require(problem == original["problem"], "Observable information changed")
        solution = tuple(original[k] for k in ("decisions", "proof", "diagnostics"))
        records["cluster"] = api.assemble(seed, "cluster", profile, problem, times, solution)
    return dict(requested=scenario, records=records)


def loss_case():
    from zipfile import ZipFile
    base = PATH.parents[2] / "research" / "shift_assignment" / "development"
    with ZipFile(base / "records.zip") as archive:
        return json.loads(archive.read("small-19727-absence.json"), object_pairs_hook=unique)


def wrap(records):
    # Keep the raw JSON for every export. JSON.stringify loses 2.0 versus 2
    # and would break the Python auditor's distinction between float and int.
    return HEADER + encode({k: encode(r).decode() for k, r in records.items()}) + FOOTER


def validate(bundle):
    from research.shift_assignment import api
    expected = {name: dict(profile="gold", scenario=name, seed=None) for name in HAND}
    expected.update({size+"-"+s: dict(profile=size, scenario=s, seed=SEED)
                    for s in SCENARIOS for size in ("smoke", "small")})
    expected[LOSS] = dict(profile="small", scenario="absence", seed=19727)
    require(encode(bundle.get(LOSS)) == encode(loss_case()), "Development case changed")
    require(bundle.keys() == expected.keys(), "Incomplete case set")
    for key, recipe in expected.items():
        compare(bundle[key], recipe)
        errors = api.audit(bundle[key])
        require(not errors, f"{key} failed audit: {errors[:2]}")
    for size in ("smoke", "small"):
        x, y = (bundle[size+"-"+s] for s in ("slowdown", "cluster"))
        require(x["problem"] == y["problem"] and x["decisions"] == y["decisions"],
                "Planning reacted to a hidden disturbance")
    return bundle


def build():
    from research.shift_assignment import api
    out = {name: api.example(name) for name in HAND}
    for size in ("smoke", "small"):
        for scenario in ("base", "absence", "slowdown"):
            records = coupled(SEED, size, scenario)["records"]
            out.update({size+"-"+s: r for s, r in records.items()})
    out[LOSS] = loss_case()
    return validate(out)


def readback(raw):
    require(raw.startswith(HEADER) and raw.endswith(FOOTER), "Unexpected wrapper")
    source = json.loads(raw[len(HEADER):-len(FOOTER)], object_pairs_hook=unique)
    records = {k: json.loads(v, object_pairs_hook=unique) for k, v in source.items()}
    require(raw == wrap(records), "Noncanonical case bytes")
    return validate(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--solve", action="store_true")
    mode.add_argument("--audit", type=Path, help="Re-audit an exported package without re-solving")
    args = parser.parse_args()
    from research.shift_assignment import market
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        if args.solve:
            recipe = parse(sys.stdin.buffer.read(2049))
            result = coupled(**recipe)
            verify_result(result, recipe)
            sys.stdout.buffer.write(encode(result))
            return
        if args.audit:
            with args.audit.open("rb") as handle:
                data = handle.read(4 * 1024**2)
            require(len(data) < 4 * 1024**2, "Oversized package")
            records = verify_result(json.loads(data.decode("utf8"), object_pairs_hook=unique))
            print(market.NOTICE)
            for name, record in records.items():
                print(name, record["profile"], record["seed"], record["decisions_hash"])
                for method, score in sorted(record["methods"].items()):
                    print(method, score["score"], "VND")
            return
        if args.build:
            PATH.write_bytes(wrap(build()))
        records = readback(PATH.read_bytes())
        print(market.NOTICE)
        print(f"Verified {len(records)} cases, {sum(r['n'] for r in records.values())} simulated jobs")


if __name__ == "__main__":
    main()
