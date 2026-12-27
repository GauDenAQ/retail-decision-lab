"""Bản nộp đối chứng. Sao chép mô-đun và thay nội dung choose khi làm bài."""
from __future__ import annotations

import json
import sys

from .cli import Parser, _check_flags, _local, _save, read_json
from .domain import DISCLAIMER, KEEP, checked_case, submission


def choose(case):
    """Trả về hai chuỗi mã biểu phí. Mặc định từ chối mở gói mới."""
    # Hãy dựng bảng phí hợp lệ, dự báo lựa chọn và kiểm quỹ ở cả hai kịch bản.
    # Thay dòng dưới bằng quyết định của bạn. Không đọc mã chấm hay đáp án.
    return KEEP, KEEP


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tokens = list(sys.argv[1:] if argv is None else argv)
    parser = Parser(description=DISCLAIMER, allow_abbrev=False)
    parser.add_argument("--case", required=True)
    parser.add_argument("--out", required=True)
    try:
        _check_flags(tokens)
        args = parser.parse_args(tokens)
        case = checked_case(read_json(_local(args.case)))
        base, robust = choose(case)
        _save(_local(args.out), submission(case, base, robust))
    except (ValueError, OSError):
        print(json.dumps(dict(disclaimer=DISCLAIMER, error="Kiểm tra đề và tên tệp đích mới."),
                         ensure_ascii=False))
        return 1
    print(json.dumps(dict(disclaimer=DISCLAIMER, written=True), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
