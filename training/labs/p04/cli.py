"""Offline P04 training exercise. Only plain JSON crosses the submission boundary."""
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from typing import NamedTuple

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
VERSION = "RDL-30.P04.v1"
MAX_SEED = 2**31 - 1
MAX_BYTES = 128 * 1024
REGIONS = ("A", "B", "C")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def make_case(seed: int) -> dict:
    require(type(seed) is int and 0 <= seed <= MAX_SEED, "Seed phải là số nguyên từ 0 đến 2147483647.")

    def draw(i, tag, count):
        # Stable synthetic features across Python versions. No hidden case file.
        key = f"{VERSION}/{seed}/{i}/{tag}".encode("ascii")
        return int.from_bytes(sha256(key).digest()[:4], "big") % count

    profiles = []
    for i in range(10):
        old = 1000 * (10 + draw(i, "limit", 16))
        room = old // 2 if i < 7 else (old // 5 if i == 7 else 0)
        profiles.append(dict(id=f"H{i+1:02}", region=REGIONS[i % 3], eligible=i != 9,
                             old_k=old, room_k=room, use_bp=4200 + 100*draw(i, "u", 39),
                             draw_bp=3500 + 100*draw(i, "q", 33),
                             pd_bp=80 + 10*draw(i, "risk", 48),
                             info_k=10 + draw(i, "review", 33)))
    case = dict(version=VERSION, disclaimer=NOTICE, seed=seed, unit="nghìn đồng / 12 tháng",
                limits=dict(capital_k=1800, region_k=780, loss_k=165, reviews=2),
                terms=dict(conversion_bp=3100, capital_bp=1200, lgd_bp=4800,
                           margin_bp=830, equity_bp=1000, processing_k=9, review_k=12,
                           low_bp=2000, high_bp=5000, high_pd_add_bp=100),
                profiles=profiles)
    return {**case, "case_sha256": sha256(canonical(case)).hexdigest()}


def checked_case(obj):
    require(type(obj) is dict and "seed" in obj, "Đề thiếu seed hoặc không phải đối tượng JSON.")
    expected = make_case(obj["seed"])
    require(canonical(obj) == canonical(expected),
            "Đề lạ hoặc đã bị sửa. Dùng nguyên case.json do lệnh new tạo.")
    return expected


def submission(case, actions=None):
    return dict(disclaimer=NOTICE, case_sha256=case["case_sha256"],
                decisions=[dict(id=p["id"], action=None if actions is None else actions[p["id"]])
                           for p in case["profiles"]])


class Flow(NamedTuple):
    capital: int
    loss: int
    reviews: int
    value: int


def rounded(num, den=10000):
    """Nearest thousand VND, ties upward, nonnegative inputs only."""
    return (num + den//2)//den


def menu(p, t):
    """Rebuild each permissible action from raw inputs, never from submitted amounts."""
    options = {"keep": Flow(0, 0, 0, 0)}
    if not p["eligible"]:
        return options
    options["review"] = Flow(0, 0, 1, p["info_k"] - t["review_k"])
    for name in ("low", "high"):
        delta = p["old_k"] * t[name+"_bp"] // 10000
        if delta <= 0 or delta > p["room_k"]:
            continue
        pd = p["pd_bp"] + (t["high_pd_add_bp"] if name == "high" else 0)
        drawn = rounded(delta * p["use_bp"] * p["draw_bp"], 10000**2)
        ead = drawn + rounded((delta-drawn) * t["conversion_bp"])
        cap = rounded(ead * t["capital_bp"])
        el = rounded(ead * pd * t["lgd_bp"], 10000**2)
        net = (rounded(drawn*t["margin_bp"]) - rounded(cap*t["equity_bp"])
               - t["processing_k"] - el)
        options[name] = Flow(cap, el, 0, net)
    return options


def optimum(case):
    """Grading oracle. Enumerate within each region, then join by shared resources."""
    lim = case["limits"]
    blocks = []
    for region in REGIONS:
        options = [menu(p, case["terms"]).values() for p in case["profiles"]
                   if p["region"] == region]
        table = {}
        for combination in product(*options):
            k, el, reviews, net = map(sum, zip(*combination)) if combination else (0, 0, 0, 0)
            if k <= lim["region_k"] and el <= lim["loss_k"] and reviews <= lim["reviews"]:
                key = k, el, reviews
                table[key] = max(table.get(key, net), net)
        blocks.append([Flow(*key, value) for key, value in table.items()])
    best = 0
    for a, b, c in product(*blocks):
        if (a.capital+b.capital+c.capital <= lim["capital_k"]
                and a.loss+b.loss+c.loss <= lim["loss_k"]
                and a.reviews+b.reviews+c.reviews <= lim["reviews"]):
            best = max(best, a.value+b.value+c.value)
    return best


def result(points, feedback, **extra):
    return dict(disclaimer=NOTICE, score=points, passed=points >= 80, feedback=feedback, **extra)


def _grade(case, answer):
    case = checked_case(case)
    require(type(answer) is dict and set(answer) == {"case_sha256", "disclaimer", "decisions"},
            "Bài nộp chỉ gồm case_sha256, disclaimer và decisions.")
    require(answer["case_sha256"] == case["case_sha256"] and answer["disclaimer"] == NOTICE,
            "Sai mã đề hoặc thiếu dòng cảnh báo mô phỏng.")
    rows = answer["decisions"]
    people = {p["id"]: p for p in case["profiles"]}
    require(type(rows) is list and len(rows) == len(people), "Cần đúng một dòng cho mỗi hồ sơ.")
    seen = set()
    capital = loss = reviews = value = 0
    regional = dict.fromkeys(REGIONS, 0)
    for row in rows:
        require(type(row) is dict and set(row) == {"id", "action"},
                "Mỗi dòng chỉ được có id và action. Không nộp tiền hoặc điểm.")
        ident, action = row["id"], row["action"]
        require(type(ident) is str and ident in people, "Mã hồ sơ lạ hoặc sai kiểu.")
        require(ident not in seen, f"{ident} bị chọn nhiều lần.")
        seen.add(ident)
        p = people[ident]
        options = menu(p, case["terms"])
        require(type(action) is str and action in options,
                f"{ident} chưa chọn hoặc sai hành động. Có thể chọn " + ", ".join(options) + ".")
        flow = options[action]
        capital += flow.capital
        loss += flow.loss
        regional[p["region"]] += flow.capital
        reviews += flow.reviews
        value += flow.value
    lim = case["limits"]
    errors = []
    for label, used, allowed in [
        ("Vốn tổng", capital, lim["capital_k"]), ("Tổn thất EL", loss, lim["loss_k"]),
        ("Lượt rà soát", reviews, lim["reviews"]),
        *((f"Vốn vùng {r}", regional[r], lim["region_k"]) for r in REGIONS)
    ]:
        if used > allowed:
            errors.append(f"{label} vượt trần ({used} > {allowed}).")
    totals = dict(capital_k=capital, region_k=regional, loss_k=loss, reviews=reviews, net_k=value)
    if errors:
        return result(0, " ".join(errors), totals=totals)
    target = optimum(case)
    points = (100 * max(0, value) // target if target else (100 if value == 0 else 0))
    require(0 <= points <= 100, "Sai lệch khi kiểm tra cận mục tiêu.")
    message = ("Đạt tối ưu." if points == 100 else "Đạt, còn có thể cải thiện." if points >= 80
               else "Khả thi nhưng dưới 80 điểm. Thử đổi bậc hoặc phân bổ lại vốn giữa các vùng.")
    return result(points, message, totals=totals, optimum_k=target)


def grade(case: dict, answer: dict) -> dict:
    try:
        return _grade(case, answer)
    except (ValueError, TypeError, RecursionError) as exc:
        return result(0, str(exc))


def _unique(items):
    out = dict(items)
    require(len(out) == len(items), "JSON có khóa trùng.")
    return out


def _reject_number(_):
    raise ValueError("Chỉ dùng số nguyên hữu hạn trong tệp JSON.")


def read_json(path):
    require(path.is_file(), "Không tìm thấy tệp dữ liệu thông thường.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES+1)
    require(len(raw) <= MAX_BYTES, "Tệp vượt giới hạn 128 KiB.")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                          parse_float=_reject_number, parse_constant=_reject_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("JSON sai cú pháp, quá sâu hoặc không phải UTF-8.") from exc


def write_new(path, obj):
    data = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    with path.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(data)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Đối số không hợp lệ. Xem --help để biết cú pháp.")


def unique_options(argv):
    """Reject ambiguous options before argparse can keep the last value or exit for help."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    seen = set()
    for token in tokens:
        if token == "-h":
            name = "--help"
        elif token.startswith("--"):
            name = token.partition("=")[0]
        else:
            require(not token.startswith("-h"), "Chỉ dùng -h hoặc --help một lần.")
            continue
        require(name not in seen, "Tham số bị lặp. Mỗi tùy chọn chỉ được dùng một lần.")
        seen.add(name)
    return tokens


def dispatch(argv):
    argv = unique_options(argv)
    parser = Parser(description=NOTICE, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("new", "grade", "solve"):
        child = sub.add_parser(cmd, description=NOTICE, allow_abbrev=False)
        if cmd == "new":
            child.add_argument("--seed", required=True)
        else:
            child.add_argument("--case", required=True, type=Path)
        if cmd == "grade":
            child.add_argument("--submission", required=True, type=Path)
        else:
            child.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "new":
        require(args.seed.isascii() and args.seed.isdecimal() and len(args.seed) <= 10,
                "Seed phải là số nguyên thập phân từ 0 đến 2147483647.")
        case = make_case(int(args.seed))
        paths = [args.out / name for name in ("case.json", "submission.json")]
        require(not args.out.is_symlink() and all(not p.exists() and not p.is_symlink() for p in paths),
                "Tệp đích đã tồn tại hoặc là liên kết. Chọn thư mục mới.")
        args.out.mkdir(parents=True, exist_ok=True)
        write_new(paths[0], case)
        write_new(paths[1], submission(case))
        return dict(disclaimer=NOTICE, seed=case["seed"], case_sha256=case["case_sha256"],
                    feedback="Đã tạo case.json và submission.json chưa giải. Điền từng action.")
    case = checked_case(read_json(args.case))
    if args.command == "grade":
        return grade(case, read_json(args.submission))
    from .answers.solution import solve
    actions = solve(case, menu)
    answer = submission(case, actions)
    require(grade(case, answer)["score"] == 100, "Lời giải mẫu chưa khớp bộ kiểm tra.")
    write_new(args.out, answer)
    return dict(disclaimer=NOTICE, case_sha256=case["case_sha256"],
                feedback="Đã lưu lời giải mẫu sau khi kiểm tra độc lập giá trị tối ưu.")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        report = dispatch(argv)
    except FileExistsError:
        report = result(0, "Tệp đích đã tồn tại. Không ghi đè.")
    except OSError:
        report = result(0, "Không thể đọc hoặc tạo tệp. Kiểm tra quyền và thư mục đích.")
    except (ValueError, RecursionError) as exc:
        report = result(0, str(exc))
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0 if report.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
