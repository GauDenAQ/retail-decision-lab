"""Re-solve all 48 plans from prior modules, never from the RDL-106 planner."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

from threadpoolctl import threadpool_limits

from research.reserve_design.design import solve_grid
from studies.capital import api as old
from studies.capital.policy import Portfolio
from studies.capital.contract import fingerprint
from pilots.reserves.robust import Robust
from .. import NOTICE, N, EPS, HISTORY, require
from .. import batch, seal

HERE = Path(__file__).resolve().parent
PIN = HERE/"PIN.json"


def verify_review(pin=None):
    raw = PIN.read_bytes()
    actual = {p.name: sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              for p in HERE.glob("*.py")}
    require(pin is None or seal.digest(raw) == pin, "wrong review hash")
    require(raw == seal.line(dict(disclaimer=NOTICE, sha256_lf=actual)), "review drift")
    return seal.digest(raw)


def reconstruct(seed):
    public = old.make_world(N, seed)[0]
    ledger = old.model.generate(public, {})
    tag = fingerprint({**public, "old": public["limit"]})
    safe, paths = solve_grid(ledger)
    grid = (safe, *paths["scalar"], *paths["conditional"])
    require(len(grid) == 43, "incomplete RDL-100 ladder")
    def originals(row):
        require(row["status"] == "FEASIBLE", "legacy policy failure")
        return [item["offer"] for item in row["rows"]]
    # Preserve the original order and alternatives for scenario_v2. Sort only at the end.
    base = originals(old.model.solve(ledger, {}))
    reference = originals(old.fixed(ledger, .05))
    tier = originals(old.model.baseline(ledger, {}))
    ten = originals(old.fixed(ledger, .10))
    scenario = Portfolio(ledger).solve([base, reference, tier])
    regional = Robust(ledger).solve()
    require(regional.status == scenario.status == "FEASIBLE", "legacy optimization failure")
    old_picks = dict(baseline=base, reference=reference, candidate=regional.picks,
                     scenario_v2=scenario.picks, fixed_10=ten)
    return tag, grid, {k: sorted(v) for k, v in old_picks.items()}


def compare(body, origin):
    tag, grid, original = origin
    require(body["input_hash"] == tag and len(body["plans"]) == len(grid) == 43,
            "wrong population or missing plan")
    compared = {}
    for j, (row, expected) in enumerate(zip(body["plans"], grid, strict=True)):
        require(row["key"] == expected.key and row["status"] == "FEASIBLE"
                and seal.canonical(row["picks"]) == seal.canonical(sorted(expected.picks)),
                f"origin mismatch grid[{j}] {expected.key}")
        require(abs(row["plan_value_k"] - expected.value) <= EPS
                and abs(row["upper_k"] - expected.value - expected.gap) <= EPS,
                "different RDL-100 objective or bound")
        compared[expected.key] = row["picks"]
    for k in HISTORY:
        require(seal.canonical(body["selected"][k]) == seal.canonical(original[k]),
                "origin mismatch " + k)
        compared[k] = original[k]
    require(len(compared) == 48, "nonunique origin key")
    return seal.stamp(compared)


def review(folder, seeds, manifest, tail, review_pin=None):
    trusted = verify_review(review_pin)
    # Full numeric verification first. It includes selection and the mapping to selected.
    panel = batch.inspect(folder, seeds, manifest, expected_tail=tail)
    origin_hashes = []
    previous = seal.stamp(manifest)
    with threadpool_limits(limits=1):
        for index, seed in enumerate(seeds, 1):
            env = seal.parse(gzip.decompress(batch.path_for(folder, index).read_bytes()))
            b = env["body"]
            require(b["index"] == index and b["seed"] == seed and b["previous"] == previous
                    and env["sha256"] == seal.stamp(b), "chain drift during origin check")
            origin_hashes.append(compare(b, reconstruct(seed)))
            previous = env["sha256"]
    batch.verify_binding(seeds, manifest)
    verify_review(trusted)
    require(previous == tail == panel["tail_sha256"], "unexpected chain end")
    return dict(disclaimer=NOTICE, review_sha256=trusted, mode=manifest["mode"],
                ladder_checks=43*len(seeds), historical_checks=5*len(seeds),
                origins_sha256=seal.stamp(origin_hashes), tail_sha256=tail,
                summary_sha256=panel["summary_sha256"])


def main(argv):
    try:
        flags = [a.split("=")[0] for a in argv if a.startswith("--")]
        require(len(flags) == len(set(flags)), "duplicate option")
        parser = argparse.ArgumentParser(allow_abbrev=False, description=NOTICE)
        parser.add_argument("mode", choices=("dry", "trial"))
        parser.add_argument("--out", required=True, type=Path)
        parser.add_argument("--tail-sha256", required=True)
        parser.add_argument("--review-sha256")
        parser.add_argument("--lock-sha256")
        parser.add_argument("--plan", type=Path)
        parser.add_argument("--count", type=int)
        opt = parser.parse_args(argv)
        require(seal.valid_hash(opt.tail_sha256), "missing retained tail")
        if opt.mode == "trial":
            require(opt.count is None and opt.plan is not None and seal.valid_hash(opt.review_sha256),
                    "requires original plan, freeze and reviewer hashes")
            verify_review(opt.review_sha256)
            seeds, manifest = batch.trial_manifest(opt.plan, opt.lock_sha256)
        else:
            require(opt.plan is None and opt.lock_sha256 is None, "dry inputs only")
            seeds, manifest = batch.dry_manifest(opt.count if opt.count is not None else 10)
        result = review(opt.out, seeds, manifest, opt.tail_sha256, opt.review_sha256)
    except Exception as exc:
        print(json.dumps(dict(disclaimer=NOTICE, error=str(exc) if isinstance(exc, ValueError)
                              else type(exc).__name__), ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    raise SystemExit(main(sys.argv[1:]))
