"""Cheap artifact checks. Real solver runs are separate CLI modes."""
import json
from hashlib import sha256
from math import isfinite

from . import NOTICE
from .independent import canonical
from .replicate import HERE, MODES, RECORD, ROOT, hash_file, load_reference, require, summarize

PINS = {
    "research/portfolio_solver/development.json": "3f6efb9a5775d1b10f60e73420e3dcbddd3717ae3df1f82b579a41aa9a19ecc5",
    "research/portfolio_solver/pre_isolation.json": "8a4cc6a0056d2007ca905acedfc91aca5ed89b23186eac5aeca31cab5bace20b",
    "quality/scheduling_review/proof.py": "6db1a72cf6b68a6bfdd78fb0c5f78d98ee9018c29ce4b5e606814f358bdaf89c",
    "quality/scheduling_review/cases.py": "a1c778525286616cd7da5f195d0d62b8d837d4a8346f51ede125a4118c992f2b",
    "quality/portfolio_review/benchmark.json": "e36946430cbe529f5c69d950262bacec8e53d7727f71363e600e1def7f73842d",
    "quality/portfolio_review/tiny.json": "5d073b66b2d1387942cc9567c44967f86f724da69b9c354c092cc5c629597a5c",
}


def reconcile(record, author):
    require(record["disclaimer"] == NOTICE and record["source_sha256"] == RECORD,"Source")
    require(len(record["rows"]) == len(author["rows"]) == 51, "Missing case")
    require(record["unit"] == author["unit"], "Unit")
    unsupported = []
    for row,src in zip(record["rows"],author["rows"],strict=True):
        require(all(src[k] == row[k] for k in ("profile","seed","case","input_sha256")), "Identifiers")
        require(row["known"] == src.get("known_optimum"),"Stress truth")
        for m in MODES:
            require(row["score"][m] == src[m]["score"],"Score")
            require(row["solve_s"][m] > 0 and row["external_s"][m] >= 0 and
                    all(isfinite(row[k][m]) for k in ("solve_s","external_s")),"Timing")
        for mode in ("guard","compare"):
            expected = {k:src[mode][k] for k in ("basis","v0_called","price","winner","upper","record_sha256")}
            require(canonical(row["proof"][mode]) == canonical(expected), "Proof changed")
            require(row["calls"][mode] == int(expected["v0_called"]), "Call changed")
            require(mode != "compare" or row["calls"][mode] == 1,"Skipped comparison")
            chosen = row["score"][mode]
            require(chosen >= max(row["score"]["v0"],row["score"]["v1"]),"Dominance")
            require(expected["basis"] == ("optimal" if chosen == expected["upper"] else "compared"),
                    "Mislabelled result")
            require(row["calls"][mode] or chosen == expected["upper"], "Unprotected skip")
            dp = row["dp"][mode]
            upper = dp["independent_upper"]
            require(chosen <= upper and dp["supported"] == (upper <= expected["upper"]),"DP")
            if row["known"] is not None:
                require(upper == row["known"] <= expected["upper"],"Stress interval")
            if not dp["supported"]:
                unsupported.append([mode,row["profile"],row["seed"],row["case"]])
    require(record["summary"] == summarize(record["rows"],author),"Summary")
    return unsupported


def compare_prior(author):
    """Use snapshots strictly as text, never execute archived source."""
    folder = ROOT/"research/portfolio_solver"
    old = json.loads((folder/"development.json").read_bytes())
    snapshots = json.loads((folder/"pre_isolation.json").read_bytes())["previous"]
    manifest = dict(author["source"])
    for name, source in snapshots.items():
        manifest[name] = sha256(source.encode()).hexdigest()
    require(manifest == old["source"], "Historical fingerprint")
    require(len(old["rows"]) == len(author["rows"]) == 51,"Historical count")
    def nonperiod(r):
        return canonical({k:v for k,v in r.items() if k not in ("seconds","verification_s")})
    for previous, current in zip(old["rows"],author["rows"],strict=True):
        require(nonperiod(previous) == nonperiod(current),"Changed outcome after isolation")


def check():
    for name, expected in PINS.items():
        require(hash_file(ROOT/name) == expected,"Changed file "+name)
    independent = json.loads((HERE/"benchmark.json").read_bytes())
    small = json.loads((HERE/"tiny.json").read_bytes())
    source = load_reference()
    compare_prior(source)
    unknown = reconcile(independent,source)
    require(small["disclaimer"] == NOTICE and small["counts"]["cases"] == 720,"Tiny suite")
    return dict(notice=NOTICE,records=51,small=720,unresolved=unknown)


if __name__ == "__main__":
    print(check())

