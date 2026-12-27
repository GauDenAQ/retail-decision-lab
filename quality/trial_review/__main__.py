"""Read-only cross-check with the local development archive."""

import json
import sys
from threadpoolctl import threadpool_limits
from .p12 import NOTICE, inspect, require


def unique(items):
    record = dict(items)
    require(len(record) == len(items), "duplicate JSON key")
    return record


def request(stream):
    raw = stream.read(65537)
    require(len(raw)<=65536, "P12 request exceeds 64 KiB")
    body = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    require(type(body) is dict and set(body)=={"data","decision","cfg"}, "P12 request schema")
    return inspect(**body)


def main():
    try:
        if sys.argv[1:] == ["--p12"]:
            result = request(sys.stdin.buffer)
        elif len(sys.argv)==1:
            from .panel import verify
            with threadpool_limits(limits=1):
                result = verify()
        else:
            raise ValueError("expected no arguments, or --p12 and a JSON object on stdin")
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except (ArithmeticError, KeyError, TypeError, IndexError, ValueError, OSError, RecursionError) as exc:
        print(json.dumps(dict(disclaimer=NOTICE,error=str(exc)[:160]),ensure_ascii=False),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
