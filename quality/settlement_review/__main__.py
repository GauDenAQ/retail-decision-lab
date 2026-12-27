"""Read-only CLI, one UTF-8 JSON object per invocation."""
import json
import os
import sys

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

from .inputs import DISCLAIMER, Invalid, need
from .review import verify_public, verify_run


def main(args=None):
    args = sys.argv[1:] if args is None else args
    usage = "python -m quality.settlement_review RUN [--expect-seed N] | --public | --diagnose"
    try:
        if args == ["--public"]:
            out = verify_public()
        elif args == ["--diagnose"]:
            from .diagnose import diagnose
            out = diagnose()
        elif args in (["--help"], ["-h"]):
            out = dict(disclaimer=DISCLAIMER, usage=usage)
        else:
            need(len(args) in (1, 3) and args[0] and not args[0].startswith("-"), usage)
            seed = None
            if len(args) == 3:
                need(args[1] == "--expect-seed" and args[2].isascii()
                     and args[2].isdecimal() and len(args[2]) <= 20, usage)
                seed = int(args[2])
            out = verify_run(args[0], expect_seed=seed)
    except Invalid as exc:
        out = dict(disclaimer=DISCLAIMER, ok=False, error=str(exc))
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, AttributeError,
            RecursionError, RuntimeError) as exc:
        out = dict(disclaimer=DISCLAIMER, ok=False,
                   error="Không thể đối chiếu hồ sơ. " + type(exc).__name__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, allow_nan=False, sort_keys=True))
    return int(out.get("ok") is False)


if __name__ == "__main__":
    raise SystemExit(main())
