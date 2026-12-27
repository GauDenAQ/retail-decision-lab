"""CLI for read-only inspection or exclusive creation of the P01 export and sidecar."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

from quality.scale_trial_review import NOTICE, STAGES
from quality.scale_trial_review.common import encoded
from .journal import inspect
from .storage import Inventory, canonical, deliver


def package(folder, registration, head, commit, reviews, stage, archive, report, *, dry=False, verify=False):
    inventory = Inventory(canonical(folder, dry))
    result = inspect(inventory, registration, head, commit, reviews, stage, dry)
    return deliver(inventory, result, archive, report, verify)


def main(argv=None):
    parser = argparse.ArgumentParser(description=f"Gói sổ P01 sau khi kiểm published riêng. {NOTICE}",
                                     allow_abbrev=False)
    parser.add_argument("--folder", type=Path, required=True, help="thư mục xuất đã kiểm riêng")
    for key in ("registration","head","commit","reviews"):
        parser.add_argument("--"+key, required=True)
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--zip", type=Path, dest="archive", required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="so lại ZIP và báo cáo, chỉ đọc")
    parser.add_argument("--dry", action="store_true", help="chỉ nhận đăng ký diễn tập")
    raw = sys.argv[1:] if argv is None else argv
    options = [s.partition("=")[0] for s in raw if s.startswith("--")]
    if len(set(options)) != len(options):
        parser.error("tham số lặp")
    args = vars(parser.parse_args(raw))
    args["reviews"] = args["reviews"].split(",")
    try:
        out = package(**args)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError,
            ArithmeticError, RuntimeError, zlib.error) as exc:
        print(json.dumps(dict(disclaimer=NOTICE, ok=False, error=type(exc).__name__,
                              message="Kiểm lại tệp, mốc, dấu, số liệu hoặc quyền ghi độc quyền."),
                         ensure_ascii=False), file=sys.stderr)
        return 1
    summary = {k: out[k] for k in ("disclaimer","dry","stage","review","head","zip","stages")}
    print(json.dumps(dict(ok=True, action="verify" if args["verify"] else "pack",
                          files=out["inventory"]["files"], tree_sha256=out["inventory"]["tree_sha256"],
                          report_sha256=sha256(encoded(out)).hexdigest(), **summary), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
