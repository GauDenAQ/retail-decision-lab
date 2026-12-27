"""Inspect one explicitly supplied archive. No solver, external seed file or data regeneration."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter, process_time
from zipfile import BadZipFile

from . import MIB, NOTICE
from .proof import require
from .evidence import compare, reconstruct
from .report import outputs

HERE = Path(__file__).resolve().parent


def peak_mib():
    if sys.platform == "win32":
        from ctypes import Structure, byref, c_size_t, sizeof, WinDLL
        from ctypes.wintypes import DWORD, HANDLE
        class Memory(Structure):
            _fields_ = [("cb", DWORD), ("page_faults", DWORD), ("peak_ws", c_size_t),
                        ("rest", c_size_t * 7)]
        counters = Memory()
        counters.cb = sizeof(counters)
        system = WinDLL("kernel32")
        system.GetCurrentProcess.restype = HANDLE
        ok = WinDLL("psapi").GetProcessMemoryInfo(HANDLE(system.GetCurrentProcess()),
                                                  byref(counters), counters.cb)
        require(ok, "memory measurement")
        return counters.peak_ws/MIB
    import resource
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss/(MIB if sys.platform == "darwin" else 1024)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON keys")
    return obj


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--compare", type=Path, help="Optional delivery JSON opened AFTER reconstruction")
    parser.add_argument("--extended-sha256", help="Trusted digest for a future complete campaign only")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Compare with the published tables")
    group.add_argument("--write", action="store_true", help="Write local tables once, no overwrites")
    args = parser.parse_args(argv)
    wall, cpu = perf_counter(), process_time()
    source, aux = reconstruct(args.archive, args.extended_sha256)
    payload = outputs(source, aux)
    if args.compare:
        require(args.compare.stat().st_size < 32*MIB, "delivery JSON size")
        comparison = json.loads(args.compare.read_bytes(), object_pairs_hook=unique)
        compare(comparison, source)
    if args.write or args.check:
        require(args.compare is not None, "please also provide the paired delivery JSON")
        files = {HERE/(("extended_" if args.extended_sha256 else "")+k): v for k, v in payload.items()}
        if args.write:
            require(all(not path.exists() for path in files), "outputs exist, use --check")
            for path, content in files.items():
                with path.open("x", encoding="utf8", newline="\n") as dst:
                    dst.write(content)
        for path, content in files.items():
            require(path.read_text(encoding="utf8") == content, "different report "+path.name)
    report = json.loads(payload["claims.json"])
    peak = peak_mib()
    require(0 < peak < 350, "reviewer memory")
    result = dict(disclaimer=NOTICE, campaign=report["campaign"], primary_hits=source["primary"]["hits"],
                  stages=list(source["stages"]), compared=bool(args.compare), tables=args.write or args.check,
                  reviewer_peak_mib=round(peak,3), reviewer_wall_s=round(perf_counter()-wall,4),
                  reviewer_cpu_s=round(process_time()-cpu,4))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError, KeyError, TypeError, ArithmeticError, OSError, BadZipFile, EOFError) as exc:
        raise SystemExit("Inspection failed: "+str(exc)) from None
