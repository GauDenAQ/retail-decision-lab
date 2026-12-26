"""Build the release report from portable evidence after technical review."""

from pathlib import Path
import csv
import math
import os
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, RUNS, PLAN, DISCLAIMER, IDS, code_hash, read, load
from retail_lab.benchmark import summarize
from review_evidence import verify

REPORTS = ROOT / "reports"
METHODOLOGY = [
    ("A · AR25 AI26", "Định giá đối ngẫu và sửa nghiệm"),
    ("A · PACK", "Duyệt chung các gói trên lưới hữu hạn"),
    ("B · DEP DEP22", "Quy hoạch nguyên theo nhóm kỳ hạn"),
    ("B · CASH JOB25", "Nới lỏng tuyến tính, sửa theo trần và so dự phòng"),
    ("A · AR25 NEWS25", "Quy hoạch động cho nhiều lựa chọn"),
    ("A · CARD", "Tìm chính sách trên lưới hoàn tiền"),
    ("B · VIP AI26", "Nới lỏng tuyến tính và phân công lại"),
    ("B · AR25", "Quy hoạch tuyến tính theo rủi ro đuôi CVaR"),
    ("B · AR25 JOB25", "Xếp ca nguyên, ưu tiên thời gian dư ít"),
    ("A · AR25", "Hồi quy logistic theo nhánh, xếp theo lợi ích ròng"),
    ("A · AR25", "Quy hoạch động dưới trần hỗ trợ"),
    ("B · NEWS26 AR25", "Quy hoạch động trên biên chi phí rời rạc"),
]


def require(condition, label):
    if not condition:
        raise ValueError(label)


def num(value, places=2):
    return f"{value:,.{places}f}".translate(str.maketrans({",": ".", ".": ","}))


def verify_common():
    reviews = verify()
    test, loads, acceptance = [
        read(REPORTS / f"{n}.json") for n in ["evaluation", "loads", "acceptance"]
    ]
    freeze = {p: code_hash(p) for p in IDS}
    require(all(d["state"] == "VERIFIED" for d in (test, loads, acceptance)), "Unverified report")
    require(freeze == test["freeze"] == acceptance["freeze"] and test["plan"] == PLAN, "Version")
    require(tuple(test["projects"]) == IDS and len(reviews) == 13, "Coverage")
    require(
        len(acceptance["commands"]) >= 15 and all(r["exit"] == 0 for r in acceptance["commands"]),
        "CLI failure",
    )
    require(len(acceptance["tables"]) == 14 and len(acceptance["integration"]) == 5, "Data")
    for case in acceptance["integration"]:
        m = case["metrics"]
        require(
            case["manifest"]["code_hash"] == reviews["integrated"]["code_hash"]
            and all(
                m[k]["violations"] == m[k]["remaining_conflicts"] == 0
                for k in ["repaired", "joint"]
            ),
            "Integration",
        )
    require(abs(m["delta"]) < 1e-8, "Missing slack case")
    load_keys = set()
    for s in loads["runs"]:
        p = s["project"]
        require(freeze[p] == loads["freeze"][p] and not s["violations"] and s["wall_s"] > 0, "Load")
        load_keys.add((p, s["profile"]))
    require(
        load_keys == {(p, k) for p in IDS[:4] for k in ["small", "standard", "stress"]}
        and len(loads["runs"]) == 12,
        "Load grid",
    )
    checks = read(REPORTS / "reconciliation.json")["checks"]
    expect = {
        (p, r["seed"], k): value
        for p in ("P01", "P03", "P07")
        for r in test["projects"][p]["runs"]
        for k, value in r["scores"].items()
    }
    for r in checks:
        key = r["project"], r["seed"], r["policy"]
        require(abs(expect.pop(key) - r["recomputed"]) < 1e-7, "Reconciliation")
    require(not expect, "Missing reconstruction")
    for p in IDS[:4]:
        with (ROOT / f"projects/{p}/study.csv").open(encoding="utf-8-sig") as f:
            samples = list(csv.DictReader(f))
        require(len(samples) >= 20 and len({r["seed"] for r in samples}) >= 3, "Sensitivity")
    return test["projects"], loads, acceptance, checks


def summarize_project(pid, group):
    core = pid in IDS[:4]
    rows = group["runs"]
    seeds = PLAN["holdout_seeds"][: PLAN["core" if core else "ordinary"]]
    require(
        group["state"] == "VERIFIED"
        and group["mode"] == "holdout"
        and group["profile"] == "standard"
        and group["project"] == pid
        and group["code_hash"] == code_hash(pid),
        pid,
    )
    require(seeds == group["seeds"] == [r["seed"] for r in rows], pid)
    model = load(pid)[0]
    require(
        group["params"] == {}
        and group["unit"] == model.UNIT
        and group["kpi"] == model.KPI
        and group["title"] == model.TITLE
        and group["n"] == getattr(model, "SIZES", {}).get("standard", 10000),
        pid,
    )
    methods = {"baseline", "solve", *getattr(model, "EXTRA", {})}
    require(set(group["mean"]) == methods and (not core or len(methods) >= 3), pid)
    for r in rows:
        require(
            r["violations"] == 0
            and r["wall_s"] > 0
            and r["status"] in ("OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE"),
            pid,
        )
        require(
            set(r["scores"]) == set(r["decision_hashes"]) == set(r["details"]) == methods
            and all(r["scores"][k] == r["details"][k]["kpi"] for k in methods),
            pid,
        )
    mean = {k: statistics.fmean(r["scores"][k] for r in rows) for k in methods}
    require(mean == group["mean"], pid)
    benchmark = max(sorted(methods - {"solve"}), key=mean.get)
    compare = {
        k: summarize([r["scores"]["solve"] - r["scores"][k] for r in rows])
        for k in methods - {"solve"}
    }
    best = compare[benchmark]
    require(set(group["paired"]) == set(compare), pid)
    for k, d in compare.items():
        interval = group["paired"][k]["ci95"]
        require(
            len(interval) == 2
            and all(
                math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-8) for a, b in zip(interval, d["ci95"])
            ),
            pid,
        )
        for key in ("mean", "sd", "worst", "best", "wins", "losses", "ties", "n"):
            require(math.isclose(d[key], group["paired"][k][key], rel_tol=1e-10, abs_tol=1e-8), pid)
    outcome = (
        "BETTER"
        if all(d["wins"] == len(rows) for d in compare.values())
        else "WORSE"
        if best["losses"] == len(rows)
        else "NO_GAIN"
        if best["ties"] == len(rows)
        else "MIXED"
    )
    grade, method = METHODOLOGY[IDS.index(pid)]
    return dict(
        project=pid,
        problem=group["title"],
        business=grade,
        assumptions="D",
        method=method,
        n=group["n"],
        seeds=" ".join(map(str, seeds)),
        pairs=len(rows),
        kpi=group["kpi"],
        unit=group["unit"],
        baseline=mean["baseline"],
        solve=mean["solve"],
        delta_baseline=compare["baseline"]["mean"],
        comparator=benchmark,
        comparator_mean=mean[benchmark],
        delta=best["mean"],
        delta_pct=100 * best["mean"] / mean[benchmark] if mean[benchmark] > 0 else "",
        sd=best["sd"],
        worst=best["worst"],
        best=best["best"],
        lower=best["ci95"][0],
        upper=best["ci95"][1],
        wins=best["wins"],
        ties=best["ties"],
        losses=best["losses"],
        violations=sum(r["violations"] for r in rows),
        wall_mean_s=statistics.fmean(r["wall_s"] for r in rows),
        solver=" ".join(sorted({r["status"] for r in rows})),
        technical="PASS",
        validation="INDEPENDENT_PASS",
        outcome=outcome,
        version=group["code_hash"],
        run=group["evidence"],
        review=f"reports/reviews/{pid}/review.json",
        evidence="reports/evaluation.json",
        notice=DISCLAIMER,
    )


def document(rows, projects, loads, acceptance, checks, extra):
    wins = sum(r["delta"] > 1e-8 for r in rows)
    losses = sum(r["delta"] < -1e-8 for r in rows)
    lines = [
        "# Báo cáo nghiệm thu · Retail Decision Lab",
        f"**{DISCLAIMER}**",
        f"**{len(rows) + len(extra)} bài đạt kiểm thử kỹ thuật trong hai đợt, gồm 12 bài chính và 4 bài mở rộng.** "
        f"Trên {sum(r['pairs'] for r in rows + extra)} lượt đánh giá ghép cặp, "
        f"{sum(r['delta'] > 1e-8 for r in rows + extra)} phương án có điểm trung bình cao hơn đối chứng mạnh nhất của từng bài, "
        f"{sum(abs(r['delta']) <= 1e-8 for r in rows + extra)} hòa và {sum(r['delta'] < -1e-8 for r in rows + extra)} thấp hơn. "
        "[Bảng đối chiếu tương tác](https://gaudenaq.github.io/retail-decision-lab/#results) · [Phụ lục P13–P16](reports/extended/README.md)",
        "## Đợt đầu · 12 bài chính",
        f"**{len(rows)}/12 bài đạt kỹ thuật và khớp kiểm định độc lập trong nhóm agent.** "
        f"{sum(r['pairs'] for r in rows)} cặp trên thế giới mô phỏng mới, "
        f"{sum(r['violations'] for r in rows)} vi phạm ràng buộc lúc ra quyết định. "
        "Kết luận giới hạn ở các phiên bản và tình huống đã thử. Chưa có kiểm toán bên ngoài, dữ liệu ngân hàng hay nghiệm thu khách hàng.",
        f"**{sum(r['delta_baseline'] > 1e-8 for r in rows)} bài** có điểm trung bình cao hơn quy tắc ban đầu. "
        f"Khi chọn đối chứng có trung bình cao nhất trong từng bài, còn **{wins} cao hơn, {len(rows) - wins - losses} hòa và {losses} thấp hơn**. "
        "P02 và P06 cho thấy có thể giữ quy tắc đơn giản. P08 và P09 nên giữ phương án cạnh tranh khi thử tiếp. "
        "Với P04, thỏa trần trên ước tính chưa bảo vệ được vốn sau biến động.",
        "[Mở giao diện](https://gaudenaq.github.io/retail-decision-lab/) · [Bảng tải về](runs/summary.csv) · [Dữ liệu theo seed](reports/evaluation.json) · [Kết quả kiểm tra](research/QA.md) · [16 câu phản biện](research/CHALLENGE.md)",
        "## Một hàng là một bài toán riêng",
        "KPI càng cao càng tốt. Mốc là baseline ban đầu. Cột so sánh lấy đối chứng cố định có trung bình cao nhất trong bài sau khi quan sát cả tập. Cột Δ trừ đối chứng này khỏi phương án mới. Không chọn lại đối chứng trên từng seed. Các hàng khác kỳ và có thể dùng trùng khách, không cộng các hàng thành doanh thu.",
        "| Bài | n × lượt | Mốc | Đối chứng mạnh | Mới | Δ | Thắng / hòa / thua | Đơn vị |\n|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for i, r in enumerate(rows):
        p = r["project"]
        lines[-1] += (
            f"\n| [{p}](projects/{p}/README.md) {r['problem']} | {num(r['n'], 0)} × {r['pairs']} | {num(r['baseline'])} | {r['comparator']} {num(r['comparator_mean'])} | {num(r['solve'])} | {num(r['delta'])} | {r['wins']} / {r['ties']} / {r['losses']} | {r['unit']} |"
        )
    lines += [
        "## Bất định và mức kiểm chứng",
        "Mười seed của P01–P04 theo thứ tự "
        + ", ".join(map(str, PLAN["holdout_seeds"]))
        + ". P05–P12 dùng năm seed đầu. Các cặp dùng chung thế giới và ngân sách. Độ lệch chuẩn mẫu và khoảng t ghép cặp 95% dưới đây chỉ mô tả biến động mô phỏng. Mẫu nhỏ, lựa chọn đối chứng sau quan sát và nhiều phép so làm hạn chế suy luận. Tỷ lệ thay đổi chỉ tính khi mẫu số dương.",
        "| Bài | Độ lệch chuẩn Δ | Δ thấp nhất | Khoảng mô tả 95% | % thay đổi | Giây/lượt | Vi phạm | Kết quả |\n|---|---:|---:|---|---:|---:|---:|---|",
    ]
    for r in rows:
        pct = num(r["delta_pct"]) if r["delta_pct"] != "" else "—"
        lines[-1] += (
            f"\n| {r['project']} | {num(r['sd'])} | {num(r['worst'])} | {num(r['lower'])} đến {num(r['upper'])} | {pct} | {num(r['wall_mean_s'], 3)} | {r['violations']} | {r['outcome']} |"
        )
    lines += [
        "BETTER yêu cầu vượt mọi đối chứng trên mọi seed. WORSE là thua tất cả các lần so với đối chứng mạnh đã chọn. NO_GAIN là hòa toàn bộ với đối chứng đó. MIXED cho các trường hợp còn lại. Ngưỡng coi như hòa là 10⁻⁸ theo đơn vị gốc.",
        "Bằng chứng A hoặc B chỉ áp dụng cho bối cảnh công khai được nêu trong [nghiên cứu](RESEARCH.md). Giải pháp và tham số cụ thể là giả định D. OPTIMAL áp dụng cho mô hình dự báo trong miền đã khai báo. FEASIBLE là nghiệm thỏa ràng buộc. Hai trạng thái đều có thể dẫn tới kết quả ngoài mẫu kém.",
        "| Biên bản | Nguồn | Phương pháp ở tải chuẩn | Bộ giải | Kỹ thuật | Kiểm định |\n|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines[-1] += (
            f"\n| [{r['project']}]({r['review']}) | {r['business']} | {r['method']} | {r['solver']} | {r['technical']} | {r['validation']} |"
        )
    credit = [r["details"]["solve"] for r in projects["P04"]["runs"]]
    learn = acceptance["learning"]["metrics"]
    tests = [r["details"]["solve"] for r in projects["P12"]["runs"]]
    lines += [
        "## Những kết quả làm thay đổi lựa chọn",
        f"- **P04** có {sum(r['excess_capital'] > 1e-7 for r in credit)}/{len(credit)} lượt vượt trần vốn khi chấm kịch bản ẩn. Mức vượt lớn nhất {num(max(r['excess_capital'] for r in credit))} nghìn đồng. Cần kiểm định xác suất vỡ nợ, đệm vốn và quyền phê duyệt của con người trước mọi thử nghiệm trên dữ liệu thật.\n"
        f"- **P09** bố trí ca và ưu tiên hạn gần nhất đạt {num(rows[8]['comparator_mean'])} hồ sơ đúng hạn/ngày. Xếp theo thời gian còn dư đạt {num(rows[8]['solve'])}. Nên tách lợi ích đổi ca khỏi lợi ích đổi cách xếp việc.\n"
        f"- **P10** ở seed phát triển 42, tải chuẩn, Brier lần lượt {num(learn['logit']['brier'], 4)} và {num(learn['constant']['brier'], 4)} cho logistic và xác suất hằng. ECE là {num(learn['logit']['ece'], 4)} và {num(learn['constant']['ece'], 4)}. Sai số dự báo và lợi ích can thiệp cần được đo riêng.\n"
        f"- **P12** kiểm định giả thuyết không trên {tests[0]['replications']} kịch bản mỗi seed. Tỷ lệ ít nhất một báo động giả từ {num(100 * min(t['null_fwer'] for t in tests))}% đến {num(100 * max(t['null_fwer'] for t in tests))}%. Xem null_wilson95, power và wrong_selection của từng lượt. Kiểm soát báo động giả không bảo đảm chọn đúng sản phẩm.",
        "## Điều phối chung trong 30 ngày",
        "Kịch bản phát triển ghi số đề xuất và số khách trùng trước sửa. Chỉ so giá trị của hai phương án đã qua P07. Đơn vị tiền là nghìn đồng. Ròng dự báo dùng để chọn phương án dự phòng. Ròng chấm và chi thực là số mô phỏng sau quyết định.",
        "| Trường hợp | Đề xuất / khách trùng | Liên hệ sửa / chung | Ròng dự báo sửa / chung | Ròng chấm sửa / chung | Chi thực sửa / chung | Tải đỉnh chung | Xung đột còn lại |\n|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    labels = ["42 chuẩn", "43 chuẩn", "43 giảm quỹ", "42 thiếu nhân sự", "42 dư nguồn lực, smoke"]
    for label, t in zip(labels, acceptance["integration"]):
        m = t["metrics"]
        a, b, c = m["independent"], m["repaired"], m["joint"]

        def pair(k):
            return num(b[k]) + " / " + num(c[k])

        lines[-1] += (
            f"\n| {label} | {a['proposals']} / {a['duplicates']} | {b['contacts']} / {c['contacts']} | {pair('net')} | {pair('simulated_net')} | {pair('simulated_spend')} | {num(100 * c['peak_load'], 1)}% | {c['remaining_conflicts']} |"
        )
    ind = acceptance["integration"][0]["metrics"]["independent"]
    lines += [
        f"Seed 42 chuẩn có {ind['distinct']} khách phân biệt, {num(100 * ind['conflict_rate'])}% bị trùng đề xuất. "
        "Cách phối hợp hòa khi dư nguồn lực và có thể thua nếu chặn số vòng quá sớm. [Ca giảm từ 11 xuống 10](reports/reviews/integrated/staff_bottleneck.json) · [Chi tiết thời gian, quỹ và tải](reports/acceptance.json) · [Công thức](docs/INTEGRATION.md).",
        "## Tải và độ nhạy",
        "Windows 11, i5-12400F, 6 nhân 12 luồng, RAM 31,84 GiB, Python 3.10.7. Yêu cầu thư viện toán và bộ giải dùng một luồng. Mỗi ô là một lượt seed 42, gồm sinh dữ liệu, các chính sách, ghi và kiểm định. Đỉnh RAM tiến trình nối tiếp có thể bao gồm các lượt trước. Thời gian chưa gồm khởi động Python. [Chi tiết từng công đoạn](reports/loads.json).",
        "| Bài | Nhỏ · n / giây | Chuẩn · n / giây | Tải lớn · n / giây | Độ nhạy |\n|---|---:|---:|---:|---|",
    ]
    for p in IDS[:4]:
        cells = [
            num(t["n"], 0) + " / " + num(t["wall_s"], 3) for t in loads["runs"] if t["project"] == p
        ]
        lines[-1] += f"\n| {p} | " + " | ".join(cells) + f" | [CSV](projects/{p}/study.csv) |"
    study = read(REPORTS / "time_limit.json")
    short, long = study["runs"]
    require(
        short["manifest"]["data_hash"] == long["manifest"]["data_hash"]
        and short["manifest"]["code_hash"] == long["manifest"]["code_hash"] == code_hash("P04")
        and long["config"] == {**short["config"], "seconds": 30},
        "Stress comparison",
    )
    lines += [
        "### P04 khi tăng thời hạn giải",
        "Phép thử bổ sung trên cùng dữ liệu 100.000 hồ sơ, seed 42. Hai lần dùng cùng đầu vào và quyết định đối chứng. Thời hạn chỉ đặt cho bộ giải, toàn công đoạn còn có chi phí dựng mô hình và sửa nghiệm.",
        "| Hạn đặt | Giây giải | Tổng giây | Trạng thái | KPI chấm, nghìn đồng | Cận dự báo |\n|---|---:|---:|---|---:|---:|",
    ]
    for trial in study["runs"]:
        m = trial["metrics"]["methods"]["solve"]
        bound = num(m["bound"]) if m["bound"] is not None else "Chưa có"
        lines[-1] += (
            f"\n| {trial['config']['seconds']} s | {num(m['runtime_s'], 3)} | {num(trial['manifest']['wall_s'], 3)} | {m['status']} | {num(m['kpi'])} | {bound} |"
        )
    delta = long["metrics"]["methods"]["solve"]["kpi"] - short["metrics"]["methods"]["solve"]["kpi"]
    require(math.isclose(delta, study["delta_k"], abs_tol=1e-7), "Stress delta")
    lines += [
        f"Chênh lệch khi tăng hạn là {num(delta)} nghìn đồng trong kịch bản này. Thời điểm dừng có thể thay đổi theo máy. [Hai bản ghi](reports/time_limit.json) · [Cách tái tạo](tools/time_limit.py).",
        "### P01 với 50 mã của 6 nhóm sản phẩm",
        "Một khách có tối đa một bậc của mỗi nhóm trước khi xét kênh và ngày. Từng chính sách có sổ hạn mức cộng dồn riêng. Cận trên dùng chung giá tài nguyên trên toàn bộ dân số, khoảng cách tính trên mục tiêu dự báo. Giá trị chấm dùng tham số ẩn. Tải triệu dùng tiến trình riêng và 10.000 khách mỗi khối. Các khối được kiểm khi chạy, sau đó tái tạo có chọn mẫu từ sổ. Không có chứng nhận tối ưu nguyên toàn cục ở tải triệu.",
        "| Sổ | Khách | Khối | Cạnh hợp lệ | Biến dương | Dự báo | Điểm chấm | Gap % | Giây | MiB đỉnh |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    forecasts = []
    for name in ["single", "split", "million", "ten-million"]:
        data = read(REPORTS / f"scale/{name}.json")
        m, h = data["metrics"], data["manifest"]
        require(
            m["violations"] == 0
            and h["state"] == "VERIFIED"
            and h["exit_code"] == 0
            and m == read(REPORTS / f"scale/{name}/P01/metrics.json")
            and h == read(REPORTS / f"scale/{name}/P01/run_manifest.json"),
            name,
        )
        s = m["methods"]["solve"]
        forecasts.append(s["objective"])
        lines[-1] += (
            f"\n| [{name}](reports/scale/{name}.json) | {num(m['n'], 0)} | {m['blocks']} | {num(m['feasible_edges'], 0)} | {num(m['positive_variables'], 0)} | {num(s['objective'])} | {num(s['kpi'])} | {num(100 * m['gap'], 5)} | {num(h['wall_s'], 3)} | {num(h['resources']['process_peak_MiB'])} |"
        )
    lines += [
        f"Trên cùng 1.000 khách, chia bốn khối và giải từng khối chính xác làm giảm {num(100 * (1 - forecasts[1] / forecasts[0]), 3)}% mục tiêu dự báo so với giải chung. Mức giảm này không ước lượng tổn thất ở 10 triệu khách.",
        "## Đối soát và giới hạn",
        f"[Tính lại độc lập bằng vòng lặp vô hướng](tools/reconcile.py) từ các tệp quyết định của P01, P03 và P07 khớp {len(checks)} điểm. Sai lệch tuyệt đối lớn nhất {max(r['error'] for r in checks):.2e}. [Chi tiết đối soát](reports/reconciliation.json).",
    ]
    for p in ["P01", "P03", "P07"]:
        s = next(r for r in checks if r["project"] == p and r["policy"] == "solve")
        lines.append(
            f"- **{p}**, seed {s['seed']}, {s['terms']} dòng đóng góp. Tính lại {num(s['recomputed'], 4)}, số công bố {num(s['reported'], 4)} nghìn đồng."
        )
    lines += [
        "Lỗi đã sửa gồm cấu hình luồng HiGHS, dữ liệu quan sát không hợp lệ và hồ sơ chạy có thể bị thay đổi mà chưa bị phát hiện. [Nhật ký lỗi và kiểm thử hồi quy](research/QA.md). Dấu vân tay tệp hỗ trợ phát hiện sai khác khi tái tạo. Chúng không chứng thực tác giả.",
        "Ba bài nên trình diễn là P01, P03, P07. Thử ngoại tuyến trước bằng lịch sử quyền liên hệ, kỳ hạn, dòng tiền và lịch nhân lực đã đối soát. Cần kiểm tra dịch chuyển nội bộ, chi phí thực, chất lượng theo phân khúc và quy trình dừng trước khi đánh giá hiệu quả thực. [Phạm vi thử nghiệm và ước tính](commercial/README.md).",
    ]
    lines += [
        "## Đợt hai · Bốn bài mở rộng",
        "Mỗi bài dùng 5 seed đầu trong cùng danh sách khóa. Bối cảnh và tham số mức D. "
        "Cả bốn đạt PASS và INDEPENDENT_PASS trong phạm vi kiểm tra của các agent. "
        "[Chi tiết phương pháp và khoảng bất định](reports/extended/README.md) · [Kiểm tra độc lập](research/EXTENDED_QA.md)",
        "| Bài | n | Đối chứng mạnh | Đề xuất | Δ | Đơn vị | Giây | Vi phạm | Kết quả |\n|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    for r in extra:
        lines[-1] += (
            f"\n| [{r['project']}]({r['evidence']}) {r['problem']} | {r['n']} | {r['comparator']} {num(r['comparator_mean'])} | {num(r['solve'])} | {num(r['delta'])} | {r['unit']} | {num(r['wall_mean_s'], 3)} | {r['violations']} | {r['outcome']} |"
        )
    lines += [
        "P13 có điểm bằng số đối của chi phí. Giải theo dự báo tốt hơn lịch định kỳ nhưng kém phương án có dự phòng cả năm lượt. P14 có hai lượt hòa và một lượt kém hơn ưu tiên mật độ. P15 cần theo dõi đồng thời bỏ sót và báo nhầm. P16 ghi nhận cả chi phí cơ hội khi chậm khởi động."
    ]
    lines += [
        "## Kiểm tra sau đợt đánh giá",
        "[Đối chiếu từ bản sao sạch](reports/reproduction.json) · [Quy trình tái lập](docs/REPRODUCE.md).",
        "Bốn phép thử dưới đây dùng 20 seed mới cho mỗi bài sau khi nhóm đã xem kết quả gốc. Chúng giúp tìm điều kiện làm thay đổi lựa chọn và được báo riêng, không cộng vào 100 lượt đánh giá ban đầu.",
        "- [P04 · Đánh đổi giữa vốn dự phòng và giá trị ròng](research/p04_buffer/README.md) · [Tính lại từ hồ sơ](research/p04_audit/README.md)\n"
        "- [P08 · Kích thước mẫu và rủi ro đuôi](research/p08_followup/README.md)\n"
        "- [P09 · Tách tác động của lịch và quy tắc xếp hàng](research/p09_followup/README.md)\n"
        "- [P13 · Chi phí dự trữ theo mức cầu](research/p13_followup/README.md)",
    ]
    return "\n\n".join(lines) + "\n"


def main():
    os.chdir(ROOT)
    groups, loads, acceptance, checks = verify_common()
    rows = [summarize_project(p, groups[p]) for p in IDS]
    from extended_release import main as supplementary

    extra = supplementary(False)
    for row in extra:
        d = read(ROOT / row["evidence"])["paired"]
        row.update(
            assumptions="D",
            pairs=d["baseline"]["n"],
            delta_baseline=d["baseline"]["mean"],
            best=d[row["comparator"]]["best"],
        )
    report = document(rows, groups, loads, acceptance, checks, extra)
    rows.extend(extra)
    dest = RUNS / "summary.csv"
    dest.parent.mkdir(exist_ok=True)
    with dest.with_suffix(".tmp").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    dest.with_suffix(".tmp").replace(dest)
    (ROOT / "FINAL.tmp").write_text(report, encoding="utf-8", newline="\n")
    (ROOT / "FINAL.tmp").replace(ROOT / "FINAL.md")
    print(len(rows), "verified projects", len(checks), "recomputed scores")


if __name__ == "__main__":
    main()
