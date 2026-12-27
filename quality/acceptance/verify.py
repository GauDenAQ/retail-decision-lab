"""Offline, read-only, fail-closed verification of the two published cohorts."""

from pathlib import Path

from . import appendix, publication, raw_runs, scores
from .records import (NOTICE, ROOT, CORE, EXT, PROJECTS, fields, fields_model,
                      match, need, read, verify_review)

DEFINITIONS = {
    "delta_vs_baseline": {
        "rule": "Điểm solve trừ baseline của cùng lượt. Lấy bình quân các hiệu cho từng bài.",
        "sources": ["src/retail_lab/engine.py::execute", "src/retail_lab/report.py::latest",
                    "extensions/runner.py::execute", "runs/summary.csv::delta_baseline"]},
    "delta_vs_fixed": {
        "rule": "Trừ cùng một đối chứng có trung bình cao nhất cả mẫu, chọn sau khi chấm.",
        "sources": ["tools/release.py::summarize_project", "tools/extended_release.py::main",
                    "runs/summary.csv::delta", "reports/extended/summary.csv::delta"]},
    "delta_vs_best_each": {
        "rule": "Trừ đối chứng tốt nhất riêng từng lượt sau khi chấm. Bình quân này được tính thêm.",
        "sources": ["docs/app.js::alternative", "docs/catalog.json::comparison",
                    "quality/acceptance/scores.py::contrasts"]},
}


def historical_checks(root, info):
    # Check the recorded claims, not the existence of a second external witness.
    data = read(root / "reports/reproduction.json")
    fields(data, "reports/reproduction.json", disclaimer=NOTICE, scenarios=100, decisions=335,
           max_absolute_difference=0, differences=[])
    match([item["project"] for item in data["projects"]], list(PROJECTS), "Danh mục tái lập")
    total = 0
    for d in data["projects"]:
        p = d["project"]
        item = info[p]
        count = item["pairs"] * len(item["mean_scores"])
        fields(d, p, scenarios=item["pairs"], decisions=count, original=item["original"],
               code_hash=item["version"])
        scores.run_id(d["repeated"], p)
        need(d["original"] != d["repeated"], f"{p} · tái dùng cùng mã lượt")
        total += count
    match(total, data["decisions"], "Tổng số dấu quyết định")
    recon = read(root / "reports/reconciliation.json")
    fields(recon, "reports/reconciliation.json", notice=NOTICE)
    expected = {(p, row["seed"], key): value for p in ("P01", "P03", "P07")
                for row in info[p]["runs"] for key, value in row["scores"].items()}
    n = len(expected)
    for x in recon["checks"]:
        key = x["project"], x["seed"], x["policy"]
        need(key in expected, f"Bộ đối soát · {key}")
        fields(x, f"Đối soát · {key}", reported=expected.pop(key),
               error=abs(x["reported"] - x["recomputed"]))
        need(x["error"] < 1e-7, f"Đối soát chênh · {key}")
    need(not expected and n == 85, "Thiếu dòng đối soát")
    return n, total


def verify(root=ROOT, runs=None):
    root = Path(root).resolve(strict=True)
    tables = publication.tables(root)
    plan = read(root / "configs/evaluation.json")
    fields(plan, "Cấu hình", version=1, core=10, ordinary=5)
    seeds = plan["holdout_seeds"]
    need(len(seeds) == len(set(seeds)) == 10 and all(type(v) is int for v in seeds)
         and set(seeds).isdisjoint(plan["seeds"]), "Lịch hạt lặp hoặc dùng cả khi phát triển")
    public = read(root / "reports/evaluation.json")
    fields(public, "reports/evaluation.json", state="VERIFIED", notice=NOTICE, plan=plan)
    match(list(public["projects"]), list(CORE), "Danh mục 12 bài")
    match(list(public["freeze"]), list(CORE), "Danh mục phiên bản")
    supporting = appendix.verify(root, public["freeze"])
    acceptance = read(root / "reports/acceptance.json")
    fields(acceptance, "reports/acceptance.json", state="VERIFIED", notice=NOTICE, freeze=public["freeze"])
    need(len(acceptance["commands"]) == 15, "Danh mục lệnh nghiệm thu")
    for command in acceptance["commands"]:
        fields(command, "Lệnh nghiệm thu đã lưu", exit=0)
    catalog = read(root / "docs/catalog.json")
    fields(catalog, "docs/catalog.json", disclaimer=NOTICE)
    match(list(catalog["comparison"]), list(PROJECTS), "Danh mục so sánh trên web")
    match([item["pid"] for item in catalog["projects"]], list(CORE), "Danh mục minh họa")
    rows, info, local = [], {}, 0
    for p in PROJECTS:
        model = fields_model(root, p)
        review = verify_review(root, p)
        if p in CORE:
            match(public["freeze"][p], review["version"], p + " · mã không còn khớp")
            group = public["projects"][p]
        else:
            group = read(root / f"reports/extended/{p}.json")
        row, record = scores.study(model, review, plan, group, catalog["comparison"][p])
        publication.compare_row(row, tables)
        if p in CORE:
            source = catalog["projects"][CORE.index(p)]
            record["demo"] = publication.demo(root, model, review["version"], source)
        info[p] = record
        rows.append(row)
    publication.documents(root, rows, sum(info[p]["checks"] for p in EXT))
    reconciliation, decisions = historical_checks(root, info)
    pins = publication.lock(root)
    if runs is not None:
        # Only consult local paths once all canonical evidence and versions match.
        for p in PROJECTS:
            item = info[p]
            group = public["projects"][p] if p in CORE else read(root / item["evidence"])
            local += raw_runs.check(Path(runs), fields_model(root, p), item["version"], plan, group)
        match(local, decisions, "Số quyết định đối chiếu tại chỗ")
    counts = {k: publication.tally([record[k]["mean"] for record in info.values()])
              for k in DEFINITIONS}
    return dict(schema="acceptance-check/1", notice=NOTICE, state="CONSISTENT",
                scope="public-and-local" if runs is not None else "public-only",
                projects=info, counts=counts, paired_runs=sum(x["pairs"] for x in info.values()),
                decisions_hashed_in_reports=decisions, decision_files_checked=local,
                reviews=len(info), reviewer_checks=sum(x["checks"] for x in info.values()),
                attachments=sum(x["attachments"] for x in info.values()), publication_hashes=pins,
                supporting=supporting,
                historical_reconciliation_rows=reconciliation, definitions=DEFINITIONS,
                limits="Đối chiếu hồ sơ nội bộ. Không giải lại, không chấm lại từng khách, không xác nhận bên ngoài.")
