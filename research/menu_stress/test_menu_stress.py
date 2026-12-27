"""Check all pure rules, all pair intersections and the saved development study."""
from itertools import combinations,product
import math
import json
from copy import deepcopy
import numpy as np
import pytest

from research.menu_option.decision import Prior,Terms
from .policy import Frontier
from . import audit, witness, counterexample, experiment, policy, TEST


def brute(prior,h,sizes,terms):
    # Sum over Bernoulli paths, independently of the analytical posterior.
    losses = []
    for m in sizes:
        for table in product(range(len(h)),repeat=m+1):
            pair = []
            for q in (.25,1.):
                regret = 0
                for v,p,w in zip(prior.values,prior.prob,prior.weight):
                    net = [q*(gain+cost)-cost for gain,cost in zip(v,h)]
                    for history in product((0,1),repeat=m):
                        prob = math.prod(p if bit else (1-p) for bit in history)
                        result = net[table[sum(history)]]
                        if m:
                            result = (12-terms.months)*result/12-terms.hold-terms.setup-terms.unit*m
                        regret += w*prob*(max(net)-result)
                pair.append(regret)
            losses.append(pair)
    pure = min(map(max,losses))
    best = pure
    for (a,b),(c,d) in combinations(losses,2):
        if a-b==c-d:
            continue
        t = (d-c)/((a-b)-(c-d))
        if 0<=t<=1:
            best=min(best,max(t*a+(1-t)*c,t*b+(1-t)*d))
    return pure,best


@pytest.mark.parametrize('rates',[(.2,.8),(.5,.5),(0.,1.),(0.,0.)])
@pytest.mark.parametrize('cost',[0.,.1,4.])
def test_every_rule_and_pair(rates,cost):
    prior = Prior([[0.,10.,7.],[0.,-6.,-4.]],rates,[.5,.5])
    terms = Terms(0.,0.,cost,1)
    h = [0.,4.,2.]
    pure,mixed = brute(prior,h,(0,1,2),terms)
    parts,proof = Frontier(prior,h,(0,1,2),terms).solve()
    assert math.isclose(proof['upper'],mixed,abs_tol=1e-8)
    assert mixed <= pure+1e-8
    assert abs(proof['lower']-mixed)<1e-8
    assert sum(d['share'] for d in parts)==pytest.approx(1.)


def test_unidentified_exact_solution():
    # Open earns 6 if q=1 and -3 at q=1/4, no information about coverage from K.
    p = Prior([[0.,6.]],[.5],[1.])
    parts,proof = Frontier(p,[0.,6.],(0,1),Terms(0.,0.,1.,0)).solve()
    assert proof['lower']==pytest.approx(2.)
    assert [d['share'] for d in parts]==pytest.approx([1/3,2/3])
    assert [d['rows'] for d in parts]==[[[[0,0,0]]],[[[0,0,1]]]]


def test_bad_shapes_or_terms():
    prior=Prior([[0.,10.]],[.4],[1.])
    for h in [[1.,4.],[0.,-1.],[0.,np.nan],[0.]]:
        with pytest.raises(ValueError):
            Frontier(prior,h)
    with pytest.raises(ValueError):
        Frontier(prior,[0.,1.],(0,145))
    for w in (True,-.1,1.1,float('nan')):
        with pytest.raises(ValueError):
            Frontier(prior,[0.,1.]).support(w)
    with pytest.raises(ValueError):
        audit.books(4600)
    with pytest.raises(ValueError):
        audit.books(4631)


def test_mass_including_endpoints():
    for p in [0,.01,.7,1.]:
        r = audit.law(144,p)
        assert np.dot(r,np.arange(145))==pytest.approx(144*p)
        assert all(r>=0)
    with pytest.raises(ValueError):
        json.loads('{"q":1,"q":0}',object_pairs_hook=audit.unique)


def test_complete_replay_without_policy(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("Called the optimizer while checking")
    monkeypatch.setattr(policy.Frontier,'solve',forbidden)
    monkeypatch.setattr(experiment,'choose',forbidden)
    monkeypatch.setattr(experiment,'score',forbidden)
    monkeypatch.setattr(counterexample,'coefficients',forbidden)
    assert audit.verify()['rows']==3456
    assert witness.check()['programs']==24


def test_recompute_all_decisions():
    legacy = audit.read(audit.HERE/'decisions.json')
    new = experiment.seal()
    assert tuple(d['seed'] for d in new['records'])==TEST
    for before,after in zip(legacy['records'],new['records']):
        for key,parts in before['plans'].items():
            got = after['plans'][key]
            assert len(parts)==len(got)
            for a,b in zip(parts,got):
                assert a['share']==pytest.approx(b['share'],abs=1e-7)
                assert a['rows']==b['rows'] and a['m']==b['m'] and a['probes']==b['probes']
        assert before['proof']['upper']==pytest.approx(after['proof']['upper'],abs=1e-6)


@pytest.fixture(scope='module')
def example():
    tables = audit.read(audit.HERE/'decisions.json')['records'][0]
    v,p = audit.books(tables['seed'])[0]
    prior = audit.historical()
    legacy = audit.read(audit.LEGACY/'tables.json')['records'][0]
    return tables,prior,(v,p),legacy


@pytest.mark.parametrize('problem',['mix','leaf','dual','extra','swap','missing','rare','bool'])
def test_forged_record(example,problem):
    record,*context = example
    edited = deepcopy(record)
    plans = edited['plans']
    if problem=='mix':
        for rule in plans['robust']:
            rule['share']=.5
    elif problem=='leaf':
        plans['robust'][0]['rows'][0][0][-1]=1
    elif problem=='dual':
        edited['proof']['lower']+=1
    elif problem=='extra':
        edited['future']=42
    elif problem=='swap':
        plans['mid'],plans['option']=plans['option'],plans['mid']
    elif problem=='missing':
        plans['blind120'][0]['rows'].pop()
    elif problem=='rare':
        plans['probe'][0]['rows'][-1][-1][-1]=1
    elif problem=='bool':
        plans['floor'][0]['m']=False
    with pytest.raises(ValueError):
        audit.certify(edited,*context)


@pytest.mark.parametrize('error',['dual','scores','whole','fraction'])
def test_bad_lp_witness(example,error):
    record = example[0]
    proof = audit.read(audit.HERE/'witnesses.json')['records'][0]
    if error=='dual':
        proof['limit']['dual'][0]+=1.
    elif error=='scores':
        proof['scores']['mid']-=1.
    elif error=='whole':
        proof['limit']['whole'].pop()
    elif error=='fraction':
        proof['stress']['fractional'][0][1]=1.5
    with pytest.raises(ValueError):
        witness.verify_record(record,proof)


def test_same_survey_opposite_signs():
    result = counterexample.summary()
    assert result['reversals']==11
    assert result['uniform50']==pytest.approx(7220.53,abs=.01)
    assert result['selective50']==pytest.approx(-2533.99,abs=.01)
    assert result['example70']['seed']==4620
    assert result['example70']['uniform']>0>result['example70']['selective']


def test_hidden_markets_do_not_enter_seal(monkeypatch):
    from research.menu_option import market
    saved = audit.read(audit.HERE/'decisions.json')['records'][0]
    historical = experiment.generate
    def past_only(i):
        if i in TEST:
            raise AssertionError("Target batch requested")
        return historical(i)
    monkeypatch.setattr(experiment,'generate',past_only)
    monkeypatch.setattr(experiment,'TEST',TEST[:1])
    raw = market.population
    def altered(seed):
        x,future=raw(seed)
        return x, (None if seed in TEST else future)
    monkeypatch.setattr(market,'population',altered)
    replay=experiment.seal()['records'][0]['plans']
    for label,plan in saved['plans'].items():
        for expected,got in zip(plan,replay[label]):
            assert got['rows']==expected['rows'] and got['share']==pytest.approx(expected['share'],abs=1e-7)


def test_modified_score_rejected(monkeypatch):
    # Tamper in memory only, leaving the committed table untouched.
    from io import StringIO
    from pathlib import Path
    path = audit.HERE/'scores.csv'
    raw = path.read_text(encoding='utf8').splitlines()
    pos = raw[0].split(',').index('score')
    cells = raw[1].split(',')
    cells[pos] = '1e8'
    raw[1] = ','.join(cells)
    real = Path.open
    def fake(file,*args,**kwargs):
        if file==path:
            return StringIO('\n'.join(raw))
        return real(file,*args,**kwargs)
    monkeypatch.setattr(Path,'open',fake)
    with pytest.raises(ValueError,match='Mismatch'):
        audit.verify()


def test_displayed_tables():
    from statistics import fmean
    from . import GRID, METHODS
    data = audit.read(audit.HERE/'summary.json')
    lines = [s.replace('**','').split('|')[1:-1]
             for s in (audit.HERE/'README.md').read_text(encoding='utf8').splitlines()
             if s.startswith('|')]
    def money(x):
        return float(x.strip().replace('−','-').replace('.','').replace(',','.'))
    for name in METHODS:
        columns = 5 if name in audit.PROBES else 7
        row, = [line for line in lines if len(line)==columns and line[0].strip().split()[-1]==name]
        observed = [money(x) for x in row[1:]]
        risk = fmean(data['grid_risk_by_seed'][name])
        gain = lambda c:data['cases'][c][name]['score']
        if name in audit.PROBES:
            expected = [gain('0.25'),gain('1.0'),risk,gain('false_positive')]
        else:
            expected = [gain(str(c)) for c in GRID]+[risk]
        assert observed==pytest.approx(expected,abs=.005)

