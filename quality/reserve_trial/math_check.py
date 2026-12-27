"""Recheck mathematical claims and the ten explicitly public dry development records."""

import argparse


from threadpoolctl import threadpool_limits

from . import NOTICE, bounds, panel, review
from .book import book, canonical, same
from .gates import require

EARLY = review.HERE / "dry_preliminary.json"
MATH = review.HERE / "math_preliminary.json"


def calculate():
    inspected = panel.run()
    require(inspected["n"] == 10, "expected ten development cases")
    with threadpool_limits(limits=1):
        enclosures = []
        for j, row in enumerate(inspected["rows"], 1):
            record = review.load_row(j)
            require(record["sha256"] == row["record_sha256"], "dry version changed")
            b = book(row["seed"])
            enclosure = bounds.check_ticks(b, record["body"]["plans"])
            enclosures.append(dict(index=j, **enclosure))
    return inspected, dict(disclaimer=NOTICE, mode="dry", inference=False,
                           tail=inspected["tail"], analytical=bounds.risk_report(),
                           outward=enclosures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create a new preliminary snapshot")
    args = parser.parse_args()
    print(NOTICE)
    values, report = calculate()
    for path, actual in ((EARLY, values), (MATH, report)):
        if args.write and not path.exists():
            with path.open("xb") as out:
                out.write(canonical(actual)+b"\n")
        else:
            same(review.parse(path.read_bytes()), actual, tolerance=1e-11)
    print("Outward checks", sum(row["checked"] for row in report["outward"]))
    print("Per-policy bound", report["analytical"]["expected_probability"][-1])
