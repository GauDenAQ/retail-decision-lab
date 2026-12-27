"""Private pytest plugin. Activated only by the batch runner with -p."""
import json
import os
from pathlib import Path


_completed = []
_skipped = []


def pytest_runtest_logreport(report):
    if report.skipped or hasattr(report, "wasxfail"):
        _skipped.append(report.nodeid)
    if report.when == "call":
        _completed.append(report.nodeid)


def pytest_sessionfinish(session):
    data = dict(collected=[item.nodeid for item in session.items],
                completed=_completed, skipped=_skipped)
    with Path(os.environ["RDL_DISCOVERY_RECEIPT"]).open("x", encoding="utf-8") as stream:
        json.dump(data, stream)
