"""Build the pinned comparison from existing evidence or check it without a solver."""
import argparse
import json

from . import NOTICE, compare, must
from .report import SUMMARY, build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check",action="store_true",help="Compare both files, read only")
    mode.add_argument("--record",action="store_true",help="First build only, no overwriting")
    args = parser.parse_args()
    print(NOTICE)
    artifacts = build()
    must(not args.record or not any(path.exists() for path in artifacts),"Already recorded")
    for path,raw in artifacts.items():
        compare(path,raw,record=args.record)
    summary = json.loads(artifacts[SUMMARY])
    for key in ("campaign","constructed","partition","history"):
        print(key,json.dumps(summary[key],ensure_ascii=False,sort_keys=True))


if __name__=="__main__":
    main()

