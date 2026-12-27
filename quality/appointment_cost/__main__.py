"""Command-line review and one-case calculator."""
import argparse
import json
from zipfile import BadZipFile

from . import HERE, DELAYS, NOTICE
from .study import build, show, verify


def main():
    parser = argparse.ArgumentParser(description="Chi phí giữ hẹn trên bốn lịch cố định P07")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Tính lại và đối chiếu")
    group.add_argument("--write", action="store_true", help="Tạo bằng chứng nếu chưa có")
    group.add_argument("--case", nargs=2, metavar=("SEED","SCENARIO"), help="Chi tiết một ca")
    parser.add_argument("--delay", type=int, choices=DELAYS)
    parser.add_argument("--fee", type=int)
    opt = parser.parse_args()
    try:
        if opt.case:
            delay = 30 if opt.delay is None else opt.delay
            fee = 14000 if opt.fee is None else opt.fee
            item = show(int(opt.case[0]), opt.case[1], delay, fee)
            print(json.dumps(item, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            if opt.delay is not None or opt.fee is not None:
                parser.error("Chỉ dùng --fee và --delay với --case")
            files = ("cases.json","summary.csv")
            if opt.write and any((HERE/name).exists() for name in files):
                raise ValueError("Đã có tệp bằng chứng, dùng --check")
            tables, timing = build()
            if opt.write:
                for name in files:
                    with (HERE/name).open("xb") as stream:
                        stream.write(tables[name])
            verify(tables)
            print(json.dumps(timing, ensure_ascii=False, indent=2, allow_nan=False))
            print("Khớp toàn bộ lựa chọn, kỳ vọng và điểm đã chấm.")
    except (OSError, BadZipFile, ValueError, KeyError, TypeError, IndexError, ArithmeticError) as e:
        print(NOTICE)
        print("Dừng kiểm ·",e)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())

