"""Measure a fixed synthetic case under two NumPy dispatch configurations."""
from quality.settlement_review.diagnose import fingerprint, tag
from quality.settlement_review.market_probe import main as market
from quality.settlement_review.profiles import numerical_reference
from quality.settlement_review.precision import bits
from numpy._core._multiarray_umath import __cpu_features__ as flags, __cpu_dispatch__ as dispatch
from os import getenv
import json

probe,products,values,w,t = fingerprint()
m = market()
ref = numerical_reference()
report = dict(probe=probe, npy=getenv("NPY_DISABLE_CPU_FEATURES"),
              available={k:flags.get(k) for k in dispatch}, price=tag(m["calls"]),
              proposed=m["proposed"],
              delta={k:{i:bits(b)-bits(a) for i,(a,b) in enumerate(zip(ref[k],t[k]))
                     if bits(b)!=bits(a)} for k in ref})
print("SIMD_PROBE",json.dumps(report,ensure_ascii=False,separators=(",",":")))
for index,values in enumerate(m["calls"]):
    print("MARKET_CALL",index,json.dumps(values,separators=(",",":")))
