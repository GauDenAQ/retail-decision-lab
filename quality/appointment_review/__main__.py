"""Read one sealed package. Never print partial outcomes."""
import argparse
import json
import sys
from struct import error as StructError
from time import perf_counter
from pathlib import Path
from zipfile import BadZipFile, LargeZipFile
from zlib import error as CompressionError

from . import NOTICE
from .archive import review


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error(f"Trùng tham số {option_string}")
        setattr(namespace, self.dest, values)


def peak_bytes():
    if sys.platform == "win32":
        import psutil
        return int(psutil.Process().memory_info().peak_wset)
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Đối chiếu độc lập P07 giữ hẹn. " + NOTICE,
                                     allow_abbrev=False)
    parser.add_argument("archive", type=Path, metavar="trial.zip")
    for name, label in [("sha256", "H"), ("code", "C"), ("seal", "B")]:
        parser.add_argument("--" + name, action=Once, required=True, metavar=label)
    args = parser.parse_args(argv)
    try:
        begin = perf_counter()
        report = review(args.archive, args.sha256, args.code, args.seal)
        report["review"] = {"elapsed_s": round(perf_counter() - begin, 4),
                            "peak_bytes": peak_bytes()}
        print(json.dumps(report, allow_nan=False, ensure_ascii=False, indent=2))
    except (ArithmeticError, AttributeError, IndexError, KeyError, OSError, RuntimeError,
            TypeError, ValueError, BadZipFile, LargeZipFile, EOFError, CompressionError, StructError) as exc:
        print(json.dumps({"notice": NOTICE, "verified": False, "error": str(exc)[:240]},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
