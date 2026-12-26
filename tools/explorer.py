"""Add comparison and trade-off data to the static and loopback catalog."""

from pathlib import Path
import csv, statistics, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, IDS, read, write, code_hash

STUDIES = {
    "P01": (
        250,
        "solve_s",
        "kpi",
        "variables",
        "biến",
        {
            "milp": "Giải nguyên",
            "top1": "Giữ 1 lựa chọn",
            "top3": "Giữ 3 lựa chọn",
            "dual": "Đối ngẫu",
            "unpriced": "Không định giá",
        },
    ),
    "P02": (
        250,
        "solve_ms",
        "actual",
        "examined",
        "phương án đã xét",
        {
            "fixed": "Cố định",
            "isolated": "Tách gói",
            "coordinate": "Từng bậc",
            "joint": "Duyệt có lưu",
            "uncached": "Duyệt trực tiếp",
        },
    ),
    "P03": (
        1000,
        "time_s",
        "kpi",
        "reserved_k",
        "nghìn đồng dự phòng",
        {"tight": "Quỹ hẹp", "default": "Quỹ chuẩn", "wide": "Quỹ rộng"},
    ),
    "P04": (
        250,
        "seconds",
        "kpi",
        "reviews",
        "lượt rà soát",
        {
            "tight_capital": "Ít vốn",
            "full": "Đủ tính năng",
            "ample_capital": "Nhiều vốn",
            "no_reviews": "Bỏ rà soát",
            "lp": "Nới lỏng",
        },
    ),
}


def sensitivity(pid):
    n, time, kpi, cost, label, variants = STUDIES[pid]
    with (ROOT / f"projects/{pid}/study.csv").open(encoding="utf-8-sig") as src:
        data = list(csv.DictReader(src))
    seeds = sorted({int(r["seed"]) for r in data})
    rows = []
    for key, name in variants.items():
        group = [r for r in data if list(r.values())[1] == key]
        if sorted(int(r["seed"]) for r in group) != seeds:
            raise ValueError("Unpaired development comparison")

        def avg(col):
            return statistics.fmean(float(r[col]) for r in group)

        rows.append(
            dict(
                name=name,
                value=avg(kpi),
                ms=avg(time) * (1 if time.endswith("_ms") else 1000),
                cost=avg(cost),
            )
        )
    return dict(rows=rows, n=n, seeds=seeds, unit=label)


def build():
    result = {}
    test = read(ROOT / "reports/evaluation.json")
    for p in IDS:
        group = test["projects"][p]
        if group["code_hash"] != code_hash(p):
            raise ValueError(p)
        result[p] = dict(
            pid=p,
            title=group["title"],
            n=group["n"],
            unit=group["unit"],
            kpi=group["kpi"],
            mean=group["mean"],
            paired=group["paired"],
            seeds=group["seeds"],
            scores=[r["scores"] for r in group["runs"]],
            study=sensitivity(p) if p in STUDIES else None,
        )
    files = sorted((ROOT / "reports/extended").glob("P1[3-6].json"))
    if len(files) == 4:
        from extensions.runner import version

        for f in files:
            d = read(f)
            p = f.stem
            if d["code_hash"] != version(p):
                raise ValueError(p)
            r = d["runs"][0]
            scores = [{k: v["kpi"] for k, v in item["methods"].items()} for item in d["runs"]]
            result[p] = dict(
                pid=p,
                title=r["title"],
                n=r["meta"]["n"],
                unit=r["unit"],
                kpi=r["kpi"],
                mean={k: statistics.fmean(t[k] for t in scores) for k in scores[0]},
                paired=d["paired"],
                seeds=d["seeds"],
                scores=scores,
            )
    return result


def main():
    path = ROOT / "docs/catalog.json"
    doc = read(path)
    doc["comparison"] = build()
    write(path, doc)
    print(len(doc["comparison"]), "studies")


if __name__ == "__main__":
    main()
