"""Independent small oracles and corruption checks. Only the last test invokes the inspected verifier."""
from itertools import product, combinations
import io
import math
import numpy as np
import pytest

from . import NOTICE, book, review, replay, frontier, continuum, envelope


def test_entire_development_evidence():
    out = review.check()
    assert out["rows"]==3456 and out["legacy"]["rows"]==144
    assert sum(item["plan"]["cells"] for item in out["details"])==117660
    lp = [item["lp"] for item in out["details"]]
    assert len(lp)==12 and all(d["original"]<=d["strict"]<=d["uniform"] for d in lp)
    assert sum(d["delta_low"]<0<d["delta_high"] for d in lp)==6
    assert lp[1]["seed"]==4620 and lp[1]["regular70"]>0>lp[1]["strict70"]
    assert sum(d["regular50"]>0>d["thin50"] for d in lp)==11
    assert out["comparisons"]["price"]["mean"]<0 and out["comparisons"]["primary"]["wins"]==12


@pytest.mark.parametrize("p",[0.,.012,.5,1.])
def test_count_polynomial_by_paths(p):
    expected = np.zeros(6)
    for path in product((0,1),repeat=5):
        expected[sum(path)] += math.prod(p if x else 1-p for x in path)
    assert np.allclose(book.counts(5,p),expected,rtol=0,atol=1e-14)


def test_all_discrete_rules_and_mixtures():
    # Two worlds, four actions, two sample sizes. 4 + 4^3 deterministic tables.
    paid = [.25,.75]
    value = np.array([[0.,5.,7.,-6.],[0.,-2.,-3.,10.]])
    cost = np.array([0.,4.,4.,7.])
    def net(s,a,q):
        return q*value[s,a]-(1-q)*cost[a]
    def best(s,q):
        return max(net(s,a,q) for a in range(4))
    ends = (.25,1.)
    top = np.array([sum(best(s,q) for s in (0,1))/2 for q in ends])
    brute, exposed = [],[]
    for n,f,fee in [(0,1.,0.),(2,.9,.5)]:
        pk,v = frontier.condition(value,paid,n)
        exposed.extend(frontier.exposed(pk,v,cost,f,fee,top))
        for table in product(range(4),repeat=n+1):
            loss = np.zeros(2)
            for s,p in enumerate(paid):
                for history in product((0,1),repeat=n):
                    mass = .5*math.prod(p if x else 1-p for x in history)
                    for j,q in enumerate(ends):
                        loss[j] += mass*(best(s,q)-f*net(s,table[sum(history)],q)+fee)
            brute.append(loss)
    answer = min(max(t) for t in brute)
    # Intersect each segment with both coordinates equal using a two-equation solve.
    for a,b in combinations(brute,2):
        delta = a-b
        if abs(delta[0]-delta[1])<1e-13:
            continue
        alpha,t = np.linalg.solve(np.column_stack([delta,[-1,-1]]),-b)
        if 0<=alpha<=1:
            answer = min(answer,t)
    assert len(brute)==68
    assert abs(frontier.minimax(np.array(exposed))-answer)<1e-10


def test_lp_by_discrete_and_fractional_enumeration():
    v = np.array([1.,4.,2.,7.])
    A = np.array([[1.,1.,-1.,-1.]])
    def feasible(levels):
        return [np.array(x) for x in product(levels,repeat=4) if sum(x[:2])==sum(x[2:])]
    binary = feasible([0,1])
    point,_ = envelope.optimize(A,v,q=.5)
    limit,_ = envelope.optimize(A,v,3.)
    assert abs(v@point-min(v@x for x in binary if x.sum()==2))<1e-9
    assert abs(limit.sum()-max(x.sum() for x in binary if v@x<=3))<1e-9
    fractional,_ = envelope.optimize(A,v,q=.75)
    assert not any(x.sum()==3 for x in binary)
    assert abs(v@fractional-min(v@x for x in feasible([0,.5,1]) if x.sum()==3))<1e-9


def test_grid_can_miss_interior():
    # Concave regret 1-(q-.4)^2 represented in degree two.
    q_star = .4
    f = lambda q: 1-(q-q_star)**2
    peak,q = continuum.maximize(lambda _:1.,np.array([.16,-.24,.36]),1e-10)
    assert abs(peak-1)<1e-9 and abs(q-q_star)<1e-5
    assert max(f(q) for q in (.25,.5,.625,.75,1))<peak-.009


def test_cancel_after_trial_counts_loss():
    cancel = frontier.Rule(1.,np.zeros((1,17),dtype=int))
    assert np.allclose(replay.evaluate([cancel],np.zeros(1),.2,.25),[-480,0,1,480])


def test_reject_invalid_plan_and_witness():
    doc = review.read(review.SRC/"decisions.json")["records"][0]
    plan = doc["plans"]["option"]
    plan[0]["rows"][0][0][0] = 1
    with pytest.raises(ValueError,match="K range"):
        frontier.decode("option",plan)
    cert = review.read(review.SRC/"witnesses.json")["records"][0]["limit"]
    cert["whole"].append(cert["whole"][0])
    with pytest.raises(ValueError,match="bad index"):
        envelope.decode(cert,1000,5)


def test_reject_drift_in_strict_example():
    archive = review.read(review.HERE/"examples.json")
    archive["records"][0]["whole"].pop()
    with pytest.raises(ValueError,match="subgroup imbalance"):
        review.examples(review.read(review.SRC/"decisions.json")["records"],archive)


def test_corrupt_multiplier_and_hidden_action():
    sample = review.read(review.SRC/"witnesses.json")["records"][0]
    rec = review.read(review.SRC/"decisions.json")["records"][0]
    x,z = book.features(rec["seed"]),book.future(rec["seed"])
    markets = [book.Market(x,s,z) for s in review.STATES]
    policies = {k:frontier.decode(k,g) for k,g in rec["plans"].items()}
    A,_,V,C = envelope.cashflows(markets,policies)
    sample["stress"]["dual"][0] += 1.
    with pytest.raises(ValueError,match="slackness"):
        envelope.witness(sample["stress"],A,V["option"],C["option"],False)
    rules = policies["probe"][0]
    # At J=0, q=1/26 this last K cell is nearly invisible to an average.
    assert rules.action[0,-1]==0
    rules.action[0,-1]=677
    means = np.zeros((121,1873))
    with pytest.raises(ValueError,match="wrong conditional"):
        frontier.action_check(means,1/26,rules.action[0])


def sample_csv():
    with (review.SRC/"scores.csv").open(encoding="utf8") as file:
        header,line = file.readline(),file.readline()
    db = {(4619,"base","0.25","none"):dict(zip(replay.FIELDS,map(float,line.split(",")[4:-1])))}
    return header,line,db


@pytest.mark.parametrize("j,t",[(7,"-0.0000000005"),(9,"-0.0000005"),(8,"NaN"),
                               (8,"1.0000000001"),(6,"1.0"),(4,"inf")])
def test_reject_bad_value(j,t):
    header,line,db = sample_csv()
    row = line.split(",")
    row[j] = t
    with pytest.raises(ValueError):
        replay.audit_csv(io.StringIO(header+",".join(row)),db)


def test_reject_omission_duplicate_summary_and_unseen_seed():
    header,line,db = sample_csv()
    for table in [header,header+line+line]:
        with pytest.raises(ValueError):
            replay.audit_csv(io.StringIO(table),db)
    with pytest.raises(ValueError):
        replay.compare({"wins":1},{"wins":True})
    with pytest.raises(ValueError):
        book.features(False)


def test_pinned_auditor_tolerance_probe(monkeypatch):
    # Diagnostic only. The pinned original checker accepts this corrupted in-memory copy.
    # Changing that checker requires a new review and a revision of this regression case.
    from research.menu_stress import audit
    from pathlib import Path
    body = (review.SRC/"scores.csv").read_text(encoding="utf8").splitlines()
    row = body[1].split(",")
    assert row[:4]==["4619","base","0.25","none"] and row[-1]==NOTICE
    row[7],row[9] = "-0.0000000005","-0.0000005"
    body[1] = ",".join(row)
    real = Path.open
    def redirect(path,*args,**kwargs):
        if path==audit.HERE/"scores.csv":
            return io.StringIO("\n".join(body))
        return real(path,*args,**kwargs)
    monkeypatch.setattr(Path,"open",redirect)
    assert audit.verify()["verified"] is True
