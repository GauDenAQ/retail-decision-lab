"""A JSON-only marker. No student file is ever imported or executed by this CLI."""

import argparse
import json
from pathlib import Path
import re
import sys

from . import NOTICE
from .data import blank, make_case, validate
from .grader import failure, grade

HERE = Path(__file__).resolve().parent


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Sai tham số. Xem python -m training.impact --help")


def options(args):
    flags = [s.partition("=")[0] for s in args if s.startswith("--")]
    if len(set(flags)) != len(flags):
        raise ValueError("Mỗi cờ chỉ được dùng một lần.")
    parser = Parser(prog="python -m training.impact", description=NOTICE, allow_abbrev=False)
    sub = parser.add_subparsers(dest="task", required=True)
    commands = {
        "new": "Tạo đề, gợi ý, bản khởi đầu và mẫu JSON trong một thư mục mới.",
        "grade": "Chấm tệp JSON. Không chạy mã người nộp.",
        "solve": "Tạo lời giải mẫu sau khi đã thử.",
        "demo": "Chấm sáu phương án dựng sẵn, gồm năm lỗi cố ý.",
    }
    for name, detail in commands.items():
        cmd = sub.add_parser(name, allow_abbrev=False, help=detail, description=NOTICE)
        if name == "new":
            cmd.add_argument("--seed", required=True)
        else:
            cmd.add_argument("--case", type=Path, required=True)
        if name in ("new", "solve"):
            cmd.add_argument("--out", type=Path, required=True)
        if name == "grade":
            cmd.add_argument("--submission", type=Path, required=True)
    return parser.parse_args(args)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON có khóa trùng.")
    return obj


def _finite(text):
    raise ValueError("JSON chứa số không hữu hạn.")


def read(path, limit):
    if path.suffix.lower() != ".json" or path.is_symlink() or not path.is_file():
        raise ValueError("Cần một tệp JSON thường có sẵn.")
    with path.open("rb") as src:
        data = src.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Tệp quá lớn.")
    try:
        value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique, parse_constant=_finite)
        json.dumps(value, allow_nan=False)
        return value
    except (ValueError, OverflowError, RecursionError) as exc:
        raise ValueError("JSON lỗi, khóa trùng hoặc có giá trị không hữu hạn.") from exc


def write(path, value):
    if path.suffix.lower() != ".json":
        raise ValueError("Tệp trả lời cần đuôi .json.")
    text = json.dumps(value, allow_nan=False, ensure_ascii=False, indent=2) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as dst:
        dst.write(text)


def new(folder, seed):
    if not re.fullmatch(r"[0-9]{1,10}", seed):
        raise ValueError("Hạt bài tập phải là số nguyên không âm.")
    case = make_case(int(seed))
    templates = {k: (HERE / k).read_bytes() for k in ("DE_BAI.md", "GOI_Y.md", "starter.py")}
    folder.mkdir(parents=True, exist_ok=False)
    write(folder / "case.json", case)
    write(folder / "submission.json", blank(case))
    for name, body in templates.items():
        with (folder / name).open("xb") as dst:
            dst.write(body)
    return dict(disclaimer=NOTICE, case_id=case["case_id"], seed=case["seed"],
                files=["case.json", "submission.json", *templates])


def command(opt):
    if opt.task == "new":
        return new(opt.out, opt.seed)
    case = validate(read(opt.case, 512_000))
    if opt.task == "grade":
        return grade(case, read(opt.submission, 32_768))
    from .answers import MODES, solve
    if opt.task == "solve":
        sample = solve(case)
        result = grade(case, sample)
        if result["score"] != 100 or not result["passed"]:
            raise ValueError("Lời giải mẫu không khớp bộ kiểm.")
        write(opt.out, sample)
        return result
    examples = {k: grade(case, solve(case, k)) for k in MODES}
    if any(r["passed"] != (k == "correct") for k, r in examples.items()):
        raise ValueError("Kiểm chứng bài mẫu không đúng như dự kiến.")
    return dict(disclaimer=NOTICE, case_id=case["case_id"], verified=True, examples=examples)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = command(options(sys.argv[1:] if argv is None else argv))
    except FileExistsError:
        result = failure("Đích đã tồn tại. Hãy chọn một tên mới.")
    except OSError:
        result = failure("Không đọc hoặc tạo được tệp. Kiểm tra thư mục và quyền truy cập.")
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        result = failure(str(exc) if type(exc) is ValueError else "Dữ liệu không hợp lệ.")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
