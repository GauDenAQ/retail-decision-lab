"""Recompute all results against the archived public evidence."""
import hashlib
import json
from pathlib import Path

from quality.acceptance.records import NOTICE, PROJECTS, ROOT, canonical, fields, lf, match
from quality.acceptance.verify import verify

from .selection import counts, project, require


HERE = Path(__file__).resolve().parent
LIMITS = ("Phân tích lại các điểm đã công bố. Các phần chia chồng lặp. "
          "Không có dữ liệu xác nhận mới, khoảng tin cậy hay kết luận nhân quả.")


def build():
    # This gate also checks the source versions, input locks, decisions' hashes,
    # statuses, original KPI values, held seed order, unit and all sixteen rows.
    source = verify(ROOT)
    fields(source, "Hồ sơ", state="CONSISTENT", scope="public-only", reviews=16,
           paired_runs=100, decisions_hashed_in_reports=335, notice=NOTICE)
    match(list(source["projects"]), list(PROJECTS), "Thiếu bài hoặc sai thứ tự")
    projects, details = {}, {}
    for pid, q in source["projects"].items():
        expected = 10 if pid < "P05" else 5
        fields(q, pid, project=pid, pairs=expected, profile="standard")
        require(len(q["runs"]) == expected, pid + " · số lượt")
        data, splits = project(q["runs"], extended=pid >= "P13")
        fields(data, pid + " · đối chứng cố định", fixed=q["comparator_fixed"],
               fixed_delta=q["delta_vs_fixed"]["mean"])
        details[pid] = dict(schema="comparator-splits/1", notice=NOTICE, limits=LIMITS,
                            project=pid, unit=q["unit"], fixed=data["fixed"], splits=splits)
        projects[pid] = dict(title=q["title"], unit=q["unit"], evidence=q["evidence"],
                             splits_sha256=hashlib.sha256(canonical(details[pid]).encode()).hexdigest(),
                             **data)

    values = list(projects.values())
    number_of_pairs = sum(len(d["seeds"]) for d in values)
    control_count = sum(len(d["priority"]) * len(d["seeds"]) for d in values)
    scope = dict(projects=len(values), pairs=number_of_pairs, unique_seeds=len(set().union(
                     *(d["seeds"] for d in values))),
                 control_columns=sum(len(d["priority"]) for d in values),
                 control_scores=control_count, scores=number_of_pairs + control_count,
                 loo=sum(d["loo"]["splits"] for d in values),
                 near_half=sum(d["half"]["splits"] + d.get("half_plus", {}).get("splits", 0)
                               for d in values))
    fields(scope, "Kích thước", projects=16, pairs=100, unique_seeds=10, control_columns=37,
           control_scores=235, scores=335, loo=100, near_half=1248)
    # For even n, ceil(n/2) and floor(n/2) refer to the SAME directed splits.
    by_rule = {"fixed": counts(d["fixed_delta"] for d in values),
               "loo": counts(d["loo"]["delta"] for d in values),
               "half_floor": counts(d["half"]["delta"] for d in values),
               "half_ceil": counts(d.get("half_plus", d["half"])["delta"] for d in values)}
    match(by_rule["fixed"], source["counts"]["delta_vs_fixed"], "Dấu đối chứng cố định")
    result = dict(schema="comparator-selection/1", notice=NOTICE, limits=LIMITS, scope=scope,
                  by_rule=by_rule, projects=projects)
    return result, details


def pretty(data):
    return json.dumps(data, indent=2, allow_nan=False, ensure_ascii=False) + "\n"


def num(x):
    return (f"{x:+,.4f}".rstrip("0").rstrip(".").translate(str.maketrans(",.-", ".,−"))
            if x else "0")


def table(report):
    lines = ["| Bài | Đơn vị | Đối chứng cả mẫu | Δ cố định | Δ giữ lại 1 | Δ chọn ⌊n/2⌋ | Δ chọn ⌈n/2⌉ |",
             "|---|---|---|---:|---:|---:|---:|"]

    def cell(spec):
        return num(spec["delta"]) + (f" ({spec['switches']}/{spec['splits']})"
                                     if spec["switches"] else "")

    for pid, q in report["projects"].items():
        columns = [pid, q["unit"], q["fixed"], num(q["fixed_delta"]), cell(q["loo"]),
                   cell(q["half"]), cell(q["half_plus"]) if "half_plus" in q else "—"]
        lines.append("| " + " | ".join(columns) + " |")
    return "\n".join(lines)


def check(result):
    require(lf(HERE / "selection.json") == pretty(result).encode(), "selection.json khác phép tính")
    text = lf(HERE / "README.md").decode()
    begin, end = "<!-- table:begin -->", "<!-- table:end -->"
    require(NOTICE in text and text.count(begin) == text.count(end) == 1 and
            f"{begin}\n{table(result)}\n{end}" in text, "README.md thiếu cảnh báo hoặc sai bảng")
