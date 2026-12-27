"""Giao diện ngoại tuyến cho các đề lập lịch giả lập."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import BadConfig, InvalidReport, Unavailable, markdown, run, verify
from .rules import SCENARIOS, SIZES, encode, need

MAX_BYTES = 16 * 1024**2


def _object(entries):
    obj = {}
    for key, value in entries:
        need(key not in obj, "Trùng khóa JSON.")
        obj[key] = value
    return obj


def _bad(_):
    raise InvalidReport("Hồ sơ không được chứa số thực hoặc giá trị không hữu hạn.")


def _integer(text):
    need(len(text) <= 32, "Số nguyên quá dài.")
    return int(text)


def _text(path):
    with path.open("rb") as src:
        raw = src.read(MAX_BYTES + 1)
    need(len(raw) <= MAX_BYTES, "Hồ sơ lớn hơn 16 MiB.")
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def _read(path):
    return json.loads(_text(path), object_pairs_hook=_object, parse_int=_integer,
                      parse_float=_bad, parse_constant=_bad)


def _save(folder, record, summary):
    raw = encode(record) + b"\n"
    need(len(raw) <= MAX_BYTES, "Hồ sơ lớn hơn 16 MiB.")
    files = [("summary.json", json.dumps(summary, ensure_ascii=False, indent=2,
                                         sort_keys=True, allow_nan=False).encode() + b"\n"),
             ("report.md", markdown(summary).encode("utf-8")), ("result.json", raw)]
    # Exclusive creation. The last file doubles as the completion marker.
    folder.mkdir(parents=True, exist_ok=False)
    for filename, data in files:
        with (folder / filename).open("xb") as stream:
            stream.write(data)


def _bundle(path, summary):
    ref = path.parent
    need(encode(_read(ref / "summary.json")) == encode(summary), "summary.json sai số liệu.")
    need(_text(ref / "report.md") == markdown(summary), "report.md không khớp.")


def parser():
    app = argparse.ArgumentParser(description=__doc__)
    modes = app.add_subparsers(dest="cmd", required=True)
    create = modes.add_parser("run", help="Sinh đề, lập lịch, kiểm và lưu trong thư mục mới")
    create.add_argument("--seed", type=int, default=13601, help="Hạt giả lập 13601–13699")
    create.add_argument("--profile", choices=SIZES, default="smoke", help="smoke 80, small 1.000 khách")
    create.add_argument("--scenario", choices=SCENARIOS, default="combined", help="Mặc định combined")
    create.add_argument("--budget-pct", type=int, help="Tỷ lệ 0–100 thay thế tỷ lệ quỹ của kịch bản")
    create.add_argument("--capacity-pct", type=int, default=100, help="Tỷ lệ 0–100 từng kênh gốc")
    create.add_argument("--seconds", type=int, default=5, help="Mốc mềm 0–30 cho bước tìm sau kiểm giá")
    create.add_argument("--out", type=Path, required=True, help="Thư mục mới, không ghi đè")
    inspect = modes.add_parser("verify", help="Kiểm số nguyên từ hồ sơ đã tạo")
    inspect.add_argument("--input", type=Path, required=True, help="Tệp result.json")
    inspect.add_argument("--bundle", action="store_true", help="Đối chiếu cả report.md và summary.json")
    inspect.add_argument("--rebuild", action="store_true", help="Sinh lại đề, lịch trước biến động, v0 và v3")
    for action in (create, inspect):
        action.add_argument("--json", action="store_true", help="In tóm tắt JSON thay báo cáo")
    return app


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if argv is None and (args.cmd == "run" or args.rebuild):
            try:
                import psutil
            except ImportError as exc:
                raise Unavailable("Cần chạy trong môi trường dự án khi sinh đề.") from exc
            try:
                process = psutil.Process()
                if hasattr(process, "cpu_affinity"):
                    process.cpu_affinity([process.cpu_affinity()[-1]])
            except (psutil.Error, OSError, ValueError, NotImplementedError) as exc:
                raise Unavailable("Không thể giới hạn bộ xử lý cho lần chạy này.") from exc
        if args.cmd == "run":
            if args.out.exists():
                raise FileExistsError
            record = run(seed=args.seed, profile=args.profile, scenario=args.scenario,
                         budget_pct=args.budget_pct, capacity_pct=args.capacity_pct, seconds=args.seconds)
            summary = verify(record)
            _save(args.out, record, summary)
            need(encode(_read(args.out / "result.json")) == encode(record))
            _bundle(args.out / "result.json", summary)
        else:
            summary = verify(_read(args.input), rebuild=args.rebuild)
            if args.bundle:
                _bundle(args.input, summary)
        print(encode(summary).decode("utf-8") if args.json else markdown(summary))
        return summary["exit_code"]
    except BadConfig as exc:
        error, code = str(exc), 2
    except InvalidReport as exc:
        error, code = str(exc), 4
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        error, code = "Tệp đầu vào không hợp lệ hoặc bị hỏng.", 4
    except Unavailable as exc:
        error, code = str(exc), 5
    except FileExistsError:
        error, code = "Thư mục xuất đã tồn tại. Hãy chọn một tên mới.", 6
    except OSError:
        error, code = "Không thể đọc hoặc ghi đủ tệp.", 6
    print(f"Lỗi {code}. {error}", file=sys.stderr)
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
