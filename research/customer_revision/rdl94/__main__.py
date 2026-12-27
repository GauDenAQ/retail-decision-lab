"""Offline, read-only retrospective of the P11 ledgers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import fmean

from threadpoolctl import threadpool_limits

from research.merchant import SCENES, trial
from .. import experiment as exp
from . import NOTICE, VERSION, merchant

HERE = Path(__file__).resolve().parent
LOCK = HERE / "SOURCE_LOCK.json"


def sources():
    paths = [*sorted(HERE.glob("*.py")), *(exp.HERE / (k + ".json") for k in exp.PHASES)]
    return dict(disclaimer=NOTICE, revision=VERSION, parent_sha256_lf=exp.verify_lock(),
                sha256_lf={p.relative_to(exp.ROOT).as_posix(): exp.sha(p) for p in paths})


def check_lock():
    exp.require(exp.read(LOCK) == sources(), "source or evidence changed")
    return exp.sha(LOCK)


def verify(phase):
    pin = check_lock()
    exp.require(phase in exp.PHASES, "unknown phase")
    data = exp.read(exp.HERE / (phase + ".json"))
    exp.require(data["phase"] == phase and data["lock_sha256_lf"] == exp.verify_lock(), "panel")
    rows = data["merchant"]["rows"]
    dev = phase == "development"
    seeds = list(trial.seeds("development" if dev else "evaluation"))
    exp.require([r["seed"] for r in rows] == seeds and len(set(seeds)) == (12 if dev else 100),
                "panel membership")
    digest, count, gaps = sha256(), 0, []
    for row in rows:
        seed = row["seed"]
        old, new, filtered = merchant.compare(seed)
        errors = merchant.audit(new)
        exp.require(not errors, f"{seed} {errors}")
        exp.require(old["actions_hash"] == row["old_sha256"] and
                    new["actions_hash"] == row["new_sha256"] and
                    all(row[k] == v for k, v in filtered.items()), "choices or filter")
        delta = []
        for scene in SCENES:
            current = new["worlds"][scene]["methods"]
            delta.append(current["candidate"]["score"] - current["reference"]["score"])
            for name in exp.NAMES:
                values, choices = [], []
                for record in (old, new):
                    branch = record["worlds"][scene]
                    values.append(branch["methods"][name])
                    choices.append(branch["perfect"] if name == "perfect" else record["choices"][name])
                changed = sum(a != b for a, b in zip(*choices, strict=True))
                fields = ("score", "spend", "selected", "misdirected", "active", "newly_active")
                rebuilt = dict(changed=changed, **{k: [v[k] for v in values] for k in fields})
                exp.same(row["branches"][scene][name], rebuilt, tol=1e-7)
                totals = [int(current[name][k]) for k, _ in merchant.FLOWS]
                digest.update(trial.canonical([seed, scene, name, totals]))
                count += 1
        gaps.append(fmean(delta))
    gap = exp.contrast(gaps)
    exp.same(data["merchant"]["summary"]["equal"]["new_gap"], gap, tol=1e-7)
    exp.require(pin == check_lock(), "source changed during replay")
    return dict(disclaimer=NOTICE, audit=VERSION, phase=phase, seeds=len(seeds),
                ledgers=count, totals=count * len(merchant.FLOWS), totals_sha256=digest.hexdigest(),
                gap_thousand=gap, lock_sha256_lf=pin)


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("phase", choices=exp.PHASES)
    with threadpool_limits(limits=1):
        result = verify(parser.parse_args().phase)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
