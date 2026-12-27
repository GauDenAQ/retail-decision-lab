"""Regressions against the displayed text, not a second run of the project solvers."""

import calendar
from datetime import date
from fractions import Fraction as F
import re

import pytest

from commercial.pricing import price
from training.labs.p03 import domain, grading
from training.labs.p04 import cli as credit
from training.labs.p07 import cli as scheduling

from quality.education_review import review as q


def test_sixteen_guides_and_links():
    assert q.audit_docs() >= 38
    assert tuple(q.examples()) == q.CODES


def test_displayed_tables():
    assert not list(q.tables())


@pytest.mark.parametrize("name, old, corrected", [
    ("P01", "0,423", "0,422"),
    ("P03", "8.359,93", "8.359,92"),
])
def test_earlier_rounding_failures_remain_detectable(monkeypatch, name, old, corrected):
    original = q.read
    path = q.profile(name)
    current = original(path)
    # Exercise the old defect even when the current source is corrected.
    broken = current.replace(corrected, old)
    assert old in broken
    monkeypatch.setattr(q, "read", lambda n: broken if n == path else original(n))
    assert any(f" {old} -> " in msg for msg in q.tables())


def test_training_weeks_and_commercial_scope():
    basic = q.read("training/README.md")
    assert re.findall(r"^## Tuần (\d)", basic, re.M) == list("1234")
    assert sum(int(row[1]) for row in q.rows("training/README.md")[1:]) == 100
    assert "Chưa đạt ở mọi mức điểm" in basic
    assert q.contact([(5,4),(4,0)],(1,1)) == 8
    assert q.contact([(100,99),(2,0),(1,50)],(1,1)) == 150
    assert 2+99 == 101
    assert (F(92,100)-F(90,100))*100 - F(92,100)*3 == F(-76,100)
    assert (F(2,10)**2 + F(5,10)**2 + F(1,10)**2)/3 == F(1,10)
    assert q.price_review() == 9
    for invalid in (-1,1,2,"NaN","Infinity"):
        with pytest.raises(ValueError):
            price(100,0,invalid)
    questions = re.findall(r"^\d+\. .+",q.read("commercial/DEMO.md"),re.M)
    assert len(questions)==10
    debate=q.read("research/CHALLENGE.md").split("## P")[1:]
    assert len(debate)==4
    for item in debate:
        for role in ("Sản phẩm", "Rủi ro", "Kỹ thuật", "Tài chính"):
            assert "**"+role in item


def test_deposit_key_and_actual_day_count():
    case = domain.make_case(42)
    choices = {}
    sums = [F(0)]*7
    paper = q.rows(q.lesson("P03"))
    for g,row in zip(case["groups"],paper[1:-1],strict=True):
        group,code,duration,*values = row
        assert group==g["group"]
        choices[group]=code
        if code=="KEEP":
            assert not any(q.parse_number(s) for s in values)
            continue
        offer=next(o for o in g["offers"] if o["code"]==code)
        t=next(x for x in case["terms"] if x["months"]==offer["months"])
        d=date.fromisoformat(g["start"])
        years,m=divmod(d.month-1+t["months"],12)
        y=d.year+years
        end=date(y,m+1,min(d.day,calendar.monthrange(y,m+1)[1]))
        days=(end-d).days
        assert int(duration)==days
        principal=g["principal_k"]
        delta=principal*F(offer["p1_pct"]-g["p0_pct"],100)
        internal=min(g["other_k"],max(0,delta)*F(g["internal_pct"],100))
        kept=delta-internal
        unit=F(days,case["basis"]*10000)
        reserve=principal*offer["bonus_bp"]*unit
        expected=reserve*F(offer["p1_pct"],100)
        benefit=kept*(t["replacement_bp"]-t["base_bp"])*unit
        amounts=[delta,internal,kept,reserve,expected,benefit,benefit-expected]
        assert not list(q.compare(group,values,map(float,amounts)))
        sums=[a+b for a,b in zip(sums,amounts)]
    assert not list(q.compare("Totals",paper[-1][3:],map(float,sums)))
    assert grading.grade(case,domain.submission(case,choices))["score"]==100
    for overrides in ({"D":"12M+25"},{"B":"3M+10","C":"3M+10"}):
        invalid = {k:overrides.get(k,"KEEP") for k in choices}
        assert grading.grade(case,domain.submission(case,invalid))["score"]==0


def test_credit_key_uses_separate_rounding():
    case=credit.make_case(42)
    people={p["id"]:p for p in case["profiles"]}
    actions={k:"keep" for k in people}
    totals=[0,0,0]
    paper=q.rows(q.lesson("P04"))
    def r(x):
        return int(x+F(1,2))
    for key,zone,action,*cells in paper[1:-1]:
        p=people[key]
        assert zone==p["region"] and actions[key]=="keep"
        actions[key]=action
        if action=="review":
            numbers=[0,0,p["info_k"]-12]
        else:
            increased = p["old_k"]//(2 if action=="high" else 5)
            pd=F(p["pd_bp"]+(100 if action=="high" else 0),10000)
            loan=r(increased*F(p["use_bp"]*p["draw_bp"],10**8))
            ead=loan+r(F(31,100)*(increased-loan))
            capital=r(F(12,100)*ead)
            loss=r(pd*ead*F(48,100))
            net=r(F(83,1000)*loan)-r(F(capital,10))-9-loss
            numbers=[capital,loss,net]
            if key=="H01":
                assert [increased,loan,ead,*numbers]==[3800,1927,2508,301,36,85]
        assert numbers==list(map(q.parse_number,cells))
        totals=[a+b for a,b in zip(totals,numbers)]
    assert list(map(q.parse_number,paper[-1][3:]))==totals==[1342,152,373]
    assert credit.grade(case,credit.submission(case,actions))["score"]==100
    actions["H01"]="high"
    assert credit.grade(case,credit.submission(case,actions))["score"]==0


def test_schedule_key_including_breaks():
    case=scheduling.make_case(42)
    rows=[]
    total=0
    for staff,span,job,skill,value in q.rows(q.lesson("P07"))[1:]:
        i,j=int(job),int(staff)
        start,end=map(int,span.split("–"))
        task=case["jobs"][i]
        assert end-start==task["minutes"]
        assert task["skill"]==skill and task["previous"] in (None,j)
        assert task["value"]==int(value)
        rows.append({"id":i,"staff":j,"start":start})
        total+=int(value)
    assert total==635
    assert scheduling.grade(case,dict(case_id=case["case_id"],rows=rows,queue=[0,2]))["score"]==100
    assert 90*100//(90-15+80)==58


def test_retention_all_six_events():
    estimators=[F(0),F(0)]
    table=q.rows("training/impact/GOI_Y.md")[1:]
    assert len(table)==6
    seen=set()
    for arm,y,prob,ipw,aipw in table:
        a,b=int(arm),int(y)
        seen.add((a,b))
        e,p=F([35,15,50][a],100),F([40,59,46][a],100)
        mass=e*(p if b else 1-p)
        predictions=[F(80,100),F(20,100),F(95,100)]
        h,z=[0]*3,predictions.copy()
        h[a]=b/e
        z[a]+=(b-predictions[a])/e
        values=[120*(scores[1]-scores[2])+8 for scores in (h,z)]
        assert [mass,*values]==list(map(q.parse_number,[prob,ipw,aipw]))
        for i in (0,1):
            estimators[i]+=mass*values[i]
    assert len(seen)==6
    assert estimators==[F(236,10)]*2
