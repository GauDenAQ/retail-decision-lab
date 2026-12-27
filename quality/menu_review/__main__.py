"""Command line. Always read-only."""
import argparse
import json
import time
from . import NOTICE
from .review import check, check_examples


def peak():
    try:
        import psutil
        info = psutil.Process().memory_info()
        if hasattr(info,"peak_wset"):
            return round(info.peak_wset/2**20,2)
    except ImportError:
        pass
    try:
        import resource, sys
        size = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(size/(2**20 if sys.platform=="darwin" else 1024),2)
    except ImportError:
        return None


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False,description=NOTICE)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--examples",action="store_true")
    args = parser.parse_args()
    start,cpu = time.perf_counter(),time.process_time()
    output = dict(notice=NOTICE,verified=False)
    try:
        if args.examples:
            output.update(verified=True,examples=check_examples())
        else:
            ties = {}
            report = check(diagnostics=ties)
            n = len(report["details"])
            output.update(verified=True,boundary=ties,markets=n,rows=report["rows"],original_lp=2*n,
                          additional_lp=3*n,max_score_error=report["errors"]["score"],
                          max_stress_error=max(x["lp"]["errors"]["stress"] for x in report["details"]))
    except Exception as exc:
        output["error"] = f"{type(exc).__name__} {exc}"
    output.update(seconds=round(time.perf_counter()-start,3),
                  cpu_seconds=round(time.process_time()-cpu,3),peak_mib=peak())
    print(json.dumps(output,ensure_ascii=False,allow_nan=False))
    return int(not output["verified"])


if __name__=="__main__":
    raise SystemExit(main())
