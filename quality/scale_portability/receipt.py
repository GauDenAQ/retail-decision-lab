"""Private pytest plugin. Activated only by the batch runner with -p."""
import json
import os
from pathlib import Path

from .batches import excluded


_completed = []
_skipped = []
_deselected = []


def pytest_ignore_collect(collection_path):
    # Do not let pytest search excluded subtrees below an explicit suite path.
    # Return None elsewhere so its own --ignore rules still apply.
    if excluded(collection_path):
        return True
    return None


def pytest_deselected(items):
    _deselected.extend(item.nodeid for item in items)


def pytest_runtest_logreport(report):
    if report.skipped or hasattr(report, "wasxfail"):
        reason = report.longrepr
        _skipped.append([report.nodeid, report.when,
                         reason[2] if isinstance(reason, tuple) else str(reason)])
    if report.when == "call":
        _completed.append(report.nodeid)


def pytest_sessionfinish(session):
    data = dict(collected=[item.nodeid for item in session.items],
                completed=_completed, skipped=_skipped, deselected=_deselected)
    with Path(os.environ["RDL_DISCOVERY_RECEIPT"]).open("x", encoding="utf-8") as stream:
        json.dump(data, stream)
