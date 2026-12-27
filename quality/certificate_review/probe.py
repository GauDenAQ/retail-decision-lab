"""Check whether the source replayers cover ancillary metadata. Operates on in-memory copies."""

from __future__ import annotations

import json

from . import NOTICE
from .contract import check
from .panel import FOLLOW, HOME, pinned


def probe(fn, original, packed, key, replacement):
    # A single-field mutation leaves every mathematical observation unchanged.
    table = pinned(original)
    check(table["rows"][0][key] != replacement, "unchanged test field")
    table["rows"][0][key] = replacement
    try:
        fn(table, packed.read_bytes())
    except (ValueError, TypeError, KeyError):
        return "rejected"
    return "accepted"


def main():
    from research.certificate_engine.replay import check as check_main
    from research.certificate_engine.followup.study import check as check_quick

    print(json.dumps(dict(disclaimer=NOTICE, primary_staff_4_to_99=probe(
        check_main, HOME/"results.json", HOME/"certificates.jsonl.gz", "staff", 99),
        followup_order_removed=probe(check_quick, FOLLOW/"timings.json", FOLLOW/"quick.jsonl.gz",
                                     "order", [])), ensure_ascii=False))


if __name__ == "__main__":
    main()

