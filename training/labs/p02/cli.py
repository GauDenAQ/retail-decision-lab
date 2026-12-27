"""UTF-8 JSON CLI. Submission contents are never evaluated or imported."""

import argparse
import json
from pathlib import Path
import re
import sys

from .domain import DISCLAIMER, checked_case, make_case, submission
from .grading import failed, grade

MAX_BYTES = 64 * 1024


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Tham số lệnh không hợp lệ. Xem --help.")


def _check_flags(tokens):
    """Check the entire argument list before argparse can exit early for help."""
    seen = set()
    for token in tokens:
        if token.startswith("--"):
            flag = token.partition("=")[0]
        elif re.fullmatch(r"-h+", token):
            if len(token) > 2:
                raise ValueError("Tham số lệnh bị lặp (-h).")
            flag = "--help"
        else:
            continue
        if flag in seen:
            raise ValueError("Tham số lệnh bị lặp.")
        seen.add(flag)


def arguments(argv):
    tokens = list(sys.argv[1:] if argv is None else argv)
    _check_flags(tokens)
    parent = Parser(description=DISCLAIMER, allow_abbrev=False)
    modes = parent.add_subparsers(dest="mode", required=True)
    for name, fields in (("new", ["seed", "out"]), ("grade", ["case", "submission"]),
                         ("solve", ["case", "out"])):
        p = modes.add_parser(name, description=DISCLAIMER, allow_abbrev=False)
        for field in fields:
            p.add_argument("--" + field, required=True)
    return parent.parse_args(tokens)


def _object(pairs):
    result = {}
    for key, item in pairs:
        if key in result:
            raise ValueError("Khóa JSON bị lặp.")
        result[key] = item
    return result


def _int(text):
    if len(text) > 12:
        raise ValueError("Số ngoài miền.")
    return int(text)


def _reject(text):
    raise ValueError("Chỉ nhận số nguyên.")


def _local(text):
    if not text or text.replace("\\", "/").startswith("//"):
        raise ValueError("Cần đường dẫn tệp cục bộ.")
    return Path(text)


def read_json(path):
    if not path.is_file():
        raise ValueError("Không tìm thấy tệp JSON thông thường.")
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Tệp JSON vượt giới hạn 64 KiB.")
    try:
        return json.loads(data.decode("utf-8-sig"), object_pairs_hook=_object,
                          parse_int=_int, parse_float=_reject, parse_constant=_reject)
    except (ValueError, RecursionError):
        raise ValueError("JSON không hợp lệ. Kiểm tra UTF-8, khóa trùng và kiểu số.") from None


def _save(path, obj):
    payload = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(payload)


def dispatch(args):
    if args.mode == "new":
        if not re.fullmatch(r"[0-9]{1,10}", args.seed):
            raise ValueError("Seed phải là số nguyên từ 0 đến 2147483647.")
        case = make_case(int(args.seed))
        folder = _local(args.out)
        folder.mkdir(parents=True, exist_ok=True)
        paths = [folder / "case.json", folder / "submission.json"]
        if any(p.exists() or p.is_symlink() for p in paths):
            raise FileExistsError
        _save(paths[0], case)
        _save(paths[1], submission(case))
        return dict(disclaimer=DISCLAIMER, case_id=case["case_id"], seed=case["seed"],
                    files=[p.name for p in paths], feedback=["Đã tạo đề và mẫu chưa giải."])
    case = checked_case(read_json(_local(args.case)))
    if args.mode == "grade":
        return grade(case, read_json(_local(args.submission)))
    from .answers.solution import solve
    target = _local(args.out)
    answer = solve(case)
    if grade(case, answer)["score"] != 100:
        raise ValueError("Lời giải mẫu chưa khớp bộ kiểm độc lập.")
    target.parent.mkdir(parents=True, exist_ok=True)
    _save(target, answer)
    return dict(disclaimer=DISCLAIMER, case_id=case["case_id"],
                feedback=["Đã lưu lời giải mẫu vào tệp mới."])


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = dispatch(arguments(argv))
    except FileExistsError:
        result = failed("Đích đã tồn tại. Chọn tên mới để bảo toàn tệp cũ.")
    except (OSError, OverflowError):
        result = failed("Không thể đọc hoặc ghi tệp cục bộ. Kiểm tra đường dẫn và quyền.")
    except ValueError as exc:
        result = failed(str(exc))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
