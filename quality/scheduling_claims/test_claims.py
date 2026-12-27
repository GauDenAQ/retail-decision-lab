"""Independent arithmetic, phase matching and mutations in memory only."""

from copy import deepcopy
from decimal import Decimal
from io import BytesIO
from itertools import product
from zipfile import ZipFile

import pytest

from .claims import check_prose, check_tables
from .examples import SCALE, exclude, inspect_examples, score
from .measure import ROOT, TIMINGS, aggregate, match_rows, matched_time, read, timing
from .office import DOC, PPT, extract
from .residual import followup


@pytest.fixture(scope="module")
def evidence():
    paired = match_rows()
    return paired, aggregate(paired), timing(paired)


@pytest.fixture(scope="module")
def examples(evidence):
    return inspect_examples(evidence[0])


@pytest.fixture(scope="module")
def pages(evidence):
    return extract(*evidence[1:])


def test_live_office(evidence, examples, pages):
    _, groups, times = evidence
    body, rows, slides, notes, grid = pages
    check_tables(rows, grid, groups, times, examples)
    check_prose(body, slides, notes, groups, times, examples)


def test_saved_schedules(evidence):
    paired, stats, _ = evidence
    improved = [x for x in followup(paired).values() if x["delta"]]
    assert improved == [dict(delta=2, changed=6), dict(delta=2, changed=7)]
    assert stats["all_four"] == list(range(44, 54))
    assert stats["partition"]["auxiliary_only_v3"] == 47
    assert sum(stats[k]["hits"]["v3"] for k in ("campaign", "constructed")) == 61


def test_do_not_round_before_subtracting(evidence):
    _, _, t = evidence
    a, s, other = (t[k] for k in ("all", "open", "previously_closed"))
    assert a["saved_s"] == s["saved_s"] + other["saved_s"] == Decimal("74.7656941")
    assert round(a["ordinary_s"], 3)-round(a["screen30_s"], 3) == Decimal("74.765")
    assert round(a["saved_s"], 3) == Decimal("74.766")
    assert other["faster"] == other["slower"] == 28
    assert other["saved_s"] == Decimal("-0.1554681")
    assert [i for i in range(7501, 7506) if t[str(i)]["saved_s"] < 0] == [7504, 7505]


@pytest.mark.parametrize("fault", ["hash", "duplicate", "gain", "missing", "upper"])
def test_schedule_mismatch(evidence, fault):
    source = read(TIMINGS)["rows"]
    if fault == "hash":
        source[0]["schedule_sha256"] = source[1]["schedule_sha256"]
    if fault == "duplicate":
        source[-1] = source[0]
    if fault == "missing":
        source.pop()
    if fault == "gain":
        source[0]["modes"]["ordinary"]["gain"] += 1
    if fault == "upper":
        source[0]["modes"]["screen30"]["upper"] -= 1
    with pytest.raises(ValueError):
        matched_time(source, evidence[0])


def test_integer_bounds_against_enumeration():
    p = read("research/certificate_engine/example/problem.json")
    plans = [a+b for a, b in product([[], [[0, 0]], [[1, None]]], [[], [[2, 0]]])
             if not (a == [[0, 0]] and b)]
    best = max(score(p, row)["score"] for row in plans)
    assert best == 7900
    for price in (0, 1, 1900, 5000):
        proof = dict(budget=0, capacity=[price*SCALE, 0, 0], staff=[0])
        assert not exclude(p, proof, best)["excluded"]
        if price:
            assert exclude(p, proof, best+1)["excluded"]
        else:
            # Dropping free constraints can leave the proof inconclusive.
            assert not exclude(p, proof, best+1)["excluded"]


@pytest.mark.parametrize("invalid", [[[0, 0], [2, 0]], [[0, 0], [1, None]], [[2, None]], [[1, 0]]])
def test_plan_rejected(invalid):
    p = read("research/certificate_engine/example/problem.json")
    with pytest.raises(ValueError):
        score(p, invalid)


def test_closed_does_not_change_original_exit(examples):
    o = examples["open"]
    assert o["code"] == 3 and o["closed"]["code"] == 0 and o["proof"]["excluded"]
    assert o["upper"] == o["proof"]["upper"] == o["score"] + 141
    assert o["v0"]["changes"]["withdrawn"] == 24
    assert o["closed"]["penalty"] == 10*200 + 600


def patch_zip(source, member, transform):
    result = BytesIO()
    with ZipFile(source) as old, ZipFile(result, "w") as new:
        assert member in old.namelist()
        for item in old.namelist():
            raw = old.read(item)
            if item == member:
                modified = transform(raw)
                assert modified != raw
                raw = modified
            new.writestr(item, raw)
    result.seek(0)
    return result


def test_chart_cache(evidence):
    _, groups, times = evidence
    edited = patch_zip(ROOT / DOC, "word/charts/chart2.xml", lambda raw: raw.replace(b"77201", b"77200"))
    with pytest.raises(ValueError, match="XLSX"):
        extract(groups, times, word_file=edited)


def test_embedded_workbook(evidence):
    _, groups, times = evidence

    def adjust(blob):
        return patch_zip(BytesIO(blob), "xl/worksheets/sheet1.xml",
                         lambda raw: raw.replace(b"34.136", b"34.186")).getvalue()

    with ZipFile(ROOT / PPT) as p:
        source, = [k for k in p.namelist() if k.endswith(".xlsx") and
                   b"34.136" in ZipFile(BytesIO(p.read(k))).read("xl/worksheets/sheet1.xml")]
    edited = patch_zip(ROOT / PPT, source, adjust)
    with pytest.raises(ValueError, match="XLSX"):
        extract(groups, times, slides_file=edited)


def test_swapped_denominator(evidence, pages, examples):
    grid = deepcopy(pages[4])
    table, = [x for x in grid if x[0][0] == "Bộ lập lịch"]
    table[1][-1] = "11/30"
    with pytest.raises(ValueError, match="Bộ lập lịch"):
        check_tables(pages[1], grid, *evidence[1:], examples)


@pytest.mark.parametrize(("where", "old", "new"), [
    ("body", "mili giây", "giây"), ("body", "0,155", "0,154"),
    ("slide", "56 lịch", "54 lịch"), ("notes", "1.400.955", "1.400.095"),
    ("notes", "39 trong 60", "60 trong 60"), ("notes", "4,904", "4,409"),
])
def test_false_claims(where, old, new, evidence, pages, examples):
    body, _, slides, notes, _ = deepcopy(pages)
    if where == "body":
        body = body.replace(old, new)
    else:
        target = notes if where == "notes" else slides
        for k, v in target.items():
            target[k] = v.replace(old, new)
    with pytest.raises(ValueError):
        check_prose(body, slides, notes, *evidence[1:], examples)
