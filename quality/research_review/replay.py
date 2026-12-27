"""Optional fresh solves. Compare untimed decision records to the saved first draw."""

import json

import lab  # noqa: F401
from research.coordination_limits.api import compare

from .common import EXCEPTION, NOTICE, digest, need, pairs
from .ledger import ledger


def main():
    targets = [r for r in pairs() if r["seed"] != EXCEPTION and r["rep"] == 0]
    need(
        len(targets) == 60 and len({(r["seed"], r["scenario"]) for r in targets}) == 60, "coverage"
    )
    counters = dict(matched=0, ledgers=0)
    phases = {
        key: dict(any_limit=0, final_limit=0, recovered=0, example=None)
        for key in ("base", "shift")
    }
    mismatched = []
    for item in targets:
        seed, case = item["seed"], item["scenario"]
        record, _ = compare(seed, case, reverse=bool(seed % 2))
        counters["ledgers"] += ledger(record)
        proof = record["proofs"]["candidate"]
        stops = any(
            p["status"] == "node_limit" for leaf in proof["branches"] for p in leaf["passes"]
        )
        phases[case]["any_limit"] += int(stops)
        phases[case]["final_limit"] += int(proof["reason"] == "node_limit")
        if stops and proof["reason"] == "solved":
            phases[case]["recovered"] += 1
            if phases[case]["example"] is None:
                phases[case]["example"] = dict(
                    seed=seed, passes=[p for leaf in proof["branches"] for p in leaf["passes"]]
                )
        if digest(record) != item["record_hash"]:
            mismatched.append(
                dict(
                    seed=seed,
                    scenario=case,
                    same_market=item["input_hash"] == record["input_hash"],
                    unchanged={
                        s: digest(record["decisions"][s]) == item[s]["decision_hash"]
                        for s in ("original", "candidate")
                    },
                    stop={s: p["reason"] for s, p in record["proofs"].items()},
                )
            )
        else:
            ledger(record, item)
            counters["matched"] += 1
    print(
        json.dumps(
            dict(notice=NOTICE, **counters, mismatched=mismatched, phases=phases),
            ensure_ascii=False,
        )
    )
    return 2 if mismatched else 0


if __name__ == "__main__":
    raise SystemExit(main())
