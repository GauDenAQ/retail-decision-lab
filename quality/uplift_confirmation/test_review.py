"""Small exact examples, perturbations in memory and public confirmation spot checks."""
from copy import deepcopy
from itertools import product
from types import SimpleNamespace

import numpy as np
import pytest

from .decision import envelope, off_policy
from .inputs import digest, decode, read, validate_record
from .statistics_check import summarize
from .verify import examine, variance


@pytest.fixture(scope="module")
def archive():
    return read()


def test_exact_multiple_choice():
    for n in range(1,6):
        # Include ties, zeros, a dominated action, and the counterexample to ratio sorting.
        rows = np.array([[5,4],[0,14],[-1,-3],[5,5],[0,0]],dtype=np.int64)[:n]
        for budget in range(0,4*n+14):
            def value(a):
                return sum(rows[i,j-1] for i,j in enumerate(a) if j)
            feasible = [a for a in product(range(3),repeat=n)
                        if sum((0,4,12)[j] for j in a)<=budget]
            chosen = min(feasible,key=lambda a: (-value(a),tuple(reversed(a))))
            got, optimum = envelope(rows,budget)
            assert tuple(got)==chosen
            assert optimum==value(chosen)
            assert envelope(rows/3,budget,False) == pytest.approx(value(chosen)/3)


def test_fractional_gain():
    scores = np.array([[5.51,17.1],[7.51,17.8]])
    assert envelope(scores,16,False)==pytest.approx(24.61)


def test_exact_six_events_and_cancellation():
    p = np.array([[.40,.59,.46]])
    e = np.array([[.35,.15,.50]])
    bad_model = np.array([[.80,.20,.95]])
    margin = np.array([120.])
    for method in ("ipw","aipw"):
        nuisance = bad_model if method=="aipw" else np.zeros_like(bad_model)
        for r,t in product(range(3),repeat=2):
            payments = (0,4,12)
            cost = payments[r]-payments[t]
            target = 120*(p[0,r]-p[0,t])-cost
            pairs = []
            for a,y in product(range(3),range(2)):
                log = SimpleNamespace(a=np.array([a]),y=np.array([y]),e=e)
                observed = off_policy(log,bad_model)[int(method=="aipw")]
                pairs.append((e[0,a]*(p[0,a] if y else 1-p[0,a]),
                              120*(observed[0,r]-observed[0,t])-cost))
            assert sum(prob*score for prob,score in pairs)==pytest.approx(target)
            v = sum(prob*(score-target)**2 for prob,score in pairs)
            assert variance(margin,e,p,nuisance,np.array([r]),np.array([t]))==pytest.approx(v)
            if r==t:
                assert v==0


def test_negative_control_not_free(archive):
    for row in archive[0]:
        methods = row["environments"]["null"]["methods"]
        assert methods["none"]["score_k"]==0
        assert all(k["score_k"]==-k["cost_k"] for k in methods.values())
        assert methods["T"]["score_k"]==methods["R"]["score_k"]==-3072


@pytest.mark.parametrize("index",[0,49,99])
def test_independent_replay(archive,index):
    gradient, _ = examine(archive[0][index])
    assert gradient<1e-7


def test_ambiguous_json():
    with pytest.raises(ValueError,match="Duplicate"):
        decode(b'{"n":99,"n":100}')
    with pytest.raises(ValueError):
        decode(b'{"score":NaN}')


def test_wrong_seed(archive):
    a,b = archive[0][:2]
    with pytest.raises(ValueError,match="order"):
        validate_record(a,b["seed"])


def test_change_interval(archive):
    rows, data, hashes = archive
    false = deepcopy(data)
    false["primary"]["high"] += .001
    with pytest.raises(ValueError,match="Confidence"):
        summarize(rows,false,hashes)


@pytest.mark.parametrize("field,expected",[
    ("choice","Policies"), ("propensity","Inputs"), ("forecast","Forecasts"),
    ("weights","Stationarity"), ("tuning","Validation values"), ("optimum","integer optimum"),
    ("aipw","aipw_k"), ("negative","score_k"), ("oracle","truth_bound_k"),
    ("variance","variance_k2"), ("calibration","brier"),
])
def test_tampering_after_rehash(archive,field,expected):
    row = deepcopy(archive[0][0])
    fit, env = row["fit"],row["environments"]
    if field=="choice":
        row["actions"]["R"] = row["actions"]["T"]
    elif field=="propensity":
        row["inputs"]["validation_log"]["min_probability"] = .14
    elif field=="forecast":
        row["forecasts_sha256"] = "f"*64
    elif field=="weights":
        fit["weights"]["R"]["128"][0][1] += .01
    elif field=="tuning":
        fit["validation"]["T"]["8"] += .01
    elif field=="optimum":
        row["opt_vnd"]["R"] += 1
    elif field=="aipw":
        env["shock"]["methods"]["R"]["aipw_k"] += .001
    elif field=="negative":
        env["null"]["methods"]["R"]["score_k"] = 0.
    elif field=="oracle":
        env["future"]["truth_bound_k"] += .001
    elif field=="variance":
        env["future"]["moment_check"]["variance_k2"] += .001
    else:
        env["shock"]["calibration"]["T"]["brier"] += .01
    row["frozen_sha256"] = digest({k:row[k] for k in
                                    ("inputs","fit","actions","opt_vnd","forecasts_sha256")})
    validate_record(row,row["seed"])
    with pytest.raises(ValueError,match=expected):
        examine(row)



def test_aipw_does_not_guarantee_lower_variance():
    from .lesson import six_states
    _, ordinary, pair = six_states()
    _, adverse, bad = six_states((.4,.1,.05),(.8,1.,1.))
    assert ordinary == pytest.approx(23.6)
    assert adverse == pytest.approx(14)
    assert pair[0] > pair[1]
    assert bad[0] < bad[1]


def test_overlap_numbers(archive):
    from .lesson import missing_arm_bound
    smallest, bound = missing_arm_bound(archive[0])
    assert smallest == 276
    assert 0 < bound < 1e-28

