"""Post hoc dependence of paired audit residuals across the three scenarios."""

import json
from itertools import product
from math import sqrt
from pathlib import Path

from .oracle import DEV,NOTICE,CASES,batch,predictions,np,close,check
from .versions import evidence
from research.uplift import api

HERE=Path(__file__).resolve().parent


def covariance(x,r,t,q):
    ids=np.arange(len(x.uid))
    # Shared logged arm A and shared Uniform U. For thresholded outcomes in
    # scenarios c,d, E[Yc Yd | A=a] = min(pc,a, pd,a).
    signed=np.eye(3)[r]-np.eye(3)[t]
    p=[x.potential(c) for c in CASES]
    bias=[(v-q)[ids,r]-(v-q)[ids,t] for v in p]
    second=x.margin[:,None]**2*signed**2/x.prop
    out=np.empty((3,3))
    for c,d in product(range(3),repeat=2):
        cross=np.minimum(p[c],p[d])-q*(p[c]+p[d])+q*q
        out[c,d]=(second*cross).sum()-(x.margin**2*bias[c]*bias[d]).sum()
    return out


def compute():
    data=evidence()
    cov=np.zeros((3,3))
    for seed,row in zip(DEV,data["paired"],strict=True):
        check(row["seed"]==seed,"identity")
        r=api.run(seed)
        x=batch(seed,0)
        q=predictions(x,r["fit"],"T",8)
        a,b=(np.fromiter(map(int,r["actions"][k]),int) for k in ("R","T"))
        m=covariance(x,a,b,q)
        for i,c in enumerate(CASES):
            close(m[i,i],row["cases"][c]["variance_k2"],"diagonal",1e-6)
        cov+=m/(len(DEV)**2)
    sd=np.sqrt(cov.diagonal())
    corr=cov/np.outer(sd,sd)
    err=np.array([data["results"][c]["aipw_error_k"] for c in CASES])
    diff_sd=sqrt(cov[0,0]+cov[2,2]-2*cov[0,2])
    return dict(disclaimer=NOTICE,development_only=True,cases=list(CASES),cov_k2=cov.tolist(),
                corr=corr.tolist(),future_minus_null_error_k=float(err[0]-err[2]),
                future_minus_null_sd_k=diff_sd)


if __name__=="__main__":
    print(json.dumps(compute(),ensure_ascii=False,allow_nan=False))
