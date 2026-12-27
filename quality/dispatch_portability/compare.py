"""Compare the original Windows experiment with a new run, including every P03 input.

This secondary comparison does not replace dispatch.publication.verify --resolve.
It neither rewrites records nor delegates the comparison to a permissive JSON diff.
"""

import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from math import fsum, isfinite
from pathlib import Path
import platform
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from dispatch import publication
from dispatch.engine import verify as replay
from dispatch.market import SCENARIO, stamp
from dispatch.statistics import observations
from dispatch.trial import build, checked_bytes, lock, normalized, plan, require
from quality.replan import inspect
from retail_lab.integrated import config, dump, load, make_world


def inputs(seed):
    world, _ = make_world(1000, seed)
    module, _ = load("P03")
    return dump(module.generate(world, dict(config(module, "small"), n=1000)))


def retrieve(z, seed, limit):
    name = f"{seed}.json"
    require(z.getinfo(name).file_size <= limit, "Unpacked size")
    return z.read(name)


def container(path, seeds, *, size_mb, checksum=None):
    require(path.stat().st_size <= size_mb * 1024**2, "Archive too large")
    data = path.read_bytes()
    if checksum is not None:
        require(sha256(data).hexdigest() == checksum, "Archive digest")
    z = ZipFile(io.BytesIO(data))
    require(z.namelist() == [f"{s}.json" for s in seeds], "Unexpected archive entries")
    return z


def input_hash(book):
    return book["source"]["upstream"]["P03"]["input_sha256"]


def validate_raw(raw, book):
    require(sha256(raw).hexdigest() == input_hash(book), "P03 input digest mismatch")


def export(z, seeds, identity, supplement):
    """Store P03 inputs only when they match the hashes in the old records exactly."""
    bundle = io.BytesIO()
    with ZipFile(bundle, "w") as out:
        for seed in seeds:
            old = checked_bytes(retrieve(z, seed, publication.MAX_INPUT), identity)["data"]
            raw = inputs(seed)
            validate_raw(raw, old["book"])
            item = ZipInfo(f"{seed}.json", (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            out.writestr(item, raw, compress_type=ZIP_DEFLATED, compresslevel=7)
    with supplement.open("xb") as f:
        f.write(bundle.getvalue())
    print(sha256(bundle.getvalue()).hexdigest(), supplement)


def inventory():
    summary = publication.verify()
    return plan(publication.PUBLIC / "seeds.json"), summary, lock()


# Absolute difference, in thousands of dong. One part in ten million of one dong.
# Eligibility, upstream selections, integer amounts and all realized ledgers stay exact.
LIMIT = 1e-10
DRIFT = {
    "p03.choices[].value",
    "p03.choices[].cost",
    "book.source.offers[].raw_net",
    "book.source.offers[].value",
    "book.source.offers[].cost",
    "book.source.offers[].expected",
    "book.source.upstream.P03.policy.objective",
    "book.source.upstream.P03.policy.bound",
}


def check_objective(raw, policy):
    """On this sample all P03 upstream solves report zero gap. Recompute both scalars."""

    def key(q):
        return q["group"], q["months"], q["bp"]

    choices = {key(q): q["value"] for q in json.loads(raw)["choices"]}
    total = fsum(choices[key(r)] for r in policy["rows"])
    require(policy["status"] == "OPTIMAL" and policy["gap"] == 0, "P03 status")
    for attr in ("objective", "bound"):
        require(type(policy[attr]) is float and policy[attr].hex() == total.hex(), f"P03 {attr}")


class Difference:
    def __init__(self):
        self.count = Counter()
        self.max_abs = Counter()

    def compare(self, x, y, path):
        require(type(x) is type(y), f"Type mismatch at {path}")
        if type(x) is dict:
            require(x.keys() == y.keys(), f"Fields at {path}")
            for key in x:
                self.compare(x[key], y[key], f"{path}.{key}")
        elif type(x) is list:
            require(len(x) == len(y), f"Length at {path}")
            for old, new in zip(x, y, strict=True):
                self.compare(old, new, path + "[]")
        elif type(x) is float:
            require(isfinite(x) and isfinite(y), f"Non-finite at {path}")
            if x.hex() == y.hex():
                return
            delta = abs(x - y)
            require(path in DRIFT and 0 < delta <= LIMIT, f"Floating mismatch at {path}")
            self.count[path] += 1
            self.max_abs[path] = max(self.max_abs[path], delta)
        else:
            require(x == y, f"Unequal value at {path}")

    def compare_books(self, first, second, saved, rebuilt):
        """Both SHA fields must match their own raw bytes before being set aside."""
        validate_raw(saved, first)
        validate_raw(rebuilt, second)
        check_objective(saved, first["source"]["upstream"]["P03"]["policy"])
        check_objective(rebuilt, second["source"]["upstream"]["P03"]["policy"])
        self.compare(json.loads(saved), json.loads(rebuilt), "p03")

        def rest(book):
            # Copy only the levels being altered. No cached or caller-owned data changes.
            source = book["source"]
            upstream = source["upstream"]
            p03 = {k: v for k, v in upstream["P03"].items() if k != "input_sha256"}
            return {**book, "source": {**source, "upstream": {**upstream, "P03": p03}}}

        if input_hash(first) != input_hash(second):
            self.count["p03_raw_hash"] += 1
        for old, new in zip(first["source"]["offers"], second["source"]["offers"], strict=True):
            if old["source"] != "P03":
                require(stamp(old) == stamp(new), "Unexpected drift outside P03")
        self.compare(rest(first), rest(second), "book")


def check_one(stored, raw, seed, diff):
    old = stored["data"]
    new = build(seed, "small", SCENARIO)
    require(old.keys() == new.keys() and old["notice"] == new["notice"], "Envelope or notice")
    diff.compare_books(old["book"], new["book"], raw, inputs(seed))
    require(stamp(old["scenarios"]) == stamp(new["scenarios"]), "Decisions or ledgers differ")
    for name in SCENARIO:
        replay(old["book"], old["scenarios"][name])
        inspect(new["book"], new["scenarios"][name])
    return list(observations(new))


def verify(z, seeds, identity, supplement, summary):
    diff = Difference()
    rows, durations = [], []
    with container(supplement, seeds, size_mb=10) as extra:
        for i, seed in enumerate(seeds, 1):
            stored = checked_bytes(retrieve(z, seed, publication.MAX_INPUT), identity)
            raw = retrieve(extra, seed, 256 * 1024)
            rows.extend(check_one(stored, raw, seed, diff))
            durations.append(stored["seconds"])
            if i % 10 == 0:
                print(i, "of", len(seeds), flush=True)
    table, doc = publication.assemble(rows, seeds, identity, summary["archive_sha256"], durations)
    require(table == normalized(publication.PUBLIC / "observations.csv"), "Observations differ")
    require(publication.close(doc, summary), "Summary differs")
    require(lock() == identity, "Code changed")
    return dict(
        notice=summary["notice"],
        python=platform.python_version(),
        system=platform.system(),
        table_sha256=doc["table_sha256"],
        supplement_sha256=sha256(supplement.read_bytes()).hexdigest(),
        scores=len(rows),
        drifts=diff.count,
        max_abs=diff.max_abs,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["export", "verify"])
    p.add_argument("archive", type=Path)
    p.add_argument("supplement", type=Path)
    args = p.parse_args()
    seeds, summary, identity = inventory()
    with container(args.archive, seeds, size_mb=100, checksum=summary["archive_sha256"]) as z:
        if args.command == "export":
            export(z, seeds, identity, args.supplement)
        else:
            report = verify(z, seeds, identity, args.supplement, summary)
            print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
