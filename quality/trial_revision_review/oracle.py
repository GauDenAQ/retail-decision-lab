"""Independent inspection of saved JSON. No import from RDL-57, RDL-71 or RDL-78."""

from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import ceil, erfc, exp, fsum, isclose, pi, prod, sqrt
from statistics import stdev
import json
import sys

import lab
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri, roots_legendre

from .commands import NOTICE, ROOT, TARGET

SOURCE = ROOT / "research/sequential/development.json"
K = 10_000
EFFECT = (13,34,38)
METHODS = ("adjacent","guard","union","fixed","bands")
SEEDS = range(5201,5231)


def check(cond,msg):
    if not cond:
        raise ValueError(msg)


def near(x,y,key,tol=1e-10):
    check(type(x) in (int,float) and isclose(x,y,abs_tol=tol,rel_tol=0), f"{key}: {x} != {y}")


def normalized(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def wire(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def payload(name):
    raw=json.loads((TARGET/name).read_bytes())
    out=raw["payload"]
    check(raw["disclaimer"]==out["disclaimer"]==NOTICE and out["posthoc"] is True,"header")
    check(raw["sha256"]==sha256(wire(out)).hexdigest(),"payload hash")
    check(out["source_sha256_lf"]==normalized(SOURCE),"source")
    return out


def deterministic(trace,scene,method,field):
    # Units of 1/20 thousand. No early exit with a single look per stratum.
    if "-" in scene:
        return deterministic(trace,"delayed",method,field)-deterministic(trace,"mixed",method,field)
    if "-" in method:
        a,b=method.split("-")
        return deterministic(trace,scene,a,field)-deterministic(trace,scene,b,field)
    v=trace["plans"][method]
    effects=EFFECT if scene=="benefit" else (0,34,-38)
    value=0
    for g,flow in enumerate(trace["traffic"]):
        count=v["pairs"][g]
        check(v["looks"][g]==1 and count>0, "early exit possible")
        days=ceil(count/(flow//7))
        check(v["days"][g]==days,"days")
        credit=effects[g]*count
        opportunity=max(0,effects[g])*(days+7*(scene=="delayed"))*flow
        value += credit if field=="during_k" else opportunity-credit
    return value


def corrections():
    corrected=payload("corrected.json")
    old=json.loads(SOURCE.read_bytes())
    changes={}
    total=0
    for part in ("methods","differences"):
        for scene,table in old[part].items():
            for method,fields in table.items():
                for field,prev in fields.items():
                    total+=1
                    new=corrected[part][scene][method][field]
                    label=".".join([part,scene,method,field])
                    if wire(prev)!=wire(new):
                        check(field in {"during_k","trial_loss_k"} and
                              scene in {"delayed","benefit","mixed","delayed-mixed"},label)
                        check(prev["se"]>0 and prev["ci95"]==[prev["mean"]]*2,label)
                        check(wire(dict(prev,se=0.,ci95=None))==wire(new),label)
                        cash=[deterministic(t,scene,method,field) for t in old["traces"]]
                        near(new["mean"],sum(cash)/600,label)
                        near(new["sd_seed"],stdev(cash)/20,label)
                        near(new["hi_seed"],max(cash)/20,label)
                        near(new["lo_seed"],min(cash)/20,label)
                        changes[label]=dict(path=label,old_se=prev["se"],old_ci95=prev["ci95"])
                        prev.update(se=0.,ci95=None)
                    if new["se"]==0:
                        check(new["ci95"] is None,label)
                    else:
                        check(new["se"]>0 and new["ci95"][0]<new["ci95"][1],label)
        check(wire(old[part])==wire(corrected[part]),part)
    check(total==corrected["statistics"]==1482 and len(changes)==len(corrected["changed"])==27,"counts")
    check(wire(changes)==wire({x["path"]:x for x in corrected["changed"]}),"change list")
    return total,len(changes)


def joint_tail(u,v,r):
    # Integrate the derivative of the bivariate normal CDF over correlation,
    # not either of the two observation axes.
    def density(x):
        return exp(-(u*u+v*v-2*u*v*x)/(2*(1-x*x)))/(2*pi*sqrt(1-x*x))
    integral,error=quad(density,0,r,epsabs=1e-15,epsrel=1e-12)
    check(error<1e-12,"correlation quadrature")
    return ndtr(-u)*ndtr(v)-integral


def maxvar(n):
    return float(sum(Fraction(9,4)*Fraction(7,20)**abs(i-j) for i,j in product(range(n),repeat=2)))


def designs(data):
    check(data["protocol_sha256_lf"]==normalized(TARGET/"PROTOCOL.md"),"protocol")
    check(set(data["designs"])==set(map(str,range(1,13))),"grids")
    count=boxes=0
    for n in range(1,13):
        d=data["designs"][str(n)]
        arms=d["arms"]
        check(set(arms)==set(METHODS),"arms")
        check(arms["fixed"][0][0]==n and len(arms["fixed"])==1,"fixed look")
        near(arms["fixed"][0][1],-ndtri(1/60)*sqrt(maxvar(n)/n),"fixed")
        m=min(n,4)
        check(len(d["proof"])==m,"look count")
        a=0
        prior=None
        total=0.
        for t,q in enumerate(d["proof"],1):
            count+=1
            b=ceil(n*t/m)
            alpha=(b*b-a*a)/(60*n*n)
            check(q["block"]==b and all(len(arms[k])==m and arms[k][t-1][0]==b
                                        for k in ("bands","adjacent","union","guard")),"look dates")
            near(q["alpha"],alpha,"spending",1e-15)
            z=arms["bands"][t-1][1]
            check(z>0,"positive threshold")
            near(arms["guard"][t-1][1],1.5*arms["adjacent"][t-1][1],"guard")
            near(arms["union"][t-1][1],-ndtri(alpha)*sqrt(maxvar(b)/b),"union")
            if a==0:
                integral=upper=erfc(z*sqrt(b/(2*maxvar(b))))/2
            else:
                grid=np.linspace(a*0.65**2,maxvar(a),65)
                # Sum covariance entries involving a new observation directly.
                added=sum(2.25*.35**abs(i-j) for i in range(b) for j in range(b) if max(i,j)>=a)
                integral=upper=0.
                for lo,hi in zip(grid,grid[1:]):
                    boxes+=1
                    big=hi+added
                    u,v,r=z*sqrt(b/big),prior*sqrt(a/lo),sqrt(lo/big)
                    exact=joint_tail(u,v,r)
                    # Summation by parts includes the remaining tail.
                    x=u+np.arange(513)/128
                    cdf=ndtr((v-r*x)/sqrt(1-r*r))
                    ceiling=float(cdf[0]*ndtr(-u) + np.dot(np.diff(cdf),ndtr(-x[1:])))
                    check(exact<=ceiling+2e-14 and ceiling<alpha,"unsafe corner")
                    integral=max(integral,exact)
                    upper=max(upper,ceiling)
            check(upper<alpha,"alpha")
            near(q["upper"],upper,"upper",2e-13)
            near(q["integral"],integral,"integral",2e-13)
            near(upper,alpha*(1-1e-8),"target",2e-13)
            total+=upper
            prior=z
            a=b
        check(3*total<.05,"family spend")
    return count,boxes


def environments():
    ramps=[.65+.85*i/11 for i in range(12)]
    zero=[0.]*12
    high=[1.5]*12
    return {"clean":([1.]*12,0,zero),"edge":(high,.35,zero),"outside":(high,.75,zero),
            "jump":([.65]*3+[1.5]*9,.35,zero),"ramp":(ramps,.35,zero),
            "fall":(ramps[::-1],.35,zero),"bias":(high,.35,[0.]*3+[.6]*9)}


def covariance(case):
    s,r,b=environments()[case]
    return np.array([[s[i]*s[j]*r**abs(i-j) for j in range(12)] for i in range(12)]),np.array(b)


@lru_cache(None)
def probability(case,thresholds):
    # Joint likelihood of all previous observations, directly from the
    # determinant and precision matrix. Only the last conditional law uses CDF.
    cov,bias=covariance(case)
    k,z=map(np.array,zip(*thresholds))
    a=(np.arange(12)<k[:,None])/np.sqrt(k[:,None])
    mu=a@bias
    sigma=a@cov@a.T
    p=ndtr((mu[0]-z[0])/sqrt(sigma[0,0]))
    x,w=roots_legendre(48)
    for j in range(1,len(z)):
        lower=-1.5
        rad=(z[:j]-lower)/2
        axes=[lower+(x+1)*r for r in rad]
        grid=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,j)
        weights=np.prod(np.meshgrid(*(w*r for r in rad),indexing="ij"),axis=0).ravel()
        block=sigma[:j,:j]
        centered=grid-mu[:j]
        precision=np.linalg.inv(block)
        density=np.exp(-.5*((centered@precision)*centered).sum(axis=1))
        density/=sqrt((2*pi)**j*np.linalg.det(block))
        mean=mu[j]+(centered@precision)@sigma[:j,j]
        sd=sqrt(np.linalg.det(sigma[:j+1,:j+1])/np.linalg.det(block))
        p+=np.dot(weights,density*ndtr((mean-z[j])/sd))
    return float(p)


def allocation(flow):
    alternatives=[]
    for g,t in enumerate(flow):
        menus=[]
        for n in range(20,241,20):
            days=ceil(n/(t//7))
            if days<=28:
                menus.append((Fraction((t*(4+3*g))**2,n), n*(g+1)+days*(4+2*g),n))
        alternatives.append(menus)
    price,spent,sizes=min((sum(x[0] for x in seq),sum(x[1] for x in seq),[x[2] for x in seq])
                          for seq in product(*alternatives) if sum(x[1] for x in seq)<=950)
    return spent,sizes


def path_scores(x,flow,sizes,design,key,effects):
    # Money and number of successes remain integers until final reporting.
    people=np.zeros(K,np.int64)
    earnings=np.zeros(K,np.int64)
    wins=np.zeros(K,np.int64)
    for g,t in enumerate(flow):
        n=sizes[g]
        marks=design[str(n//20)]["arms"][key]
        cap=t//7
        live=np.ones(K,bool)
        delta=effects[g]
        for k,upper in marks:
            value=x[:,g,k-1]/sqrt(k)+delta*sqrt(10*k)/(20*(4+3*g))
            release=(value>upper)&live
            done=live&((value< -1.5)|release|(20*k==n))
            day=ceil(k*20/cap)
            received=min(n,cap*day)
            people[done]+=received
            fee=(1+g)*received+(4+2*g)*day
            earnings[done]+=received*delta-20*fee
            earnings[release]+=delta*t*(90-day)
            wins[release]+=1
            live[done]=False
        check(not live.any(),"unfinished")
    flag=(wins>0).astype(np.int64) if not any(effects) else wins
    return flag,earnings,people


def drift_panel():
    data=payload("drift.json")
    check(data["replications"]==K and len(data["traces"])==30,"coverage")
    check(data["primary"]==data["summary"]["edge.null"]["bands"]["fwer"],"primary")
    check(set(data["scenarios"])==set(environments()),"scenarios")
    for case,settings in environments().items():
        for observed,want in zip(data["scenarios"][case],settings,strict=True):
            check(np.allclose(observed,want,atol=1e-14,rtol=0),"scenario "+case)
    check(data["fields"]==dict(null=["fwer","profit_k","pairs"],benefit=["power","profit_k","pairs"]),"columns")
    moments=defaultdict(list)
    predicted=defaultdict(list)
    for seed,trace in zip(SEEDS,data["traces"],strict=True):
        check(seed==trace["seed"],"seed")
        flow=trace["traffic"]
        spent,n=allocation(flow)
        check(spent==trace["commitment_k"] and n==trace["pairs"],"allocation")
        noise=np.random.default_rng(np.random.SeedSequence(seed,spawn_key=(57,0))).standard_normal((K,3,12))
        if sys.platform=="win32":
            check(sha256(noise.astype("<f8").tobytes()).hexdigest()==trace["noise_hash"],"noise")
        for case in environments():
            cov,bias=covariance(case)
            shock=(noise@np.linalg.cholesky(cov).T+bias).cumsum(axis=2)
            for key in METHODS:
                arms=[data["designs"][str(i//20)]["arms"][key] for i in n]
                risk=1-prod(1-probability(case,tuple(map(tuple,arm))) for arm in arms)
                predicted[case,key].append(risk)
            for truth,effects in (("null",(0,0,0)),("benefit",EFFECT)):
                units=(1 if truth=="null" else 3,20,1)
                scores={key:path_scores(shock,flow,n,data["designs"],key,effects) for key in METHODS}
                for other in ("guard","union"):
                    scores["bands-"+other]=tuple(x-y for x,y in zip(scores["bands"],scores[other]))
                for key,arrays in scores.items():
                    for j,(arr,unit,field) in enumerate(zip(arrays,units,data["fields"][truth],strict=True)):
                        mu=int(arr.sum())/(K*unit)
                        variance=float(np.var(arr.astype(float),ddof=1))/(unit**2)
                        moments[case+"."+truth,key,field].append((mu,variance))
                        if key in METHODS:
                            near(trace["cells"][case][truth][key][j],mu,"trace")
    count=0
    max_error=0.
    for (scenario,key,field),series in moments.items():
        count+=1
        cell=data["summary"][scenario][key][field]
        avg=fsum(x for x,_ in series)/30
        se=sqrt(fsum(v for _,v in series)/(900*K))
        near(cell["mean"],avg,"mean")
        near(cell["se"],se,"se")
        if se:
            for actual,sign in zip(cell["ci95"],(-1,1),strict=True):
                near(actual,avg+1.96*sign*se,"interval")
        else:
            check(cell["ci95"] is None,"zero variance")
        if field=="fwer":
            case=scenario.split(".")[0]
            a,_,b=key.partition("-")
            value=(fsum(predicted[case,a])-fsum(predicted[case,b]))/30
            near(cell["integral"],value,scenario+"."+key,1e-9)
            max_error=max(max_error,abs(value-cell["integral"]))
    check(count==sum(len(d) for t in data["summary"].values() for d in t.values())==294,"cells")
    return count, max_error
