"""Read saved results without calling a decision optimizer."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import lab
import numpy as np
from projects.P06.audit import settlement

from .audit import audit
from .conditional import compute
from .legacy import certificate
from .ledger import prepare, transact
from .spec import CASES, DISCLAIMER, METHODS, OFF, Rule, digest, instance, observed, path
from .study import SEEDS, check, file_hashes, summarize

HERE = Path(__file__).resolve().parent


def _legacy(entry):
    seed = entry["seed"]
    d, truth = instance(seed)
    proof = certificate(seed, digest(observed(d)))
    report = entry["legacy"]
    check(report["count"] == proof["count"], "missing V1 action")
    shifted = {**d}
    for k, raw in [("base","demand"), ("wallet","demand"), ("interest","sensitivity")]:
        shifted[k] = np.rint(d[k]*truth[raw]).astype(np.int64)
    for k, chosen in proof["anchors"].items():
        card = report[k]
        realized = settlement(shifted, None if chosen == OFF else chosen._asdict())
        check(list(chosen) == card["rule"]
              and proof["ledgers"][chosen]["net_vnd"] == card["forecast_vnd"]
              and realized["net_vnd"] == card["score_vnd"], "V1 forecast or actual")
    base = proof["ledgers"][proof["anchors"]["reference"]]
    for kind in ("same", "best_positive"):
        a = proof[kind]
        if a is None:
            check(report[kind] is None, "unknown alternative")
            continue
        other, card = proof["ledgers"][a], report[kind]
        check(card["rule"] == list(a) and card["delta_vnd"] == other["net_vnd"]-base["net_vnd"]
              and card["saved_reward_vnd"] == base["returned_vnd"]-other["returned_vnd"]
              and card["margin_change_vnd"] + card["saved_reward_vnd"] == card["delta_vnd"]
              and card["switched_change_vnd"] == other["stimulated_vnd"]-base["stimulated_vnd"],
              "incorrect decomposition")


def _case(record, group, line):
    errors = audit(record)
    check(not errors, errors)
    c = record["scenario"]
    row = group["cases"][c]
    check(row["record_sha256"] == sha256(line).hexdigest()
          and row["methods"] == record["methods"]
          and row["input_hash"] == record["input_hash"]
          and row["selected"] == [record["menu"][i] for i in record["decisions"]["candidate"]],
          "paired evidence")
    d, truth = instance(group["seed"])
    history = path(truth, c)
    check(row["states"] == history.states and row["signals"] == history.signals
          and row["signal_errors"] == sum(a!=b for a,b in zip(history.states,history.signals))
          and row["state_repeat"] == sum(a==b for a,b in zip(history.states,history.states[1:])),
          "state diagnostics")
    # In the primary supplement, no-pull was calculated with the scalar ledger.
    # Check the same sensitivity here via vectorized ticket settlement.
    for k in ("candidate", "threshold"):
        total = 0
        for t,j in enumerate(record["decisions"][k]):
            tape = prepare(d, history.states[t], history.noise[t])
            v, moved = transact(tape, Rule(*record["menu"][j]), np.zeros(record["n"],bool), False)
            check(not moved.any(), "movement despite prohibition")
            total += int(v.sum())
        check(row["no_pull"][k] == total, "counterfactual discrepancy")
    return record["policy_hashes"]


def verify():
    folder = HERE/"development"
    manifest = json.loads((folder/"manifest.json").read_bytes())
    check(set(manifest["files"]) == {"pairs.json","records.jsonl.gz","setup.json","summary.json"},
          "wrong outputs")
    for name, expected in manifest["files"].items():
        raw = (folder/name).read_bytes()
        check(sha256(raw if name.endswith(".gz") else raw.replace(b"\r\n",b"\n")).hexdigest() == expected,
              "changed "+name)
    check(file_hashes() == json.loads((folder/"setup.json").read_bytes())["sources"],
          "changed sources")
    rows = json.loads((folder/"pairs.json").read_bytes())["entries"]
    check([x["seed"] for x in rows] == list(SEEDS), "missing seed")
    count = 0
    with gzip.open(folder/"records.jsonl.gz","rb") as f:
        for entry in rows:
            _legacy(entry)
            trees = []
            for c in CASES:
                line = f.readline()
                record = json.loads(line)
                check((record["seed"],record["scenario"]) == (entry["seed"],c), "wrong identity")
                trees.append(_case(record,entry,line))
                count += 1
            check(all(a == trees[0] for a in trees), "different policies for same input")
            if count%20 == 0:
                print(count, "verified", flush=True)
        check(not f.read(), "extra record")
    check(summarize(rows) == json.loads((folder/"summary.json").read_bytes()), "statistics")
    check(compute() == json.loads((HERE/"conditional.json").read_bytes()), "conditional summary")
    return dict(disclaimer=DISCLAIMER, records=count, methods=len(METHODS),
                score_ledgers=count*len(METHODS), distinct_inputs=len(rows))


def main():
    print(DISCLAIMER, flush=True)
    try:
        print(json.dumps(verify(), ensure_ascii=False))
        return 0
    except (ValueError, TypeError, ArithmeticError, OSError, KeyError, RuntimeError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

