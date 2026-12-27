"""RDL-90. Run a fresh reproducibility audit or the independent stress controls."""
from __future__ import annotations

import argparse
import json

from quality.scheduling_review.proof import require

from . import NOTICE
from .controls import challenge, tiny
from .independent import canonical
from .replicate import HERE, execute, load_reference, summarize


def deterministic(r):
    return [{k:v for k,v in row.items() if k not in ("solve_s","external_s")} for row in r["rows"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("example","tiny","benchmark"))
    parser.add_argument("--record",action="store_true",help="Create missing review evidence only")
    args = parser.parse_args()
    print(NOTICE,flush=True)
    if args.action == "example":
        print(json.dumps(challenge(),indent=2,ensure_ascii=False))
        return
    path = HERE / (args.action+".json")
    saved = None
    if args.record:
        require(not path.exists(),"Already exists. Use the default replay command.")
    else:
        saved = json.loads(path.read_bytes())
        require(saved["disclaimer"] == NOTICE,"Missing disclaimer")
        if args.action == "benchmark":
            require(saved["summary"] == summarize(saved["rows"],load_reference()),"Stored review summary")
    observed = tiny() if args.action == "tiny" else execute()
    if saved is None:
        with path.open("x",encoding="utf-8",newline="\n") as file:
            json.dump(observed,file,indent=2,allow_nan=False,ensure_ascii=False)
            file.write("\n")
    elif args.action == "tiny":
        require(canonical(saved) == canonical(observed),"Tiny controls differ")
    else:
        require(saved["source_sha256"] == observed["source_sha256"] and
                canonical(deterministic(saved)) == canonical(deterministic(observed)), "Replay differs")
    print("Recorded" if args.record else "Replayed",path.name)
    if args.action == "tiny":
        print(observed)
    else:
        print(observed["environment"])
        for profile,group in observed["summary"].items():
            for mode in ("guard","compare"):
                print(profile,mode,group[mode])


if __name__ == "__main__":
    main()

