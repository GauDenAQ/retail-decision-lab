"""Reconcile selected Markdown rows without regenerating release reports."""

from . import NOTICE, lf, require
from .cohorts import SIX, FIVE
from .office import required, vn, wins
from .scale import SPEC


def load(name):
    body = lf(name).decode("utf-8-sig")
    required(body, NOTICE)
    return body


def markdown(scale, studio, adaptive, dispatch, edits):
    final = load("FINAL.md")
    for tag in SPEC:
        row = scale[tag]
        numbers = [
            vn(row["n"]),
            str(row["blocks"]),
            vn(row["edges"]),
            vn(row["positive"]),
            vn(row["forecast_k"], 2),
            vn(row["score_k"], 2),
            vn(row["forecast_gap_pct"], 5),
            vn(row["seconds_recorded"], 3),
            vn(row["peak_mib_recorded"], 2),
        ]
        required(
            final,
            f"| [{tag}](reports/scale/{tag}.json) | " + " | ".join(numbers) + " |",
        )
    required(final, vn(scale["small_split_loss_pct"], 3) + "%")

    report = load("evidence/REPORT.md")
    rows = [
        s.split(" | ")
        for s in report.splitlines()
        if s.startswith("| Cơ sở | reference |")
    ]
    for name, row in zip(SIX, rows, strict=True):
        stats = studio["studies"][name]["base"]
        interval = " – ".join(legacy(v, 3) for v in stats["ci95"])
        require(
            row[4] == legacy(stats["mean"], 3)
            and row[5] == interval
            and row[-1] == wins(stats, " / ") + " |",
            "Studio Markdown " + name,
        )

    report = load("adaptive/REPORT.md")
    for name in FIVE:
        item = adaptive["studies"][name]
        stats = item["primary"]
        interval = " đến ".join(legacy(v, 2) for v in stats["ci95"])
        p = adaptive["studies"]["holm_p"][name]
        fields = [
            item["unit"],
            legacy(stats["mean"], 2),
            f"[{interval}]",
            "<0,0001" if p < 0.0001 else vn(p, 4),
            wins(stats, "/"),
            legacy(item["worst"]["mean"], 2),
        ]
        required(report, " | " + " | ".join(fields) + " |")

    report = load("dispatch/evidence/REPORT.md")
    primary = dispatch["primary"]
    required(
        report,
        vn(primary["mean"], 2, True) + " đồng",
        vn(dispatch["p"], 7),
        vn(dispatch["p10"], 2),
        vn(dispatch["median"], 2, True),
        vn(dispatch["initial_loss"], 2),
        vn(dispatch["fee_saved"], 2, True),
        vn(dispatch["break_even_pct"], 2) + "%",
        f"{dispatch['reversals']}/{dispatch['cases']}",
    )
    for item in dispatch["scenarios"].values():
        required(
            report,
            " | "
            + " | ".join(vn(item[k], 2, True) for k in ("forecast", "delta", "p10"))
            + " |",
        )

    errata = load("research/ERRATA.md")
    p11 = edits["P11"]
    required(
        errata,
        vn(p11["filtered_cells"]),
        vn(p11["old_gap"]["mean"], 2),
        vn(p11["new_gap"]["mean"], 2),
    )
    p06 = edits["P06"]
    for policy in p06.values():
        required(errata, vn(policy["worst3_loss_vnd"] / 1e6, 3))
    p12 = edits["P12"]
    required(errata, f"{p12['corrected']} trong {vn(p12['cells'])}")
    for key, row in p12["edge"].items():
        required(errata, vn(row["pct"], 3) + "% với " + key)
    required(errata, "20.270", "11.730", "6101", "(0, 3)", "Trong từng hạt", "850 dòng")

    root = load("README.md")
    desk = load("desk/README.md")
    for text in (root, desk):
        required(text, "3701", "60 mã", "chặn")
        require("60 khách rút" not in text, "consent terminology")
    required(desk, "52 mã", "8 mã", "16 việc")
    return [
        "FINAL.md",
        "evidence/REPORT.md",
        "adaptive/REPORT.md",
        "dispatch/evidence/REPORT.md",
        "research/ERRATA.md",
        "README.md",
        "desk/README.md",
    ]


def legacy(x, d):
    return vn(x, d).replace(".", " ").replace("−", "-")
