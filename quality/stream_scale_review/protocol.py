"""Exact checks of the proposed test. No seed drawing, no plan generation."""
from fractions import Fraction
from math import comb
import json
from . import NOTICE,need


def tail(k,N=None):
    need(type(k) is int and 0<=k<=30,"k")
    if N is None:
        return Fraction(sum(comb(30,t) for t in range(k,31)),1<<30)
    need(type(N) is int and 30<=N<=1<<63,"finite frame")
    K=N//2
    return Fraction(sum(comb(K,t)*comb(N-K,30-t) for t in range(k,31)),comb(N,30))


def trial(successes,complete,technical_ok,N):
    need(type(technical_ok) is bool and type(complete) is int and 0<=complete<=30 and
         type(successes) is int and 0<=successes<=complete,"data")
    return complete==30 and technical_ok and successes>=20 and tail(successes,N)<=Fraction(1,20)


if __name__=="__main__":
    print(json.dumps(dict(disclaimer=NOTICE,illustrative_only=True,
                          binomial20=str(tail(20)),binomial19=str(tail(19)),
                          finite20_full_domain=float(tail(20,1<<63)),
                          finite19_full_domain=float(tail(19,1<<63))),ensure_ascii=False))
