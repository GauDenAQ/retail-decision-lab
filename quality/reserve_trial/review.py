"""Independent, read-only verifier of the synthetic development rows and their provenance.

There is deliberately no general input path here. Never consume a trial plan or trial record.
"""

from __future__ import annotations

from gzip import decompress
import json
from pathlib import Path

from . import NOTICE
from .book import DEV, METHODS, OLD, book, canonical, digest, same, scenarios, validate_grid
from .gates import require
from .noise import all_levels, events, metrics, sample

HERE = Path(__file__).resolve().parent
DRY = HERE.parents[1] / "research" / "reserve_trial" / "dry"
ARCHIVE = HERE / "archive.json"
VERSION = "RDL106/v1"
STREAMS = dict(public=[0], score=[2], calibration=[106, 1], event=[106, 2], diagnostic=[106, 3])
FIELDS = {"version", "disclaimer", "index", "seed", "previous", "input_hash", "streams", "plans",
          "plans_hash", "calibration", "selected", "selected_hash", "methods"}


def parse(line):
    """Reject duplicate keys, non-finite constants, reordered keys, missing or surplus LF."""
    data = json.loads(line)
    require(canonical(data) + b"\n" == line, "noncanonical JSON or duplicate fields")
    return data


def dry_manifest():
    manifest = parse((DRY / "manifest.json").read_bytes())
    require(type(manifest) is dict and set(manifest) ==
            {"version", "disclaimer", "mode", "n", "plan_sha256", "lock_sha256", "runtime"},
            "manifest structure")
    require(manifest["mode"] == "dry" and manifest["version"] == VERSION
            and manifest["disclaimer"] == NOTICE and type(manifest["n"]) is int
            and 10 <= manifest["n"] <= len(DEV), "development-only manifest")
    return manifest


def load_row(index):
    require(type(index) is int and 1 <= index <= len(DEV), "invalid development position")
    path = DRY / "records" / f"{index:04}.json.gz"
    return parse(decompress(path.read_bytes()))


def archived(index):
    require(type(index) is int and 1 <= index <= len(DEV), "development position")
    package = parse(ARCHIVE.read_bytes())
    require(package["disclaimer"] == NOTICE and package["stage"] == "development",
            "wrong reference population")
    ref = package["references"][index - 1]
    require(ref["seed"] == DEV[index-1], "development reference order")
    return ref


def ledger(book_data, seed, choices):
    menus = [choices[name] for name in METHODS]
    flags = events(book_data, menus, sample(seed, 106, 2))
    diagnostic = metrics(book_data, menus, sample(seed, 106, 3))
    results = {}
    for i, name in enumerate(METHODS):
        js = menus[i]
        results[name] = dict(event=flags[i], diagnostic=diagnostic[i],
                             worlds=scenarios(seed, book_data, js),
                             wide=scenarios(seed, book_data, js, .15))
    return results


def provenance(plans, selected, ref):
    mismatches = [row["key"] for row, stamp in zip(plans, ref["candidate_sha256"], strict=True)
                  if digest(row["picks"]) != stamp]
    mismatches.extend(name for name in OLD if digest(selected[name]) != ref["controls"][name])
    return mismatches


def inspect(row, index, previous, *, identity=True):
    require(type(index) is int and 1 <= index <= len(DEV), "development position")
    seed = DEV[index-1]
    require(type(row) is dict and set(row) == {"body", "sha256"}, "envelope")
    obj = row["body"]
    require(type(obj) is dict and set(obj) == FIELDS and row["sha256"] == digest(obj),
            "body or digest")
    b = book(seed)
    same({k: obj[k] for k in ("index", "seed", "previous", "disclaimer", "version",
                               "streams", "input_hash")},
         dict(index=index, seed=seed, previous=previous, disclaimer=NOTICE, version=VERSION,
              streams=STREAMS, input_hash=b.input_hash), "header")
    plans, selected = obj["plans"], obj["selected"]
    require(type(selected) is dict and set(selected) == set(METHODS), "method list")
    require(obj["plans_hash"] == digest(plans) and obj["selected_hash"] == digest(selected),
            "decision snapshot")
    bounds = validate_grid(b, plans)
    for name, js in selected.items():
        b.check(js, name)
    trace, choices = all_levels(b, plans, seed)
    same(obj["calibration"], trace, "calibration")
    same({name: selected[name] for name in choices}, choices, "choice")
    same(obj["methods"], ledger(b, seed, selected), "results")
    ref = archived(index)
    require(ref["input_hash"] == b.input_hash, "original public input")
    mismatches = provenance(plans, selected, ref)
    if identity:
        require(not mismatches, "development binding: " + ", ".join(mismatches))
    return dict(index=index, seed=seed, max_bound_gap_k=round(max(s["gap"] for s in bounds), 7),
                mismatches=mismatches, record_sha256=row["sha256"])
