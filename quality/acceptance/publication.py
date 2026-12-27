"""Read the rendered comparison tables and UI snapshots, never run the publishing scripts."""

import ast
from collections import Counter

from .records import (NOTICE, CORE, EXT, PROJECTS, digest, fields, lf, match, need, read, table)
from .scores import TIE, measures

MAIN_COLUMNS = ("project problem business assumptions method n seeds pairs kpi unit baseline solve "
                "delta_baseline comparator comparator_mean delta delta_pct sd worst best lower upper "
                "wins ties losses violations wall_mean_s solver technical validation outcome version "
                "run review evidence notice")
OTHER_COLUMNS = ("project problem method business n seeds kpi unit baseline solve comparator "
                 "comparator_mean delta delta_pct sd worst lower upper wins ties losses wall_mean_s "
                 "violations solver technical validation outcome version run review evidence notice")


def _names(root, path, name):
    # Reporting labels live in the publishers. Never execute these write-capable modules.
    nodes = ast.walk(ast.parse(lf(root / path), filename=path))
    values = [node.value for node in nodes if isinstance(node, ast.Assign)
              and any(getattr(t, "id", "") == name for t in node.targets)]
    need(len(values) == 1, f"{path} · {name}")
    return ast.literal_eval(values[0])


def tables(root):
    studies = table(root / "runs/summary.csv", MAIN_COLUMNS, PROJECTS)
    appendix = table(root / "reports/extended/summary.csv", OTHER_COLUMNS, EXT)
    core = _names(root, "tools/release.py", "METHODOLOGY")
    extra = _names(root, "tools/extended_release.py", "names")
    need(len(core) == len(CORE) and len(extra) == len(EXT), "Thiếu tên phương pháp")
    names = dict(zip(PROJECTS, [*core, *(("D", name) for name in extra)]))
    return studies, appendix, names


def compare_row(row, tableset):
    main, other, names = tableset
    p = row["project"]
    row["business"], row["method"] = names[p]
    for source, data in (("runs", main), ("reports/extended", other)):
        if source != "runs" and p in CORE:
            continue
        for k, value in data[p].items():
            match(value, str(row[k]), f"{source}/summary.csv · {p} · {k}")


def _num(v, places=2):
    return f"{v:,.{places}f}".translate(str.maketrans(",.", ".,"))


def _row(rows, *cols):
    expected = "| " + " | ".join(str(c) for c in cols) + " |"
    need(rows[expected] == 1, f"Bảng báo cáo thiếu hoặc trùng · {cols[0]}")


def tally(values):
    return dict(higher=sum(v > TIE for v in values), tied=sum(abs(v) <= TIE for v in values),
                lower=sum(v < -TIE for v in values))


def documents(root, rows, passed):
    final = lf(root / "FINAL.md").decode("utf-8-sig")
    ext = lf(root / "reports/extended/README.md").decode("utf-8-sig")
    a, b = Counter(final.splitlines()), Counter(ext.splitlines())
    n = sum(r["pairs"] for r in rows)
    n1 = sum(r["pairs"] for r in rows if r["project"] in CORE)
    total = tally([r["delta"] for r in rows])
    core = tally([r["delta"] for r in rows if r["project"] in CORE])
    original = sum(r["delta_baseline"] > TIE for r in rows if r["project"] in CORE)
    need(NOTICE in final and NOTICE in ext and n == 100 and n1 == 80, "Phạm vi công bố")
    need(f"Trên {n} lượt đánh giá ghép cặp, {total['higher']} phương án có điểm trung bình cao hơn "
         f"đối chứng mạnh nhất của từng bài, {total['tied']} hòa và {total['lower']} thấp hơn." in final
         and f"{n1} cặp trên thế giới mô phỏng mới, 0 vi phạm" in final
         and f"**{original} bài** có điểm trung bình cao hơn quy tắc ban đầu." in final
         and f"**{core['higher']} cao hơn, {core['tied']} hòa và {core['lower']} thấp hơn**" in final
         and f"{passed} phép kiểm độc lập trong nhóm agent, {n - n1} lượt đánh giá, 0 vi phạm" in ext,
         "Tổng ở FINAL.md hoặc báo cáo mở rộng")
    for r in rows:
        p, unit = r["project"], r["unit"]
        fixed = r["comparator"] + " " + _num(r["comparator_mean"])
        wins = f"{r['wins']} / {r['ties']} / {r['losses']}"
        v, d, wall = _num(r["solve"]), _num(r["delta"]), _num(r["wall_mean_s"], 3)
        ci = f"{_num(r['lower'])} đến {_num(r['upper'])}"
        if p in CORE:
            _row(a, f"[{p}](projects/{p}/README.md) {r['problem']}",
                 f"{_num(r['n'], 0)} × {r['pairs']}", _num(r["baseline"]), fixed, v, d, wins, unit)
            pct = "—" if r["delta_pct"] == "" else _num(r["delta_pct"])
            _row(a, p, _num(r["sd"]), _num(r["worst"]), ci, pct, wall, 0, r["outcome"])
            _row(a, f"[{p}]({r['review']})", r["business"], r["method"], r["solver"],
                 r["technical"], r["validation"])
        else:
            _row(a, f"[{p}]({r['evidence']}) {r['problem']}", r["n"], fixed, v, d, unit,
                 wall, 0, r["outcome"])
            _row(b, f"[{p}](../../projects/{p}/README.md) {r['method']}", r["n"],
                 _num(r["baseline"]), fixed, v, d, wins, unit)
            _row(b, f"[{p}]({p}.json)", ci, wall, 0, r["technical"],
                 f"[{r['validation']}](reviews/{p}/review.json)", r["outcome"])


def demo(root, model, version, item):
    """The site's default examples are small/42, outside the acceptance panel."""
    p, methods = model["project"], model["methods"]
    fields(item, p, pid=p, title=model["title"])
    snaps = item["snapshots"]
    need(len(snaps) == (9 if p in CORE[:4] else 1), f"{p} · số mẫu trình diễn")
    defaults = []
    for i, snap in enumerate(snaps):
        name = f"evidence/{p}{i}.json"
        record = read(root / "docs" / name)
        result = snap["result"]
        fields(result, name, project=p, evidence=name, profile="small", seed=42, code_hash=version,
               n=model["small"], kpi=model["kpi"], title=model["title"], unit=model["unit"],
               disclaimer=NOTICE, violations=0)
        fields(record, name, **{k: v for k, v in result.items() if k != "evidence"})
        match(record["validator"], dict(violations=0, issues={k: [] for k in methods}), name)
        fields(record["manifest"], name, mode="snapshot", project=p, seed=42, exit_code=0,
               state="VERIFIED", code_hash=version, n=model["small"], profile="small",
               run_id=result["run"], wall_s=result["wall"], data_hash=result["data_hash"],
               methods=methods)
        fields(result["params"], name, **snap["params"])
        s = measures(name, result["methods"], methods, record["manifest"]["timing_s"])
        d = s["solve"] - s["baseline"]
        fields(result, name, delta=d, delta_pct=100 * d / s["baseline"] if s["baseline"] > 0 else None)
        need(type(snap["default"]) is bool, name)
        if snap["default"]:
            choice = max(methods[:-1], key=s.get)
            defaults.append(dict(profile="small", seed=42, n=model["small"], evidence="docs/" + name,
                                 delta_vs_baseline=d, comparator_best_each=choice,
                                 delta_vs_best_each=s["solve"] - s[choice]))
    need(len(defaults) == 1, f"{p} · cần đúng một mẫu mặc định")
    return defaults[0]


def lock(root):
    """Pins are independent of the directory under review. Text permits CRLF checkouts."""
    from pathlib import Path
    path = Path(__file__).with_name("snapshot.json")
    need(digest(lf(path)) == "d3f8ce0d63099dabffbf9636b937b030ed804e2f0d79f082fbfed5c2bf0e9737",
         "Danh mục dấu của công cụ đã đổi")
    reference = read(path)
    fields(reference, "Dấu đối chiếu", notice=NOTICE, schema="acceptance-snapshot/1")
    names = ["runs/summary.csv", "FINAL.md", "reports/extended/summary.csv",
             "reports/extended/README.md", "reports/evaluation.json", "reports/acceptance.json",
             "reports/reproduction.json", "reports/reconciliation.json", "docs/catalog.json"]
    names += [f"reports/extended/{p}.json" for p in EXT]
    names += [f"reports/{'extended/' if p in EXT else ''}reviews/{p}/review.json" for p in PROJECTS]
    names += [f"docs/evidence/{p}{i}.json" for p in CORE for i in range(9 if p in CORE[:4] else 1)]
    hashes = {k: digest(lf(root / k)) for k in names}
    match(list(reference["sha256_lf"]), names, "Danh mục dấu đối chiếu")
    for name in names:
        match(hashes[name], reference["sha256_lf"][name], name + " · khác bản lưu đã công bố")
    return len(names)
