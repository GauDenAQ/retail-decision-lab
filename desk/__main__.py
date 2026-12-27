"""Open the decision desk locally or recheck an exercise from disk."""

import argparse
from .service import Exercises, DEFAULT_PATH
from .web import serve
from dispatch.trial import DISCLAIMER


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--verify", action="store_true")
    g.add_argument("--replay", metavar="CASE_ID")
    a = p.parse_args()
    print(DISCLAIMER, flush=True)
    if not (a.verify or a.replay is not None):
        return serve(a.port, not a.no_browser)
    if not DEFAULT_PATH.is_file():
        p.error("Chưa mở bàn điều phối trên máy này.")
    service = Exercises()
    print("Số lượt đã kiểm tra trong sổ", service.ledger.verify())
    if a.replay is not None:
        row = service.replay(a.replay)
        print("Đã giải lại và kiểm tra", row["id"], row["exercise"]["input_hash"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
