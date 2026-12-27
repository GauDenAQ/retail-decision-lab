"""Reproduce the old behaviors and drive the same four mutations through the added API."""
from copy import deepcopy
import json

import numpy as np
from threadpoolctl import threadpool_limits

from .__main__ import HERE,check_versions
from .inputs import NOTICE,check,cohort,parse
from .replay import compare
from .probes import probe,sample,rejected


def comparison():
    from research.funding_stress.verified.api import bridge, verify_case
    check_versions()
    legacy = probe()
    compare(parse((HERE/"probes.json").read_bytes()),legacy,"legacy")
    a,m,b = sample()
    valid = dict(main=a, menu=m, bridge=b)
    result = verify_case(valid,250)
    protected = {}
    for name in ("score","fee","price"):
        case = deepcopy(valid)
        if name == "score":
            case["menu"]["base"]["dated"]["score_k"] = 1e8
        elif name == "fee":
            case["menu"]["plans"]["dated"]["rows"][0]["fee"] = -1
        else:
            case["menu"]["plans"]["dated"]["price"]["unknown"] = 42
        protected[name] = rejected(lambda: verify_case(case,250))
    profile,_ = cohort(4501)
    d = np.arange(398)
    need = profile.P*(.018*((1<=d)&(d<92))+.030*((12<=d)&(d<194))+.022*((24<=d)&(d<389)))
    supply = np.zeros((256,398))
    compare(bridge(supply,need,profile.P*.02)["gap_k"],legacy["keep_original_gap_k"])
    protected["buffer"] = rejected(lambda: bridge(supply,need,float("inf")))
    check(all(protected.values()),"unblocked malformed input")
    for key,row in result["methods"].items():
        old = b["methods"][key]
        for name,target in old.items():
            compare(row[name],target,name,1e-6)
        net = old["score_k"]+250*(b["keep_k_days"]-old["shortage_k_days"])/3650000
        compare(row["score_vs_keep_k"],net,key,1e-6)
    check_versions()
    return dict(notice=NOTICE, historical=legacy, verified_rejections=protected,
                valid_effects_250bp_k=result["dated_minus_bucket_k"])


if __name__=="__main__":
    with threadpool_limits(limits=1):
        print(json.dumps(comparison(),indent=2,ensure_ascii=False,allow_nan=False))
