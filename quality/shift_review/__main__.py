"""No changes to archived data or author code."""
import argparse
import json
from time import perf_counter
import zipfile

from . import NOTICE
from .check import case, validate


def main():
    parser = argparse.ArgumentParser(description="Kiểm độc lập lịch P07 đang thực hiện")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Đối chiếu toàn bộ hồ sơ đã khóa")
    group.add_argument("--case", nargs=2, metavar=("SEED","SCENARIO"),
                       help="Xem các khoản thay đổi giá trị ròng của một ca nhỏ")
    arg = parser.parse_args()
    try:
        if arg.case:
            example = case(int(arg.case[0]),arg.case[1])
            print(json.dumps(example,ensure_ascii=False,indent=2,allow_nan=False))
        else:
            begin = perf_counter()
            verified = validate()
            print(NOTICE)
            print("Khớp gói",verified["manifest_sha256"])
            counts = verified["counts"]
            print(counts["checked_records"],"bản ghi,",counts["planning_calls"],"lần lập lịch,",
                  counts["observations"],"dòng đối chiếu.")
            print("Chênh lệch ứng viên trừ lịch danh nghĩa ·",verified["unit"])
            for scene, summary in verified["scenarios"].items():
                v = summary["paired"]
                print(f"{scene:<10} {v['mean']:>11.2f}   {v['wins']} thắng, {v['ties']} hòa, {v['losses']} thua")
            print("Hậu kiểm · đảo dấu kỳ vọng với nhiễu chung vùng",
                  verified["cluster_post_hoc"]["reversals"])
            print(f"Đã kiểm trong {perf_counter()-begin:.2f} giây.")
    except (OSError, zipfile.BadZipFile, ValueError, TypeError, IndexError, KeyError, ArithmeticError) as exc:
        print(NOTICE)
        print("Dừng kiểm ·",exc)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())

