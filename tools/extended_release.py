"""Publish a separate appendix. Export only after the independent reviewer has finished."""

from pathlib import Path
import sys
import os
import argparse
import statistics

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, RUNS, DISCLAIMER, read
from extensions.runner import IDS, audit, version
from tools.release import num, require
from tools import report_guard as guard

D = ROOT / "reports/extended"


def _export_review(pid, review, outputs):
    src = review["folder"]
    dest = D / "reviews" / pid
    files = set(review["artifacts"]) | {"review.json"}
    if dest.exists():
        require({p.name for p in dest.iterdir()} <= files, f"{pid} · tệp thừa ở thư mục đích")
    for name in sorted(files):
        raw = guard.file_bytes(src / name)
        if name == "review.json":
            require(guard.digest(raw) == review["review_digest"], f"{pid} · biên bản đã đổi")
        else:
            require(guard.digest(raw) == review["artifacts"][name], f"{pid} · tệp đính kèm đã đổi")
        outputs[dest / name] = raw


def prepare(export, evidence):
    """Render in memory only. The caller commits after checking its entire scope."""
    outputs = {}
    rows = []
    notes = []
    counts = []
    names = [
        "Quy hoạch động theo tồn quỹ và lượt nạp",
        "Phủ tối đa có công suất và hạn mức vùng xa",
        "Chọn phân vị theo thời gian",
        "Quy hoạch nguyên theo quý và quan hệ phụ thuộc",
    ]
    for i, pid in enumerate(IDS):
        group = evidence["extended"][pid]
        trials = group["runs"]
        review = evidence["reviews"][pid]
        counts.append(review["passed"])
        require(review["version"] == version(pid), pid)
        if export:
            _export_review(pid, review, outputs)
            for t in trials:
                folder = RUNS / group["evidence"] / str(t["meta"]["seed"]) / pid
                require(audit(folder)["violations"] == 0, pid)
                require(
                    t["meta"] == read(folder / "run_manifest.json")
                    and t["methods"] == read(folder / "metrics.json")["methods"],
                    pid,
                )
        g = group
        first = trials[0]
        mean = evidence["means"][pid]
        key = max(g["paired"], key=mean.get)
        d = g["paired"][key]
        outcome = (
            "BETTER"
            if all(t["wins"] == len(trials) for t in g["paired"].values())
            else "WORSE"
            if d["losses"] == len(trials)
            else "NO_GAIN"
            if d["ties"] == len(trials)
            else "MIXED"
        )

        def avg(field, method="solve"):
            return statistics.fmean(t["methods"][method][field] for t in trials)

        if pid == "P13":
            notes.append(
                f"**P13.** Điểm là số đối của chi phí, nên số ít âm hơn tốt hơn. Bình quân mỗi kỳ chi vận chuyển {num(avg('transport_k'))} nghìn đồng và thiếu {num(avg('shortage_bundles'))} bó. Tổng tồn cuối ngày của 180 máy, lấy trung bình trong 14 ngày, là {num(avg('average_idle_k'))} nghìn đồng. Nạp dự phòng giảm tổng chi trung bình {num(-d['mean'])} nghìn đồng so với tối ưu trên dự báo. Không dùng bất kỳ vị trí hay lịch thật nào."
            )
        elif pid == "P14":
            notes.append(
                f"**P14.** Bình quân {num(avg('unserved'))} khách có nhu cầu chưa được phục vụ và {num(avg('remote_unserved'))} khách vùng xa chưa được phục vụ. Quãng đường trung bình của người được phục vụ {num(avg('mean_km'))} km. Hạn mức giữ chỗ không đảm bảo khách sẽ tới."
            )
        elif pid == "P15":
            notes.append(
                f"**P15.** Bình quân {num(avg('false_alerts'))} cảnh báo nhầm và {num(avg('missed'))} ca bỏ sót, gồm {num(avg('missed_ineligible'))} ca không đủ điều kiện. Thời gian báo trước của ca trúng trung bình {num(avg('lead_days'))} ngày. Kịch bản chỉ chấm điểm, không có thao tác thông báo hay chuyển tiền."
            )
        else:
            notes.append(
                f"**P16.** Số sáng kiến được khởi động bình quân {num(avg('launched'))}. Lợi ích chậm nhận {num(avg('delay_loss'))} triệu đồng đã phản ánh trong số quý còn được hưởng lợi. Không khấu trừ lần hai. [Cắt ngân sách và áp lực nhân sự](../../projects/P16/README.md)."
            )
        rows.append(
            dict(
                project=pid,
                problem=first["title"],
                method=names[i],
                business="D",
                n=first["meta"]["n"],
                seeds=" ".join(map(str, g["seeds"])),
                kpi=first["kpi"],
                unit=first["unit"],
                baseline=mean["baseline"],
                solve=mean["solve"],
                comparator=key,
                comparator_mean=mean[key],
                delta=d["mean"],
                delta_pct=100 * d["mean"] / mean[key] if mean[key] > 0 else "",
                sd=d["sd"],
                worst=d["worst"],
                lower=d["ci95"][0],
                upper=d["ci95"][1],
                wins=d["wins"],
                ties=d["ties"],
                losses=d["losses"],
                wall_mean_s=statistics.fmean(t["meta"]["wall_s"] for t in trials),
                violations=sum(t["violations"] for t in trials),
                solver=" ".join(sorted({t["methods"]["solve"]["status"] for t in trials})),
                technical="PASS",
                validation="INDEPENDENT_PASS",
                outcome=outcome,
                version=version(pid),
                run=group["evidence"],
                review=f"reports/extended/reviews/{pid}/review.json",
                evidence=f"reports/extended/{pid}.json",
                notice=DISCLAIMER,
            )
        )
    outputs[D / "summary.csv"] = guard.table_bytes(rows)
    lines = [
        "# Bốn bài mở rộng về mạng lưới, dự báo và đầu tư",
        f"**{DISCLAIMER}**",
        f"Bốn bài bổ sung đạt kỹ thuật, {sum(counts)} phép kiểm độc lập trong nhóm agent, 20 lượt đánh giá, 0 vi phạm khi lập phương án. Các bài mức D dùng giả định tự xây. [Báo cáo chung](../../FINAL.md) phân biệt hai đợt thử nghiệm. [Word](../Retail_Decision_Lab.docx) và [PowerPoint](../Retail_Decision_Lab.pptx) có phụ lục về bốn bài này.",
        "Năm seed 3127, 9001, 62, 207, 954 cho mỗi bài. Mỗi hàng có đơn vị riêng. Cột Δ lấy điểm đề xuất trừ điểm đối chứng có trung bình cao nhất. Việc chọn đối chứng sau khi xem kết quả chỉ nhằm mô tả. Không cộng điểm giữa các bài.",
        "| Bài và mô hình | n | Mốc | Đối chứng | Đề xuất | Δ | Thắng / hòa / thua | Đơn vị |\n|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        p = r["project"]
        lines[-1] += (
            f"\n| [{p}](../../projects/{p}/README.md) {r['method']} | {r['n']} | {num(r['baseline'])} | {r['comparator']} {num(r['comparator_mean'])} | {num(r['solve'])} | {num(r['delta'])} | {r['wins']} / {r['ties']} / {r['losses']} | {r['unit']} |"
        )
    lines += notes + [
        "## Phạm vi nghiệm thu",
        "Khoảng t ghép cặp 95% mô tả biến động giữa năm lượt giả lập. Số liệu tính trung bình theo lượt, không gộp khách từ các seed. Thời gian gồm sinh dữ liệu, ra quyết định, ghi và kiểm tra trong tiến trình Python.",
        "| Bài | Khoảng Δ | Giây | Vi phạm | Kỹ thuật | Kiểm định | Mô phỏng |\n|---|---:|---:|---:|---|---|---|",
    ]
    for r in rows:
        p = r["project"]
        lines[-1] += (
            f"\n| [{p}]({p}.json) | {num(r['lower'])} đến {num(r['upper'])} | {num(r['wall_mean_s'], 3)} | {r['violations']} | {r['technical']} | [{r['validation']}](reviews/{p}/review.json) | {r['outcome']} |"
        )
    lines += [
        "[Bảng CSV](summary.csv) · [Các phản ví dụ](../../research/EXTENDED_QA.md) · [Giao diện](https://gaudenaq.github.io/retail-decision-lab/#results).",
        "Chạy từ thư mục gốc sau khi cài phụ thuộc. Lệnh evaluate ghi lại bốn JSON trong bản sao đang dùng. Chạy kiểm định độc lập sau mỗi thay đổi rồi đối chiếu bằng chứng trước khi xuất báo cáo.",
        "~~~sh\npython extended.py list\npython extended.py run P16 --profile small --seed 42\npython extended.py verify all --profile smoke\npython extended.py evaluate\npython extended.py report\npython tests/extended/review.py all\npython tests/extended/review.py --check-latest all\npython tools/extended_release.py --export\npython tools/explorer.py\n~~~",
    ]
    outputs[D / "README.md"] = ("\n\n".join(lines) + "\n").encode("utf8")
    return rows, outputs


def main(export):
    os.chdir(ROOT)
    evidence = guard.preflight(ROOT, extension_only=True, exporting=export)
    rows, outputs = prepare(export, evidence)
    guard.publish(ROOT, outputs)
    print(DISCLAIMER)
    print("Verified", len(rows), "additional reports")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true")
    try:
        main(parser.parse_args().export)
    except (ValueError, KeyError, OSError, TypeError, ArithmeticError, IndexError) as exc:
        print(f"Không xuất phụ lục · {exc}", file=sys.stderr)
        raise SystemExit(1)
