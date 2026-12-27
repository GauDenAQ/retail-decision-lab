"""Replay saved examples or regenerate the synthetic exercise matrix."""

import argparse
import json

from quality.certificate_review import NOTICE
from quality.certificate_review.contract import check, same

from .exercise import EXTRA, HERE, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="Recheck only the shipped examples")
    modes.add_argument("--replay", action="store_true", help="Also generate the full matrix and try mutations")
    modes.add_argument("--record", action="store_true", help="Record a missing development matrix once")
    args = parser.parse_args()
    output = HERE / "evidence.json"
    check(not args.record or not output.exists(), "refusing to overwrite evidence")
    print(NOTICE, flush=True)
    data = snapshot(replay=not args.check)
    if args.record:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
    saved = json.loads(output.read_bytes())
    check(set(saved["generated"]) == set(EXTRA), "incomplete matrix")
    if args.check:
        saved.pop("generated")
        saved.pop("tree_as_disabled")
        saved.pop("non_strict_guard")
    same(saved, data, "different evidence, program or schedule")
    print("examples", len(data["examples"]), "generated", len(data.get("generated", {})))


if __name__ == "__main__":
    main()
