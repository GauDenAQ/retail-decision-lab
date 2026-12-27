"""Public development rehearsal or read-only verification of a separately released export."""
import argparse
import json
from pathlib import Path
import sys
from . import STAGES,NOTICE,need
from .common import safe,read


def parse(argv):
    parser=argparse.ArgumentParser(description=NOTICE,allow_abbrev=False)
    modes=parser.add_subparsers(dest="mode",required=True)
    modes.add_parser("dry",allow_abbrev=False)
    modes.add_parser("probe",allow_abbrev=False)
    public=modes.add_parser("published",allow_abbrev=False)
    for key in ("export","registration","head","commit","reviews","stage"):
        options=dict(choices=STAGES) if key=="stage" else {}
        public.add_argument("--"+key,required=True,**options)
    options=[s.partition("=")[0] for s in argv if s.startswith("--")]
    if len(options)!=len(set(options)):
        parser.error("repeated option")
    return parser.parse_args(argv)


def main(argv=None):
    a=parse(sys.argv[1:] if argv is None else argv)
    try:
        from threadpoolctl import threadpool_limits
        if a.mode=="published":
            from .ledger import verify
            root=Path(a.export).absolute()
            safe(root)
            p=read(root/"registration.json")
            with threadpool_limits(1):
                result=verify(root,p,a.registration,a.head,a.commit,a.reviews.split(","),a.stage,dry=False)
        elif a.mode=="dry":
            from .dev import rehearsal
            with threadpool_limits(1):
                result=rehearsal(STAGES[-1])
        else:
            from .faults import challenge
            with threadpool_limits(1):
                result=challenge()
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
        return 0 if result["verified"] else 1
    except Exception as exc:
        # Never print a path, record, or seed from an untrusted export.
        reason=str(exc) if type(exc) is ValueError and str(exc).isascii() and str(exc).replace(" ","").isalpha() else "invalid evidence"
        print(json.dumps(dict(disclaimer=NOTICE,verified=False,reason=reason,error=type(exc).__name__),ensure_ascii=False))
        return 1


if __name__=="__main__":
    raise SystemExit(main())
