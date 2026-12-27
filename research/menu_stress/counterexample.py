"""Post-hoc constructive sign reversal at identical q, K and segment shares."""
import argparse
import json
from statistics import fmean
import numpy as np

from . import TEST, NOTICE
from .audit import HERE, read, near, require
from .adversary import coefficients
from .witness import vector, check


def contrast(record, proof, q):
    if type(q) not in (int,float) or not 0 < q <= 1-proof["selective_limit"]:
        raise ValueError("This construction only interpolates down from break-even coverage")
    require(record['seed']==proof['seed'] in TEST, 'Mismatch')
    A,V,C = coefficients(record)
    # Shrink the surviving fraction of each type by the same factor.
    retained = (1-vector(proof["limit"],1000,5))*q/(1-proof["selective_limit"])
    require(np.min(retained)>=0 and np.max(retained)<=1 and abs(retained.mean()-q)<1e-9,
            "Invalid consideration profile")
    require(max(abs(A@(1-retained)))<1e-6, "Signal or segment drift")
    v,c = V["option"],C["option"]
    actual = float(v@retained-c)
    near(actual,c*(q/(1-proof["selective_limit"])-1),1e-5)
    return dict(seed=record['seed'],coverage=q,uniform=float(v.sum()*q-c),selective=actual,
                cost=float(c),break_even_excluded=proof["selective_limit"])


def summary():
    results = check()
    proofs = read(HERE/'witnesses.json')['records']
    records = read(HERE/'decisions.json')['records']
    cases = [contrast(d,w,.5) for d,w in zip(records,proofs)]
    smallest = min(range(len(proofs)),key=lambda j: proofs[j]['selective_limit'])
    return dict(**results,unit='nghìn đồng / 12 tháng / 1.000 hồ sơ',
                uniform_limit_mean=fmean(r['uniform_limit'] for r in proofs),
                selective_limit_mean=fmean(r['selective_limit'] for r in proofs),
                stress75={k:fmean(r['scores'][k] for r in proofs) for k in proofs[0]['scores']},
                example70=contrast(records[smallest],proofs[smallest],.7),
                uniform50=fmean(r['uniform'] for r in cases),
                selective50=fmean(r['selective'] for r in cases),
                reversals=sum(r['uniform']>0>r['selective'] for r in cases), cases50=cases)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=NOTICE)
    parser.parse_args()
    print(json.dumps(summary(),ensure_ascii=False,allow_nan=False,indent=2))
