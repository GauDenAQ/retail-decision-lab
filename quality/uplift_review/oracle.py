"""Development-only oracle. Only the common synthetic population is imported."""

from dataclasses import dataclass
from math import fsum
import lab
import numpy as np
from scipy.special import expit
from src.retail_lab.world import make_world

NOTICE="Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
DEV=range(8801,8833)
CASES=("future","shock","null")
FEES=np.array((0,4,12))
METHODS=("none","risk","ratio","T","R")
DESIGN=np.array([[7,3,10],[7,10,3],[8,6,6]])/20
GRID={"T":(2,8,32),"R":(8,32,128)}


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def close(x,y,msg,tol=1e-7):
    check(np.allclose(x,y,atol=tol,rtol=0),msg)


@dataclass
class Batch:
    day:int
    uid:np.ndarray
    z:np.ndarray
    margin:np.ndarray
    g:np.ndarray
    arm:np.ndarray
    observed:np.ndarray
    u:np.ndarray
    base:np.ndarray
    shifts:np.ndarray
    budget:int

    @property
    def prop(self):
        return DESIGN[self.g]

    def potential(self,case):
        check(case in CASES and (self.day==0 or case=="future"), "scene")
        z=np.tile(self.base[:,None],(1,3))
        if case!="null":
            z[:,1:]+=self.shifts-0.8*(case=="shock")
        return expit(z)

    def y(self,case):
        return (self.u<self.potential(case)[np.arange(len(self.uid)),self.arm]).astype(float)


def batch(seed,day):
    check(seed in DEV,"public development only")
    index=(-240,-120,0).index(day)
    n=(32768,8192,4096)[index]
    missing=(.08,.15,.24)[index]
    streams=np.random.SeedSequence([seed,88,index]).spawn(3)
    profile=sum(int(v)<<(32*i) for i,v in enumerate(streams[0].generate_state(4)))
    w,h=make_world(n,profile)
    level=w["activity"]
    old=np.clip(level+w["rng"].normal(.16,.19,n),0.,1.)
    idx=np.nonzero(w["consent"] & (old-level>=.08) & (level<=.65) & (w["recent"]<=1))[0]
    mask=w["rng"].uniform(size=n)[idx]<missing
    d=w["digital"][idx]
    g=np.where(mask,2,(d>=.5).astype(int))
    uid=idx+(0,32768,40960)[index]
    assignment=np.random.default_rng(streams[1]).uniform(size=n)[idx]
    arm=np.where(assignment<DESIGN[g,0],0,np.where(assignment>=1-DESIGN[g,2],2,1))
    obs=day+90+np.random.default_rng(streams[2]).integers(6,size=n)[idx]
    a=3*(level[idx]-.4)
    b=2*d-1
    c=4*((old-level)[idx]-.25)
    f=w["recent"][idx]
    seg=w["segment"][idx]-1
    interaction=2*b*(level[idx]-.4)
    z=np.column_stack([np.ones_like(a),a,b,c,f,seg,interaction,mask])
    z[mask,2]=z[mask,6]=0.
    base=1.22*a+.30*b-.64*c-.18*f+.12*seg-.45+.00028*day
    shifts=np.stack((.34+.97*b+.22*a-.43*f-.15*c+.12*interaction,
                     .19-.70*b+.24*c-.36*f+.17*seg),axis=1)*h["demand"][idx,None]
    margin=np.minimum(270,70+w["spend"][idx]*.009)
    return Batch(day,uid,z,margin,g,arm,obs,h["u"][idx],base,shifts,3*n//4)


def check_log(x,posted):
    counts=np.array([[np.sum((x.g==g)&(x.arm==a)) for a in range(3)] for g in range(3)])
    check(counts.min()>0 and np.array_equal(counts,posted["counts"]),"assignment counts")
    check(posted["day"]==x.day and posted["last"]==int(max(x.observed))
          and posted["n"]==len(x.uid) and posted["fee_k"]==int(FEES[x.arm].sum()),"timing/fee")
    for a in range(3):
        w=1/x.prop[x.arm==a,a]
        close(posted["ess"][a],fsum(w)**2/fsum(w*w),"ESS")
    # Union bound on losing any cell, conditional only on the public covariates.
    return float(((1-DESIGN)**counts.sum(1)[:,None]).sum())


def predictions(x,fit,k,p):
    if k=="T":
        return expit(x.z@np.array(fit["weights"][k][str(p)]).T)
    b=expit(x.z@np.array(fit["weights"]["T"]["8"][0]))
    change=x.z@np.array(fit["weights"]["R"][str(p)]).T
    return np.column_stack((b,np.clip(change+b[:,None],0,1)))


def check_models(x,fit):
    # Stationarity of ridge logistic losses and a separate QR least-squares
    # certificate for the R learner, recomputing fold-specific marginal scores.
    z=x.z
    y=x.y("future")
    for lam in GRID["T"]:
        for a in range(3):
            mask=x.arm==a
            beta=np.array(fit["weights"]["T"][str(lam)][a])
            score=z[mask].T@(y[mask]-expit(z[mask]@beta))
            close(score,beta*np.array([.01]+[lam]*7),"T gradient")
    nuisance=np.empty(len(z))
    for f in range(5):
        out=x.uid%5==f
        a,b=z[~out],y[~out]
        beta=np.zeros(8)
        penalty=np.diag([.01]+[8]*7)
        for _ in range(12):
            p=expit(a@beta)
            information=a.T@(a*(p*(1-p))[:,None])
            beta=np.linalg.solve(information+penalty,information@beta+a.T@(b-p))
        nuisance[out]=expit(z[out]@beta)
    interaction=(np.eye(3)[x.arm]-x.prop)[:,1:]
    w=(interaction[:,:,None]*z[:,None,:]).reshape(-1,16)
    for lam in GRID["R"]:
        penalized=np.vstack((w,np.diag(np.sqrt(([.01]+[lam]*7)*2))))
        beta=np.linalg.lstsq(penalized,np.r_[y-nuisance,np.zeros(16)],rcond=None)[0]
        close(fit["weights"]["R"][str(lam)],beta.reshape(2,8),"R fit",1e-9)


def knapsack(values,quota):
    # Independent Bellman layers over all capacities, recording traceback.
    width=min(quota//4,3*len(values))+1
    whole=np.zeros((len(values)+1,width),dtype=np.int64)
    choices=np.full((3,width),-10**15,dtype=np.int64)
    for i,(a,b) in enumerate(values):
        choices[0]=whole[i]
        choices[1,1:]=whole[i,:-1]+a
        choices[2,3:]=whole[i,:-3]+b
        whole[i+1]=choices.max(axis=0)
    j=width-1
    answer=np.zeros(len(values),dtype=int)
    for i in range(len(answer)-1,-1,-1):
        if whole[i+1,j]==whole[i,j]:
            continue
        if j and whole[i+1,j]==whole[i,j-1]+values[i,0]:
            j-=1
            answer[i]=1
        else:
            check(j>=3 and whole[i+1,j]==whole[i,j-3]+values[i,1],"backtrack")
            j-=3
            answer[i]=2
    return answer,int(whole[-1,-1])


def forecast(x,q):
    return x.margin[:,None]*(q[:,1:]-q[:,:1])-FEES[1:]


def ope(x,action,q,case):
    # All-arm Horvitz-Thompson and augmented matrices before selecting a policy.
    row=np.arange(len(x.uid))
    w=np.eye(3)[x.arm]/x.prop
    y=x.y(case)[:,None]
    weighted=w*y
    augmented=q+w*(y-q)
    fee=FEES[action].sum()
    def total(m):
        return float(x.margin@(m[row,action]-m[:,0])-fee)
    return total(weighted),total(augmented),total(q)


def selection(x,fit):
    q=predictions(x,fit,"T",8)
    for k,grid in GRID.items():
        raw=[]
        for p in grid:
            v=forecast(x,predictions(x,fit,k,p))
            a,_=knapsack(np.rint(v*1000).astype(np.int64),x.budget)
            value=ope(x,a,q,"future")[1]
            close(value,fit["validation"][k][str(p)],"validation")
            raw.append(value)
        check(grid[int(np.argmax(raw))]==fit["selected"][k],"penalty")


def actions(x,record):
    fit=record["fit"]
    probs={k:predictions(x,fit,k,fit["selected"][k]) for k in ("R","T")}
    check(record["inputs"]["budget_k"]==x.budget and record["inputs"]["n"]==len(x.uid),"quota")
    chosen={k:np.array(list(map(int,record["actions"][k]))) for k in METHODS}
    for k,a in chosen.items():
        check(len(a)==len(x.uid) and np.isin(a,[0,1,2]).all() and FEES[a].sum()<=x.budget,"feasible")
        if k=="none":
            check(not a.any(),"no contact")
        elif k=="risk":
            order=np.argsort(probs["T"][:,0],kind="stable")
            check(np.all(a[order[:x.budget//4]]==1) and np.all(a[order[x.budget//4:]]==0),"risk")
        elif k=="ratio":
            values=np.rint(forecast(x,probs["T"])*1000).astype(np.int64)
            pairs=sorted((-int(v)*(3 if j==0 else 1),i,j+1)
                         for i,t in enumerate(values) for j,v in enumerate(t) if v>0)
            expected=np.zeros_like(a)
            left=x.budget
            for _,i,j in pairs:
                if not expected[i] and left>=FEES[j]:
                    expected[i]=j
                    left-=FEES[j]
            check(np.array_equal(a,expected),"greedy")
        else:
            values=np.rint(forecast(x,probs[k])*1000).astype(np.int64)
            expected,opt=knapsack(values,x.budget)
            check(np.array_equal(expected,a) and record["opt_vnd"][k]==opt,"integer optimum and ties")
    return chosen,probs


def paired(x,choice,q,truth):
    # Given X, latent p and fixed actions, residual corrections on DIFFERENT
    # arms are mutually exclusive in a single log row.
    i=np.arange(len(x.uid))
    a,b=choice["R"],choice["T"]
    second=(truth*(1-truth)+(truth-q)**2)/x.prop
    residual=truth-q
    variance=second[i,a]+second[i,b]-(residual[i,a]-residual[i,b])**2
    return float(np.sum((a!=b)*x.margin**2*variance))


def ideal(x,truth):
    # At-most capacity in units of four. Reverse item order and combine the
    # three predecessor rows at once. Retain the non-rounded optimum.
    w=x.budget//4+1
    best=np.zeros(w)
    trial=np.full((3,w),-np.inf)
    for low,high in forecast(x,truth)[::-1]:
        trial[0]=best
        trial[1,1:]=best[:-1]+low
        trial[2,3:]=best[:-3]+high
        best=trial.max(axis=0)
    return best[-1]


def audit_predictions(x,p,case,truth,posted):
    for a in range(3):
        take=x.arm==a
        w=1/x.prop[take,a]
        e=p[take,a]-x.y(case)[take]
        errors=[]
        labels=np.searchsorted([.2,.4,.6,.8],p[take,a],side="right")
        for b in range(5):
            m=labels==b
            errors.append(abs(w[m]@e[m]))
        close(posted["arms"][a]["brier"],np.average(e*e,weights=w),"brier")
        close(posted["arms"][a]["ece"],sum(errors)/sum(w),"ece")
    err=truth-p
    close(posted["rmse_uplift"],np.sqrt(np.mean((err[:,1:]-err[:,:1])**2)),"rmse")


def replay(x,record):
    chosen,probs=actions(x,record)
    q=predictions(x,record["fit"],"T",8)
    result={}
    for case in CASES:
        table=record["environments"][case]
        truth=x.potential(case)
        check_log(x,table["log"])
        bound=ideal(x,truth)
        close(table["truth_bound_k"],bound,"oracle")
        for k,p in probs.items():
            audit_predictions(x,p,case,truth,table["calibration"][k])
        row=np.arange(len(x.uid))
        for k,a in chosen.items():
            posted=table["methods"][k]
            fee=int(FEES[a].sum())
            gain=x.margin*(truth[row,a]-truth[:,0])-FEES[a]
            estimate=probs["R" if k=="R" else "T"]
            projected=x.margin*(estimate[row,a]-estimate[:,0])-FEES[a]
            realized=(x.u<truth[row,a]).astype(int)-(x.u<truth[:,0]).astype(int)
            ipw,aipw,direct=ope(x,a,q,case)
            expected=dict(score_k=gain.sum(),forecast_k=projected.sum(),realized_k=x.margin@realized-fee,
                          ipw_k=ipw,aipw_k=aipw,direct_k=direct,cost_k=fee,online=(a==1).sum(),
                          assisted=(a==2).sum(),harmed=(truth[row,a]<truth[:,0]).sum(),
                          contacts=(a>0).sum(),uncovered=((a>0)&(gain<=0)).sum())
            for field,number in expected.items():
                close(posted[field],number,k+"."+field)
            close(posted["regret_k"],bound-gain.sum(),"regret")
            close(posted["helped"],(realized>0).sum(),"helped")
            close(posted["lost"],(realized<0).sum(),"lost")
            for g,item in enumerate(posted["strata"]):
                mask=x.g==g
                close(item["score_k"],gain[mask].sum(),"stratum net")
                close(item["expected_durable"],(truth[row,a]-truth[:,0])[mask].sum(),"stratum durable")
            if case=="null":
                check(posted["score_k"]==-fee,"null costs")
        var=paired(x,chosen,q,truth)
        close(table["moment_check"]["variance_k2"],var,"paired variance",1e-6)
        stats=table["methods"]
        result[case]={field:stats["R"][field]-stats["T"][field]
                      for field in ("score_k","ipw_k","aipw_k","realized_k","cost_k")}
        result[case]["variance_k2"]=var
    return result
