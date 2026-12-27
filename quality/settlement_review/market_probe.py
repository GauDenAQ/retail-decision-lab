"""Measure P02 transcendental results for the sole public integration fixture."""
import json
import os
import sys
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
from .inputs import DISCLAIMER, load, proposals
from .diagnose import fingerprint, tag
from .boundary import pinned
from projects.P02 import market
import numpy as np


class Measured:
    def __init__(self):
        self.calls = []

    def __getattr__(self,k):
        return getattr(np,k)

    def _capture(self,name,x):
        y = getattr(np,name)(x)
        self.calls.append([name,[float(a).hex() for a in x],[float(b).hex() for b in y]])
        return y

    def exp(self,x):
        return self._capture("exp",x)

    def log1p(self,x):
        return self._capture("log1p",x)


def main():
    probe,products,values,w,t = fingerprint()
    archive,plans = pinned()
    pid = "P02"
    spec = archive["upstream"][pid]
    model,_ = load(pid)
    measured = Measured()
    market.np = measured
    try:
        rows = list(proposals(pid,model,products[pid],spec["policy"]["rows"],spec["config"]))
    finally:
        market.np = np
    return dict(disclaimer=DISCLAIMER,host=probe["host"],calls=measured.calls,proposed=tag(rows))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    print(json.dumps(main(),ensure_ascii=False,separators=(",",":")))
