"""Public summary and chart-ready tables. Inputs and presentation are versioned separately."""
import json
from . import menu, funding, service
from .common import HERE, NOTICE, clean, hashes, parse, require, snapshot

BUILDERS = {"P02": menu.build, "P03": funding.build, "P13": service.build}
SUMMARY = HERE / "summary.json"
PINS = HERE / "sha256_lf.json"


def encode(obj):
    return (json.dumps(obj, allow_nan=False, ensure_ascii=False, indent=2)+"\n").encode("utf8")


def read():
    data = snapshot()
    expected = parse(PINS.read_bytes())
    actual = hashes(data)
    for path in sorted(set(actual)|set(expected)):
        require(actual.get(path)==expected.get(path), f"Sai dấu LF {path}")
    return data


def summary():
    data = read()
    return clean(dict(notice=NOTICE, schema=1, evidence="sha256_lf.json",
                      studies={k:fn(data)[0] for k,fn in BUILDERS.items()}))


def check():
    expected = encode(summary())
    require(expected==SUMMARY.read_bytes().replace(b"\r\n",b"\n"), "Sai summary.json")
    return dict(notice=NOTICE, matched=list(BUILDERS))


def chart(code):
    """Return one JSON-safe envelope. Never flatten scenarios into independent observations."""
    require(code in BUILDERS,"Chỉ nhận P02, P03 hoặc P13")
    stats, tables = BUILDERS[code](read())
    published = parse(SUMMARY.read_bytes())
    require(published["notice"]==NOTICE and published["schema"]==1
            and encode(published["studies"][code])==encode(clean(stats)), "Sai tổng hợp")
    return dict(notice=NOTICE,schema=1,study=code,summary=clean(stats),**tables)
