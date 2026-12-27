"""Six possible observations for one synthetic decision, plus overlap diagnostics."""
from itertools import product

from .inputs import NOTICE, need, read


def six_states(p=(.40,.59,.46), q=(.80,.20,.95)):
    # R chooses guidance, T chooses a later appointment. Units in thousand VND.
    e = (.35,.15,.50)
    fee_delta = 4-12
    states = []
    target = 120*(p[1]-p[2])-fee_delta
    for a,y in product(range(3),range(2)):
        mass = e[a]*(p[a] if y else 1-p[a])
        difference = (0,1,-1)[a]/e[a]
        ipw = 120*difference*y-fee_delta
        aipw = 120*(q[1]-q[2]+difference*(y-q[a]))-fee_delta
        states.append((a,y,mass,ipw,aipw))
    need(abs(sum(r[2] for r in states)-1)<1e-14, "Total mass")
    variance = []
    for k in (3,4):
        need(abs(sum(r[2]*r[k] for r in states)-target)<1e-10,"Expectation")
        variance.append(sum(r[2]*(r[k]-target)**2 for r in states))
    return states,target,variance


def missing_arm_bound(rows):
    """Union bound across the 100 test logs. Never pool replicated regimes."""
    chance = 0.
    smallest = 4096
    for row in rows:
        counts = row["environments"]["future"]["log"]["counts"]
        for g, x in enumerate(counts):
            n = sum(x)
            smallest = min(smallest,n)
            ps = ((.35,.15,.50),(.35,.50,.15),(.40,.30,.30))[g]
            chance += sum((1-p)**n for p in ps)
    return smallest,chance


def main():
    print(NOTICE)
    rows,target,v = six_states()
    print("arm   y   mass        IPW       AIPW")
    for a,y,m,f,g in rows:
        print(f" {a}    {y}  {m:.4f}   {f:9.3f}    {g:9.3f}")
    print(f"Expected R-T: {target:.4f} kVND. Variances IPW, AIPW: {v}")
    _,new_target,bad = six_states((.4,.1,.05),(.8,1.,1.))
    print(f"Poor auxiliary fit, target: {new_target:.4f} kVND. Variances IPW, AIPW: {bad}")
    n,upper = missing_arm_bound(read()[0])
    print("Smallest stratum across 100 test logs",n)
    print("Upper bound on a missing arm given the covariate panels",upper)


if __name__ == "__main__":
    main()

