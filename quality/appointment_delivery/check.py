"""Check the six published text artifacts for registration #32, without accessing any ZIP."""
from hashlib import sha256
import json
from pathlib import Path
import re

from . import N, NOTICE, require
from .paired import estimate, primary, read_rows

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports" / "appointment"
H = "18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5"
C = "8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0"
B = "538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2"
OLD_H = "a6db2d7df2b83af560deab0921b21e8c2178ab330326171d2da3f2cc15555a4e"
# Local reference fingerprints of the delivered files. The manifest binds the CSV and summary.
MANIFEST = "501074b6ba5c69fd78609b26eef060beee39092f9ebc3b09a9b79ad7d3983d6f"
INDEPENDENT = "64d8ccef9500cc6c62811b1ac5a47cff37e7168273148b348758268dbaf0d3b8"
HEADER = dict(schema="p07-appointments/2", count=N, notice=NOTICE,
              plan_sha256=H, code_sha256=C, seal=B)


def sha(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def equal(a, b, where):
    require(canonical(a) == canonical(b), where)


def lf(path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(b"\r" not in data, "unexpected CR in " + path.name)
    return data


def unique(entries):
    fields = dict(entries)
    require(len(fields) == len(entries), "duplicate JSON field")
    return fields


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def plans(current, excluded):
    for data in (current, excluded):
        require(type(data) is list and len(data) == N and
                all(type(x) is int and 1_000_000 <= x < 2**31 for x in data)
                and len(set(data)) == N, "invalid seed list")
    require(set(current).isdisjoint(excluded), "overlap with withdrawn batch")


def registry(manifest):
    # Authenticate names before using them to read any local sources.
    sources = manifest["sources"]
    require(type(sources) is dict and len(sources) == 45 and sha(canonical(sources)) == C,
            "source registry C")
    for name, expected in sources.items():
        f = (ROOT / name).resolve()
        require(f.is_relative_to(ROOT) and sha(lf(f)) == expected, "source changed: " + name)
    files = manifest["files"]
    names = {"plan.json", "observations.csv", "summary.json"} | {
        f"records/{i:04d}.json" for i in range(N)}
    require(set(files) == names and all(re.fullmatch("[0-9a-f]{64}", s) for s in files.values()),
            "manifest member list")
    env = manifest["environment"]
    require(env["versions"]["scipy"] == "1.15.3" and env["pools"], "solver environment")
    equal([env["solver_threads"], *(x[1] for x in env["pools"])], [1]*(1+len(env["pools"])),
          "solver threads")


def accounting(independent, summary, limited):
    equal(independent["verified"], True, "missing independent approval")
    equal(independent["unit"], "đồng mô phỏng / ca", "unit")
    equal(independent["audited"], dict(shifts=N, jobs=144*N, method_ledgers=4*N,
          method_items=4*144*N, selections=3*N, rows=4*N, regions=4*N, status4_regions=1),
          "independent coverage")
    equal(independent["status4"], [dict(index=528, region=0, nodes=160, columns=63,
          chosen=17, source="mip", max_error=0.0)], "status 4 receipt")
    equal(limited, [528], "timeout index")
    record = summary["resources"]
    equal(record, independent["resources"], "resource totals")
    equal(record["limits"], dict(p07=0, lp=0, mip=1, any=1), "timeout counts")
    stages = record["stages_ns"]
    require(all(type(v) is int and v >= 0 for v in stages.values()), "invalid timing")
    equal(sum(stages[k] for k in ("plan_cpu_ns", "grade_cpu_ns")), record["cpu_ns"], "CPU time")
    equal(sum(stages[k + "_ns"] for k in ("prepare", "solve", "choose", "rebuild", "score", "audit")),
          record["elapsed_ns"], "wall time")


def check(folder=REPORT):
    trial = folder / "trial"
    raw = {name: lf(trial / name) for name in
           ("plan.json", "observations.csv", "summary.json", "independent.json", "manifest.json")}
    excluded = lf(folder / "incident" / "PLAN.json")
    seeds = decode(raw["plan.json"])
    plans(seeds, decode(excluded))
    require(sha(excluded) == OLD_H and sha(raw["plan.json"]) == H, "plan fingerprint H")
    manifest, summary, review = (decode(raw[k + ".json"]) for k in ("manifest", "summary", "independent"))
    for obj, fields in ((manifest, {"sources", "environment", "files"}),
                        (summary, {"primary", "policies", "resources"}),
                        (review, {"primary", "policies", "resources", "verified", "review",
                                  "unit", "audited", "status4"})):
        require(set(obj) == set(HEADER) | fields, "report fields")
        equal({key: obj[key] for key in HEADER}, HEADER, "registration #32 H/C/B or header")
    registry(manifest)
    groups, limited = read_rows(raw["observations.csv"], seeds)
    accounting(review, summary, limited)
    gate = primary(groups["R30"])
    panels = {k: estimate(k, rows) for k, rows in groups.items()}
    for source, report in (("summary", summary), ("independent", review)):
        equal(report["primary"], gate, source + " primary decision")
        require(set(report["policies"]) == set(panels), source + " policies")
        for name, computed in panels.items():
            given = report["policies"][name].copy()
            ties = given.pop("multiple_best")
            require(ties is None if name == "candidate" else type(ties) is int and 0 <= ties <= N,
                    "invalid forecast ties")
            equal(given, computed, source + " paired statistics " + name)
    equal(review["policies"], summary["policies"], "forecast tie counts")
    # Last, check the text snapshot. Changes to the arithmetic must fail above
    # even if someone regenerated all the internal file hashes.
    for name in ("plan.json", "observations.csv", "summary.json"):
        require(sha(raw[name]) == manifest["files"][name], "member digest " + name)
    require(sha(raw["manifest.json"]) == MANIFEST, "manifest snapshot")
    require(sha(raw["independent.json"]) == INDEPENDENT, "independent snapshot")
    return dict(verified=True, **HEADER, excluded_count=N, overlap=0, sources=len(manifest["sources"]),
                csv_rows=sum(map(len, groups.values())), limited_indices=limited, primary=gate,
                policies=panels, forecast_ties_reported={k: v["multiple_best"]
                    for k, v in review["policies"].items()},
                scope="Text LF, local sources and paired CSV. Seal B compared only. No raw ZIP replay.")
