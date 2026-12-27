"""Optional in-memory optimization experiment. Never called from verification."""
from __future__ import annotations

import json
import os
import sys

for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

from .boundary import PARAMS, pinned, proof_hash
from .diagnose import diagnose, host
from .inputs import DISCLAIMER, make_world, same, verify_core
from .ledger import PLANS
from retail_lab import integrated


def trial():
    verify_core()
    check = diagnose()
    if not check["ok"]:
        return check
    archive, plans = pinned()
    actual = integrated.build("smoke",98001,PARAMS)
    for key in ("P02","P03","P04"):
        same(actual["upstream"][key]["policy"]["rows"],archive["upstream"][key]["policy"]["rows"],
             "upstream decision "+key)
        same(actual["upstream"][key]["input_sha256"],check["probe"]["digests"][key],key+" input")
    same(actual["upstream"]["P03"]["policy"]["objective"],check["local_objective"]["objective"],
         "native P03 objective")
    chosen = integrated.coordinate(actual)
    _,truth = make_world(80,98001)
    records = {}
    for name in PLANS:
        p = chosen[name]
        action = [[r[k] for k in ("id","offer","staff")] for r in p["rows"]]
        frozen = [[r[k] for k in ("id","offer","staff")] for r in plans[name]["rows"]]
        same(action,frozen,name+" actions")
        same(p["unscheduled"],plans[name]["unscheduled"],name+" pending")
        records[name] = action
        settled = integrated.settle(actual,p,truth)
        figures = check["local_figures"][name]
        for k in ("net","reserve","expected_cost","contacts","channel_load","peak_load"):
            same(p[k],figures[k],name+"."+k)
        for k in ("simulated_spend","simulated_net"):
            same(settled[k],figures[k],name+"."+k)
    same(chosen["preferred"],check["local_figures"]["preferred"],"preference")
    same(proof_hash(records),check["action_sha256"],"all actions")
    return dict(disclaimer=DISCLAIMER,host=host(),ok=True,mode="fresh_in_memory_only",
                reference_equal=check["public_match"],action_sha256=check["action_sha256"],
                proof_sha256=check["proof_sha256"], preferred=chosen["preferred"],
                local_figures=check["local_figures"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = trial()
    print(json.dumps(out,allow_nan=False,ensure_ascii=False,sort_keys=True))
    raise SystemExit(int(not out["ok"]))
