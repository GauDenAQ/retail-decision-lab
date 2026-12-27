"""Check selected public claims from v1.1 through v2.2. Read-only, no downloads."""

import argparse
import json
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from . import NOTICE, close, digest, lf, read, require
from .adaptive import adaptive
from .cohorts import studio
from .dispatch import dispatch
from .examples import desk, operations, replay
from .markdown import markdown
from .office import office
from .revisions import revisions
from .scale import scale

SOURCES = (
    "reports/scale/ten-million/P01/blocks.jsonl",
    "reports/scale/million/P01/blocks.jsonl",
    "evidence/paired.csv",
    "quality/decisions/replay.json",
    "adaptive/observations.csv",
    "quality/crosscheck/verified.json",
    "dispatch/evidence/observations.csv",
    "docs/desk/examples/3701-combined.json",
    "docs/desk/examples/3701-combined-outcomes.json",
    "research/customer_revision/reused.json",
    "research/cashback_revision/development/pairs.json",
    "research/sequential/development.json",
    "research/trial_revision/corrected.json",
    "research/trial_revision/drift.json",
    "commercial/operations/CHECKS.json",
)


def collect():
    a, b, c, d, x, changes = (
        scale(),
        studio(),
        adaptive(),
        dispatch(),
        desk(),
        revisions(),
    )
    groups = [
        set().union(*read(path).values())
        for path in ("evidence/confirmation-plan.json", "adaptive/pilot-plan.json")
    ]
    groups.append(set(read("dispatch/evidence/seeds.json")))
    require(
        len(set.union(*groups)) == b["seeds"] + c["seeds"] + d["seeds"],
        "reused seed between final study families",
    )
    return dict(
        notice=NOTICE,
        inputs_sha256_lf={k: digest(lf(k)) for k in SOURCES},
        v1_1_scale=a,
        v2_studio=b,
        v2_1_adaptive=c,
        v2_2_dispatch=d,
        development_example=x,
        retrospective=changes,
        operations=operations(),
        office=office(a, b, c, d, x),
        text_checks=markdown(a, b, c, d, changes),
    )


def match(actual, expected, label="claims"):
    require(type(actual) is type(expected), label + " type")
    if isinstance(expected, dict):
        require(actual.keys() == expected.keys(), label + " keys")
        for k, v in actual.items():
            match(v, expected[k], label + "." + k)
    elif isinstance(expected, float):
        close(actual, expected, label, rtol=1e-8, atol=0)
    else:
        require(actual == expected, label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        required=True,
        help="Recompute selected tables and compare the reviewed snapshot",
    )
    parser.add_argument(
        "--replay-examples",
        action="store_true",
        help="Regenerate consent, journey and queue examples with project dependencies",
    )
    parser.add_argument(
        "--details", action="store_true", help="Show per-study results as JSON"
    )
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        actual = collect()
        saved = read("publication/claims/results.json")
        match(actual, saved["tables"])
        extra = None
        if args.replay_examples:
            extra = replay()
            match(extra, saved["examples"])
        result = dict(
            notice=NOTICE,
            check="OK",
            office=actual["office"],
            rows={
                key: actual[key]["cases"]
                for key in ("v2_studio", "v2_1_adaptive", "v2_2_dispatch")
            },
            scale_n=actual["v1_1_scale"]["ten-million"]["n"],
            examples=extra if args.replay_examples else "SKIPPED",
            decisions_archives="NOT READ",
        )
        if args.details:
            result["tables"] = actual
        print(
            json.dumps(
                result,
                allow_nan=False,
                ensure_ascii=False,
                indent=2 if args.details else None,
            )
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        ImportError,
        ArithmeticError,
        ParseError,
        BadZipFile,
    ) as exc:
        print(f"{NOTICE}\nFAILED · {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
