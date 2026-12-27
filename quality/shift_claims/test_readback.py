"""Counterexamples change an in-memory copy. Never write to the source artifacts."""

from fractions import Fraction
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from .data import REPORTS, appointments, cash, expected_bookings, reconstruct
from .slides import check_slides
from .words import check_word

DOC = REPORTS/"word/Shift_Review.docx"
DECK = REPORTS/"slides/Shift_Brief.pptx"


@pytest.fixture(scope="module")
def evidence():
    return reconstruct()


def test_both_packages(evidence):
    assert check_word(DOC,evidence)==dict(tables=15,cells=219,charts=2,workbooks=2)
    assert check_slides(DECK,evidence)==dict(slides=16,notes=16,tables=9,cells=117,charts=3,workbooks=3)


def change(file, member, before, after):
    """Replace a particular XML value without otherwise rebuilding the Office file."""
    out = BytesIO()
    with ZipFile(file) as src, ZipFile(out,"w") as dst:
        assert member in src.namelist()
        for path in src.namelist():
            value = src.read(path)
            if path==member:
                if member.endswith(".xlsx"):
                    value = change(BytesIO(value),"xl/worksheets/sheet1.xml",before,after).getvalue()
                else:
                    assert before.encode() in value
                    value = value.replace(before.encode(),after.encode(),1)
            dst.writestr(path,value)
    out.seek(0)
    return out


@pytest.mark.parametrize("member,before,after",[
    ("word/document.xml","2,045229642132703","2,04523"),
    ("word/document.xml","−40,45","+40,45"),
    ("word/document.xml","−24.000","+24.000"),
    ("word/document.xml","Đồng/hẹn","Đồng/ca"),
    ("word/document.xml","theo vùng cho cùng","theo vùng không cho cùng"),
    ("word/document.xml","2.037.058","2.037.059"),
    ("word/charts/chart1.xml","Data!$B$2:$B$5","Data!$C$2:$C$5"),
    ("word/charts/chart2.xml",">775<",">776<"),
    ("word/embeddings/chart1.xlsx",">14<",">15<"),
    ("word/embeddings/chart2.xlsx",">538<",">535<"),
])
def test_bad_word(member,before,after,evidence):
    edited = change(DOC,member,before,after)
    with pytest.raises(ValueError):
        check_word(edited,evidence)


@pytest.mark.parametrize("member,before,after",[
    ("slide2.xml","−40,45","+40,45"),
    ("slide6.xml","+23.066,76","−23.066,76"),
    ("slide7.xml","−24.000","+24.000"),
    ("slide9.xml","71.727","71.728"),
    ("slide11.xml","12.967","12.966"),
    ("slide15.xml","−290.427","+290.427"),
    ("charts/chart1.xml","nghìn đồng","đồng"),
    ("charts/chart1.xml","$C$2:$C$3","$A$2:$A$3"),
    ("charts/chart1.xml",'formatCode="0.0"','formatCode="0"'),
    ("charts/chart2.xml",">654266<",">654267<"),
    ("charts/chart3.xml",">775<",">776<"),
    ("charts/embeddings/package.xlsx",">137.6<",">137<"),
    ("charts/embeddings/package2.xlsx",">654266<",">654267<"),
    ("charts/embeddings/package3.xlsx",">821<",">775<"),
    ("notesSlide6.xml","reference và screen","reference"),
    ("notesSlide10.xml","2,35 điểm phần trăm","2,35%"),
    ("notesSlide11.xml","49c đồng","46c đồng"),
    ("notesSlide12.xml","2,045229642132703","2,04523"),
    ("notesSlide13.xml","77,04576%","77,04577%"),
    ("notesSlide15.xml","người 11 sang 3","người 3 sang 11"),
])
def test_bad_deck(member,before,after,evidence):
    subdirectory = "ppt/notesSlides/" if member.startswith("notes") else "ppt/slides/"
    edited = change(DECK,subdirectory+member,before,after)
    with pytest.raises(ValueError):
        check_slides(edited,evidence)


def test_minute_thirty_is_still_acceptable():
    problem = dict(locked=[[0,0,0,10]],prior=[[0,1,2,3]],jobs=[{"minutes":10}]*5)
    items = [dict(id=i,booked=0,appointment=i*10,start=start)
             for i,start in enumerate([0,40,51,None,None])]
    count, cancelled, delayed = appointments(problem,{"items":items})
    assert count==3 and cancelled=={3} and delayed[2]=={2}


def test_region_changes_the_probability_of_missing_the_third_job():
    # The third job fits at minute 40 but not later. A mixed (early,late)
    # pair is possible only for independent shocks. No other job was booked.
    board = SimpleNamespace(pending=[0,1,2],original={2:(0,10,25)},
                            distribution=[[(0,1)]],minutes=[20,20,15],p={"horizon":60})
    independent = expected_bookings(board,[[0,1,2]],"I")
    shared = expected_bookings(board,[[0,1,2]],"C")
    assert independent[0]==Fraction(7,25)
    assert shared[0]==Fraction(1,5)
    assert independent[1][:3]==[Fraction(18,25),Fraction(18,25),0]
    assert shared[1][:3]==[Fraction(4,5),Fraction(4,5),0]


def test_charges_paid_once_and_late_fee_floored():
    problem = dict(jobs=[dict(value=100004,due=20,previous=2)])
    item = dict(id=0,worker=1,end=21,booked=0,gross=100004,late_fee=40001,owner_fee=18000,
                change_fee=6000,queue_fee=0,net=36003)
    ledger = dict(items=[item],violations=0,overtime=0,gross=100004,late_fee=40001,
                  owner_fee=18000,change_fee=6000,queue_fee=0,moves=1,on_time=0,queued=0,
                  late=1,score=36003)
    assert cash(problem,ledger)["score"]==36003
    item.update(late_fee=40002,net=36002)
    ledger.update(late_fee=40002,score=36002)
    with pytest.raises(ValueError):
        cash(problem,ledger)
