"""Test the two-source portfolio page and its Markdown figure, including stale builds."""
import json
import xml.etree.ElementTree as ET

import pytest

from . import __main__ as gen


def test_public_page_and_picture():
    payload = gen.build()
    page = (gen.ROOT / "docs/index.html").read_text("utf8")
    assert gen.compile_page(page, payload) == page
    packed = page.split('id="portfolio-data">')[1].split("</script>")[0]
    assert json.loads(packed) == payload
    chart = (gen.ROOT / "publication/portal/atm.svg").read_text("utf8")
    assert gen.render(payload) == chart
    plot = ET.fromstring(chart)
    assert len(plot.findall(".//{*}rect")) == 11
    texts = [n.text for n in plot.findall(".//{*}text")]
    p = payload["projects"][12]
    assert p["project"] == "P13"
    assert payload["notice"] in texts
    assert p["paired"]["buffered"]["mean"] == pytest.approx(-1822.8)
    assert p["paired"]["baseline"]["mean"] == pytest.approx(4383.4)
    for row in p["runs"]:
        pos = texts.index(str(row["seed"]))
        for shift, baseline in enumerate(["buffered", "baseline"], start=1):
            as_int = int(texts[pos+shift].replace("−", "-").replace(".", ""))
            assert as_int == row["scores"]["solve"]-row["scores"][baseline]


@pytest.mark.parametrize("field", ["title", "unit", "pid", "kpi", "n", "seeds", "mean", "paired", "scores", "missing", "extra", "copy", "order", "notice"])
def test_crosscheck(monkeypatch, field):
    index = gen.read("publication/evidence/index.json")
    catalog = gen.read("docs/catalog.json")
    table = catalog["comparison"]
    if field == "missing":
        del table["P02"]
    elif field == "extra":
        table["P17"] = table["P01"]
    elif field == "copy":
        index["projects"][0] = index["projects"][1]
    elif field == "order":
        index["projects"].reverse()
    elif field == "notice":
        catalog["disclaimer"] = ""
    else:
        table["P09"][field] = None
    monkeypatch.setattr(gen, "read", lambda name: index if "evidence" in name else catalog)
    with pytest.raises((KeyError, ValueError)):
        gen.build()


@pytest.mark.parametrize("fragment", [gen.START, gen.STOP, gen.STOP+"\n"+gen.START, gen.START*2+gen.STOP, gen.START+gen.STOP+"x"])
def test_markers(fragment):
    with pytest.raises(ValueError):
        gen.compile_page(fragment+"\n</head>", {})


def test_clean_insert_and_global_script_boundary():
    body = {"demo": "a</script>\nb<q>&"}
    page = gen.compile_page("<head></head>", body)
    assert page.count("</script>") == 1
    assert "</script>\\nb" not in page
    assert json.loads(page.split('id="portfolio-data">')[1].split("</script>")[0]) == body


def test_external_proof_paths():
    doc = (gen.ROOT / "README.md").read_text("utf8")
    payload = gen.build()
    assert payload["archive"]["name"] in doc
    for p in payload["projects"]:
        assert f'](projects/{p["project"]})' in doc
        for key in ("readme","code","review","evidence","warning_path"):
            path = (gen.ROOT / p[key]).resolve()
            assert path.is_file() and path.is_relative_to(gen.ROOT)
    assert len(list((gen.ROOT/"reports").rglob("*.pptx"))) >= 5
