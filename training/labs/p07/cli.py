"""P07 offline exercise. Only the solve command imports the sample answer."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import sys

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
VERSION = "P07-lab-v1"
LIMIT = 2**31 - 1
MAX_BYTES = 65536


def seed_number(text: str) -> int:
    if not re.fullmatch(r"[0-9]{1,10}", text) or int(text) > LIMIT:
        raise ValueError("Seed phải là số nguyên từ 0 đến 2147483647.")
    return int(text)


def make_case(seed: int) -> dict:
    if type(seed) is not int or not 0 <= seed <= LIMIT:
        raise ValueError("Seed phải là số nguyên từ 0 đến 2147483647.")
    rng = random.Random(seed)
    staff = [
        {"id": 0, "skills": ["A", "B"], "windows": [[0, 30], [40, 90]]},
        {"id": 1, "skills": ["A"], "windows": [[0, 50], [60, 90]]},
    ]
    # Each row is feasible on its own. A shared region is implicit.
    templates = [
        ("B", 0, 40, rng.choice([20, 30])), ("B", 20, 70, rng.choice([20, 30])),
        ("B", 50, 90, 30), ("A", 0, 40, 30), ("A", 10, 50, 20),
        ("A", 40, 90, rng.choice([20, 30])), ("A", 30, 80, 20),
        ("A", 0, 90, rng.choice([20, 30])),
    ]
    rng.shuffle(templates)
    jobs = []
    for i, (skill, release, due, minutes) in enumerate(templates):
        previous = rng.choice([0, 1, None]) if skill == "A" else None
        jobs.append(dict(id=i, skill=skill, release=release, due=due, minutes=minutes,
                         value=rng.randrange(60, 151, 5), previous=previous,
                         switch=rng.choice([15, 25, 35]) if previous is not None else 0))
    body = dict(version=VERSION, seed=seed, staff=staff, jobs=jobs, disclaimer=NOTICE,
                time_unit="phút từ đầu ca", value_unit="nghìn đồng",
                objective="Tối đa tổng giá trị sau phí đổi người. Hồ sơ chờ có giá trị 0.",
                rules=[
                    "Mỗi mã đúng một lần trong rows hoặc queue. Mỗi dòng rows có id, staff, start nguyên.",
                    "Đúng kỹ năng, bắt đầu từ release, kết thúc không sau due, trọn một khoảng windows.",
                    "Không trùng giờ cùng người. Chỉ trừ switch nếu previous khác null và khác staff.",
                    "Điểm bằng phần nguyên của 100 lần tỷ lệ giá trị đạt được so với tối ưu.",
                    "Đạt khi ít nhất 80 điểm và không vi phạm. Giữ nguyên case_id trong bài nộp.",
                ])
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {**body, "case_id": hashlib.sha256(raw.encode("utf8")).hexdigest()}


def validate_case(data: object) -> dict:
    if type(data) is not dict or "seed" not in data:
        raise ValueError("Thiếu đề hoặc seed.")
    expected = make_case(data["seed"])
    # Canonical comparison rejects true in place of 1, surplus fields and altered IDs.
    if json.dumps(data, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True):
        raise ValueError("Đề bị thay đổi hoặc sai phiên bản. Hãy tạo lại từ seed ban đầu.")
    return expected


def optimal_value(case: dict) -> int:
    """Earliest feasible completion for every subset per worker, then disjoint union."""
    jobs = case["jobs"]
    count = 1 << len(jobs)
    choices = []
    for person in case["staff"]:
        end = [None] * count
        end[0] = 0
        net = [0] * count
        for mask in range(count):
            if end[mask] is None:
                continue
            for i, job in enumerate(jobs):
                if mask & (1 << i) or job["skill"] not in person["skills"]:
                    continue
                extended = mask | (1 << i)
                for a, b in person["windows"]:
                    finish = max(end[mask], job["release"], a) + job["minutes"]
                    if finish <= min(b, job["due"]):
                        if end[extended] is None or finish < end[extended]:
                            end[extended] = finish
                            fee = job["switch"] if job["previous"] not in (None, person["id"]) else 0
                            net[extended] = net[mask] + job["value"] - fee
                        break
        choices.append([(m, net[m]) for m in range(count) if end[m] is not None])
    first, second = choices
    return max(a + b for i, a in first for j, b in second if not i & j)


def failure(*errors: str) -> dict:
    return dict(disclaimer=NOTICE, score=0, passed=False, feedback=list(errors))


def grade(case: dict, submission: object) -> dict:
    case = validate_case(case)
    if type(submission) is not dict or set(submission) != {"case_id", "rows", "queue"}:
        return failure("Bài nộp phải có đúng ba trường case_id, rows, queue.")
    if submission["case_id"] != case["case_id"]:
        return failure("Mã đề không khớp. Hãy dùng submission.json của đúng đề.")
    rows, queue = submission["rows"], submission["queue"]
    jobs, staff = case["jobs"], case["staff"]
    if type(rows) is not list or type(queue) is not list:
        return failure("rows và queue phải là hai danh sách.")
    if max(len(rows), len(queue)) > len(jobs):
        return failure("Danh sách dài hơn số hồ sơ của đề.")
    seen, errors = set(), []
    calendars = [[] for _ in staff]
    gross = fees = 0

    def register(i, where):
        if type(i) is not int or not 0 <= i < len(jobs):
            errors.append(f"{where} có mã hồ sơ ngoài đề hoặc sai kiểu.")
            return False
        if i in seen:
            errors.append(f"Hồ sơ {i} bị lặp hoặc vừa giao vừa chờ.")
            return False
        seen.add(i)
        return True

    for pos, row in enumerate(rows):
        if type(row) is not dict or set(row) != {"id", "staff", "start"}:
            errors.append(f"rows[{pos}] cần đúng id, staff và start.")
            continue
        i, j, start = row["id"], row["staff"], row["start"]
        if not register(i, f"rows[{pos}]"):
            continue
        if type(j) is not int or not 0 <= j < len(staff):
            errors.append(f"Hồ sơ {i} có mã chuyên viên không hợp lệ.")
            continue
        if type(start) is not int:
            errors.append(f"Hồ sơ {i} cần phút bắt đầu nguyên.")
            continue
        q, worker = jobs[i], staff[j]
        finish = start + q["minutes"]
        if q["skill"] not in worker["skills"]:
            errors.append(f"Hồ sơ {i} cần kỹ năng {q['skill']}, chuyên viên {j} không có.")
        if start < q["release"]:
            errors.append(f"Hồ sơ {i} chưa sẵn sàng trước phút {q['release']}.")
        if finish > q["due"]:
            errors.append(f"Hồ sơ {i} hoàn tất sau hạn phút {q['due']}.")
        if not any(a <= start and finish <= b for a, b in worker["windows"]):
            errors.append(f"Hồ sơ {i} vướng giờ nghỉ hoặc ngoài ca của chuyên viên {j}.")
        calendars[j].append((start, finish, i))
        gross += q["value"]
        if q["previous"] is not None and q["previous"] != j:
            fees += q["switch"]
    for j, tasks in enumerate(calendars):
        tasks.sort()
        for left, right in zip(tasks, tasks[1:]):
            if left[1] > right[0]:
                errors.append(f"Chuyên viên {j} bị trùng giờ ở hồ sơ {left[2]} và {right[2]}.")
    for pos, i in enumerate(queue):
        register(i, f"queue[{pos}]")
    missing = sorted(set(range(len(jobs))) - seen)
    if missing:
        errors.append(f"Thiếu hồ sơ {missing}. Giao việc hoặc đưa vào queue.")
    if errors:
        return failure(*errors)
    value = gross - fees
    best = optimal_value(case)
    score = 100 * value // best
    if score == 100:
        message = "Lịch hợp lệ và đạt giá trị tối ưu."
    elif score >= 80:
        hint = ("So sánh phí đổi người với giá trị của hồ sơ được thêm."
                if fees else "Thử đổi thứ tự hoặc thay hồ sơ trong cùng khoảng làm việc.")
        message = "Lịch hợp lệ và đạt yêu cầu. " + hint
    else:
        message = "Lịch hợp lệ nhưng dưới 80 điểm. Xem lại việc chỉ người đa kỹ năng làm được."
    return dict(disclaimer=NOTICE, score=score, passed=score >= 80, feedback=[message],
                gross=gross, fees=fees, net=value, optimum=best, unit=case["value_unit"],
                assigned=len(rows), waiting=len(queue))


def unique_keys(pairs: list) -> dict:
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("JSON có khóa lặp.")
        result[k] = v
    return result


def no_float(_):
    raise ValueError("Chỉ chấp nhận số nguyên trong JSON.")


def read_json(path: Path):
    if not path.is_file():
        raise ValueError("Không tìm thấy tệp JSON thông thường.")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Tệp JSON vượt 64 KiB.")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                          parse_constant=no_float, parse_float=no_float)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("JSON sai cú pháp, quá sâu hoặc không phải UTF-8.") from exc


def write_new(path: Path, payload: dict):
    text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(text)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Sai tham số. Xem hướng dẫn bằng --help.")


def reject_duplicate_flags(argv: list[str]) -> None:
    """Check before argparse can replace a value or exit early on --help."""
    seen = set()
    for token in argv:
        if re.fullmatch(r"-h{2,}", token):
            raise ValueError("Tham số --help bị lặp.")
        flag = "--help" if token == "-h" else token.partition("=")[0]
        if not flag.startswith("--"):
            continue
        if flag in seen:
            raise ValueError("Tham số bị lặp. Mỗi tùy chọn chỉ được dùng một lần.")
        seen.add(flag)


def execute(argv=None) -> tuple[dict, int]:
    argv = list(sys.argv[1:] if argv is None else argv)
    reject_duplicate_flags(argv)
    parser = Parser(description="Bài thực hành xếp lịch P07. " + NOTICE, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("new", "grade", "solve"):
        sub = commands.add_parser(action, description=NOTICE, allow_abbrev=False)
        if action == "new":
            sub.add_argument("--seed", required=True)
        else:
            sub.add_argument("--case", type=Path, required=True)
        sub.add_argument("--submission" if action == "grade" else "--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.action == "new":
        case = make_case(seed_number(args.seed))
        paths = [args.out / name for name in ("case.json", "submission.json")]
        if any(p.exists() or p.is_symlink() for p in paths):
            raise FileExistsError
        write_new(paths[0], case)
        write_new(paths[1], dict(case_id=case["case_id"], rows=[], queue=[]))
        return dict(disclaimer=NOTICE, status="new", seed=case["seed"], case_id=case["case_id"],
                    files=["case.json", "submission.json"], feedback=["Mẫu trống. Hãy điền rows và queue."]), 0
    case = validate_case(read_json(args.case))
    if args.action == "grade":
        result = grade(case, read_json(args.submission))
        return result, 0 if result["passed"] else 1
    from .answers.sample import solve
    answer = solve(case)
    result = grade(case, answer)
    if result["score"] != 100:
        raise ValueError("Lời giải mẫu không khớp chuẩn độc lập. Chưa ghi tệp.")
    write_new(args.out, answer)
    return dict(disclaimer=NOTICE, status="solved", score=100, net=result["net"],
                unit=result["unit"], feedback=["Đã ghi lời giải mẫu."]), 0


def main(argv=None) -> int:
    try:
        payload, code = execute(argv)
    except FileExistsError:
        payload, code = failure("Tệp đích đã tồn tại. Hãy chọn nơi xuất mới."), 1
    except (OSError, RecursionError):
        payload, code = failure("Không đọc hoặc tạo được tệp. Kiểm tra đường dẫn và quyền truy cập."), 1
    except ValueError as exc:
        payload, code = failure(str(exc)), 1
    print(json.dumps(payload, ensure_ascii=False, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
