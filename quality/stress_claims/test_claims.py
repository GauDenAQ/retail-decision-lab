"""Cross-media consistency tests. All counterexamples are mutated in memory."""

from copy import deepcopy
from fractions import Fraction
from io import BytesIO
from zipfile import ZipFile

import pytest

from . import measure as source
from .__main__ import preciseness
from .measure import ROOT, binomial_tail, measure
from .office import DOC, PPT, read_reports
from .web import check_rendered, rendered, source_checks


@pytest.fixture(scope="module")
def raw():
    return measure()


@pytest.fixture(scope="module")
def page():
    return rendered()


def patch_zip(file, key, transformer):
    """Return another in-memory copy, preserving all unaffected parts and relationships."""
    copied = BytesIO()
    with ZipFile(file) as book, ZipFile(copied, "w") as out:
        assert key in book.namelist()
        for info in book.infolist():
            original = book.read(info)
            modified = transformer(original) if info.filename == key else original
            out.writestr(info, modified)
    copied.seek(0)
    return copied


def replace(old, new):
    def transform(content):
        assert old in content
        return content.replace(old, new, 1)
    return transform


def test_reports_are_read_not_just_the_build_scripts(raw):
    body, slides, notes = read_reports(*raw)
    assert len(slides) == len(notes) == 10
    assert "mô phỏng" in body.lower() and "144" in notes[4]


def test_reject_unqualified_amounts_in_actual_report_context(raw):
    body, slides, _ = read_reports(*raw)
    app = source_checks()
    old_word = "Tại 237,14 điểm, hai lịch hòa nhau theo trung bình mẫu."
    old_slide = "237,14 điểm. Mức phí hòa vốn trong mẫu. Khoảng ước lượng 95% vẫn chứa 0."
    assert len(list(preciseness(old_word, old_slide, app))) == 2
    # Give both real passages an explicit approximation sign in memory only.
    for_qa = [part.replace("237,14", "≈ 237,14") for part in (body, slides[6])]
    assert not list(preciseness(*for_qa, app))


def test_distinct_estimands(raw):
    summary, facts = raw
    assert summary["P02"]["primary"]["mean_k"] == pytest.approx(971.48661064, abs=1e-7)
    assert facts["pooled"] == pytest.approx(1233.4355991, abs=1e-7)
    assert summary["P13"]["primary"]["mean_k"] == pytest.approx(1320.673333, abs=1e-6)
    assert facts["full_delta"] == pytest.approx(1170.913333, abs=1e-6)
    assert facts["both_pass"] == pytest.approx((111, 1402.036036), abs=1e-6)
    assert facts["pooled_simple"] == pytest.approx(.98279738375, abs=1e-10)
    assert facts["both_machine_indicators"] == 14


def test_rounding_is_not_a_root(raw):
    summary, facts = raw
    threshold = summary["P03"]["posthoc_base"]["full"]
    assert 237.14 < threshold["break_even_bp"] < 237.15
    assert facts["rounded"]["237.14"]["mean_k"] > 0 > facts["rounded"]["237.15"]["mean_k"]
    assert facts["rounded"]["157.67"]["ci95_k"][0] > 0
    assert 157.67 < threshold["posthoc_fieller_bp"][0] < 157.68
    app = "xấp xỉ '+fmt(p.break_even_bp)+' điểm"
    assert len(list(preciseness("Tại 237,14 điểm", "237,14 điểm. Khoảng t 95%", app))) == 2
    assert not list(preciseness("Gần 237,14 điểm", "237,14 điểm · số làm tròn", app))


def test_service_exact_discrete_thresholds(raw):
    summary, facts = raw
    assert binomial_tail(4) < Fraction(1, 540) < binomial_tail(5)
    methods = summary["P13"]["scenes"]["shift"]["methods"]
    ceiling = Fraction(methods["premium"]["through"])
    assert Fraction("0.9904601") <= ceiling < Fraction("0.9904602")
    assert all(ceiling < Fraction(methods[k]["through"]) for k in ("shield", "reserve"))
    assert facts["daily"][7:10] == pytest.approx([162.44, 476.3866666667, 662.86])


@pytest.mark.parametrize("publication, part, old, new", [
    (DOC, "word/document.xml", "98,293%", "98,294%"),
    (DOC, "word/charts/chart1.xml", "14691.170406", "14691.171406"),
    (DOC, "word/charts/chart3.xml", "$B$2:$B$15", "$B$1:$B$14"),
    (PPT, "ppt/slides/charts/chart2.xml", ">39<", ">38<"),
    (PPT, "ppt/slides/slide5.xml", "+1.547,28", "−1.547,28"),
    (PPT, "ppt/notesSlides/notesSlide6.xml", "223,03", "223,30"),
    (PPT, "ppt/notesSlides/notesSlide9.xml", "2758185422088", "2758185422089"),
])
def test_document_drift(raw, publication, part, old, new):
    edited = patch_zip(ROOT / publication, part, replace(old.encode(), new.encode()))
    with pytest.raises(ValueError):
        read_reports(*raw, **({"word_file": edited} if publication == DOC else {"slides_file": edited}))


@pytest.mark.parametrize("publication,part,old,new", [
    (DOC, "word/embeddings/chart2.xlsx", b"2432.939874", b"2432.939974"),
    (PPT, "ppt/slides/charts/embeddings/package.xlsx", b"7433.83", b"7433.38"),
])
def test_embedded_cells_checked_even_when_display_unchanged(raw, publication, part, old, new):
    def workbook(content):
        return patch_zip(BytesIO(content), "xl/worksheets/sheet1.xml", replace(old, new)).getvalue()

    edited = patch_zip(ROOT / publication, part, workbook)
    with pytest.raises(ValueError, match="XLSX"):
        read_reports(*raw, **({"word_file": edited} if publication == DOC else {"slides_file": edited}))


def test_detect_chart_and_book_both_changed(raw):
    def workbook(content):
        return patch_zip(BytesIO(content), "xl/worksheets/sheet1.xml",
                         replace(b"6462.34", b"6462.33")).getvalue()

    d = patch_zip(ROOT / PPT, "ppt/slides/charts/embeddings/package.xlsx", workbook)
    d = patch_zip(d, "ppt/slides/charts/chart1.xml", replace(b"6462.34", b"6462.33"))
    with pytest.raises(ValueError, match="giá trị B4"):
        read_reports(*raw, slides_file=d)


@pytest.mark.parametrize("domain", ["P02", "P03", "P13"])
def test_missing_seed_or_duplicate_even_if_csv_signatures_bypassed(monkeypatch, domain):
    file = {"P02": "scores.csv", "P03": "development.csv", "P13": "evaluation.csv"}[domain]
    original = source.stream

    def changed(root, name):
        rows = list(original(root, name))
        if name.endswith("/" + file):
            rows[1] = rows[0].copy()
        yield from rows

    monkeypatch.setattr(source, "stream", changed)
    with pytest.raises(ValueError):
        {"P02": source.menu, "P03": source.funding, "P13": source.service}[domain](ROOT, {})


def test_site_formulas_and_display(raw, page):
    source_checks()
    check_rendered(page, raw[0])


@pytest.mark.parametrize("alter", ["threshold", "cost", "interval", "bar", "negative"])
def test_site_corruption(raw, page, alter):
    changed = deepcopy(page)
    if alter == "threshold":
        changed["threshold"]["base"][130]["method"] = "premium"
    elif alter == "cost":
        cell = changed["pages"]["P13"]["shift"]
        cell["html"] = cell["html"].replace("39.133,01", "39.133,10")
    elif alter == "interval":
        row = changed["prices"]["full"]
        row["250"] = row["250"].replace("925,4", "925,5")
    elif alter == "bar":
        cell = changed["pages"]["P13"]["shift"]
        cell["html"] = cell["html"].replace('width="240"', 'width="241"')
    else:
        cell = changed["pages"]["P02"]["strict70_k"]
        cell["html"] = cell["html"].replace("-322,09", "+322,09")
    with pytest.raises(ValueError):
        check_rendered(changed, raw[0])
