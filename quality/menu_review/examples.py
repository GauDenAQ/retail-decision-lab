"""Replay the three post-hoc witnesses without an LP or a trained prior."""
import numpy as np
from . import STATES, NOTICE, require
from . import book, frontier, replay


def examples(records, archive):
    require(set(archive)=={"notice","records"} and archive["notice"]==NOTICE
            and len(archive["records"])==3,"examples archive")
    result = {}
    for (key,seed,q,method),obj in zip([("sign",4620,.7,"option"),
                                      ("low",4629,.75,"robust"),("high",4629,.75,"robust")],
                                     archive["records"],strict=True):
        require(set(obj)=={"key","seed","whole","partial"} and obj["seed"]==seed
                and obj["key"]==key,"example key")
        x = np.ones(book.N)
        for i,v in [(i,1.) for i in obj["whole"]]+[tuple(item) for item in obj["partial"]]:
            require(type(i) is int and 0<=i<book.N and x[i]==1 and type(v) is float and 0<v<=1,
                    "example index")
            x[i] -= v
        if key=="sign":
            require(x.mean()>=q,"shrinking")
            x *= q/x.mean()
        require(abs(x.mean()-q)<1e-9,"coverage")
        data,z = book.features(seed),book.future(seed)
        plans = next(r["plans"] for r in records if r["seed"]==seed)
        rules = {k:frontier.decode(k,plans[k]) for k in ("option","robust")}
        ids = np.unique(np.concatenate([t.action.ravel() for group in rules.values() for t in group]))
        scores = []
        for s in STATES:
            m = book.Market(data,s,z)
            for g in range(3):
                w = m.mass*(m.group==g)
                require(abs((x@w)/w.sum()-q)<1e-9 and
                        abs(((x*w)@m.p_i)/(x@w)-(w@m.p_i)/w.sum())<1e-9,"subgroup imbalance")
            payout = m.contributions(ids)
            row = []
            for name,retained in [("option",np.full(book.N,q)),("option",x),(method,x)]:
                cash = -book.FIXED.copy()
                cash[ids] += payout@retained
                row.append(replay.evaluate(rules[name],cash,m.p,q)[0])
            scores.append(row)
        uniform,option,other = np.mean(scores,axis=0)
        result[key] = dict(seed=seed,q=q,uniform_option=float(uniform),option=float(option),
                           method=method,difference=float(other-option))
    require(result["sign"]["uniform_option"]>0>result["sign"]["option"]
            and result["low"]["difference"]<0<result["high"]["difference"],"missing reversal")
    return result
