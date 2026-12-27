"""Reconstruct the supplemental observation pins on the Windows reference host only."""
import platform
import sys

from quality.stream_scale_review.records import archived, encoded, lock
from threadpoolctl import threadpool_limits
from . import DEV, KEYS, NOTICE, REFERENCE, need
from .observe import local


def reference():
    need(platform.system() == "Windows", "reference host only")
    lock()
    cases = []
    with threadpool_limits(1):
        for key in KEYS:
            _, n, w = key
            blocks = [local(key, i) for i in range(0, n, w)]
            if key in DEV:
                rows, _ = archived(key)
                for i, sig in enumerate(blocks, 1):
                    need(rows[i]["fingerprint"] == sig["fingerprint"], "historical fingerprint")
            cases.append(dict(key=key, blocks=blocks))
    lock()
    return encoded(dict(disclaimer=NOTICE, post_hoc=True, cases=cases))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--create"]):
        raise SystemExit("Only the initial reference capture supports --create")
    result = reference()
    if sys.argv[1:]:
        with REFERENCE.open("xb") as f:
            f.write(result)
    need(REFERENCE.read_bytes().replace(b"\r\n", b"\n") == result, "reference drift")
    print(NOTICE)
    print("Reference observations checked")
