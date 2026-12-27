"""Negative tests in memory. Never edit the source evidence or delivery files."""
from io import BytesIO
from zipfile import ZipFile

from check import check_package, charts
from build import TARGET
from layout import DISCLAIMER, require
from evidence import inputs, audit_cohort, audit_rehearsal


def rejected(fn, needle):
    try:
        fn()
    except ValueError as exc:
        require(needle in str(exc), "Unexpected reason: " + str(exc))
    else:
        raise AssertionError("Mutation accepted: " + needle)


def edit(part, old, new):
    result = BytesIO()
    with ZipFile(TARGET) as src, ZipFile(result,"w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == part:
                require(old in data, "Target did not match")
                data = data.replace(old, new, 1)
            dst.writestr(name,data)
    return result.getvalue()


def test_negative():
    raw, summary, seeds, demo, y = inputs()
    raw[0]["score"] = str(int(raw[0]["score"])+1)
    rejected(lambda: audit_cohort(raw,summary,seeds), "Planning ledger")
    raw[0]["score"] = str(int(raw[0]["score"])-1)
    raw[0]["reference"] = "candidate"
    rejected(lambda: audit_cohort(raw,summary,seeds), "Lookahead")
    raw, summary, seeds, demo, y = inputs()
    summary["statistics"]["primary"]["ci95"][0] += 0.01
    rejected(lambda: audit_cohort(raw,summary,seeds), "6995")
    demo["recommendation"] = "rebuild"
    rejected(lambda: audit_rehearsal(demo,y), "Prior decision")
    demo["recommendation"] = "candidate"
    y["candidate"]["spend"] += 1
    rejected(lambda: audit_rehearsal(demo,y), "Realized")
    demo["plans"]["candidate"]["friction"] += 600
    rejected(lambda: audit_rehearsal(demo,y), "Change cost")
    xml = edit("word/charts/chart1.xml",b"Data!$B$2:$B$5",b"Data!$B$3:$B$6")
    rejected(lambda: charts(xml), "Data!")
    xml = edit("word/charts/chart2.xml",b"-3561.3075",b"-3561.8075")
    rejected(lambda: charts(xml), "-3561")
    xml = edit("word/_rels/document.xml.rels",b"https://gaudenaq.github.io/",b"file:///")
    rejected(lambda: check_package(xml), "External data dependency")


if __name__ == "__main__":
    test_negative()
    print(DISCLAIMER)
    print("9 altered cases rejected in memory.")
