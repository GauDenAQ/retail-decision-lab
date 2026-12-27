"""Render the Vietnamese evidence matrix from already checked observations."""

from .checks import NOTICE


def fmt(value, digits=2):
    return f"{value:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


def signed(value):
    return ("+" if value > 0 else "") + fmt(value)


def page(data):
    projects, counts, archive = data["projects"], data["summary"], data["archive"]
    capital = next(p for p in projects if p["project"] == "P04")
    high = [r for r in capital["runs"] if r["excess_capital"] > 0]
    first = projects[0]
    example = first["runs"][0]
    lines = [
        "# 16 bài toán, từ quyết định đến điểm chấm",
        "",
        f"**{NOTICE}**",
        "",
        f"So với đối chứng có điểm trung bình cao nhất trong từng bài, **{counts['positive']} đề xuất "
        f"có điểm trung bình cao hơn, {counts['zero']} bằng nhau và {counts['negative']} thấp hơn**. "
        "Ba bài thấp hơn là P08, P09 và P13. Đối chứng được chọn sau khi xem các lượt chấm. "
        "Đây là mô tả trên dữ liệu giả lập, chưa đủ để chọn chính sách cho một đơn vị thực tế.",
        "",
        f"Có {counts['pairs']} cặp bài–hạt và {counts['decisions']} phương án được chấm, "
        f"gồm cả đối chứng. Tại lúc lập phương án ghi nhận {counts['violations']} vi phạm. "
        f"Ở P04, mức vốn cần dùng sau đó vượt trần trong **{len(high)}/{capital['pairs']} lượt**, "
        f"cao nhất {fmt(max(r['excess_capital'] for r in high))} nghìn đồng. "
        "Tính khả thi lúc chốt và rủi ro phát sinh sau đó cần được đọc riêng.",
        "",
        "[Chỉ mục máy đọc](index.json) · [Bảng 16 bài](../../runs/summary.csv) · "
        "[Bảng bốn bài mở rộng](../../reports/extended/summary.csv) · "
        "[Đợt gốc](../../FINAL.md) · [Nhật ký hiệu chỉnh](../../research/ERRATA.md)",
        "",
        "## Mỗi bài được đo bằng gì?",
        "",
        "Mốc là quy tắc ban đầu (`baseline`). Đối chứng là một chính sách cố định theo bài, "
        "chọn trong các phương án ngoài `solve`, có thể trùng với mốc. "
        "Đề xuất là điểm `solve` sau khi chấm trên kịch bản ẩn. Δ bằng đề xuất trừ đối chứng. "
        "Điểm cao hơn tốt hơn. Không cộng các cột giữa những đơn vị hoặc kỳ hạn khác nhau.",
        "",
        "| Bài | Đơn vị | Mốc | Đối chứng | Đề xuất | Δ |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for p in projects:
        lines.append(
            f"| [{p['project']}](../../{p['readme']}) {p['title']} | {p['unit']} | {fmt(p['baseline'])} "
            f"| `{p['comparator']}` {fmt(p['comparator_mean'])} | {fmt(p['solve'])} | {signed(p['delta'])} |"
        )
    lines.extend([
        "",
        "## Biến động giữa các lượt",
        "",
        "Mỗi hạt dùng chung đầu vào và kết quả tiềm ẩn giữa các phương án. "
        "Từng dòng bên dưới cho biết quy mô đầu vào của một lượt và số lượt ghép cặp. "
        "P01–P04 dùng mười hạt, P05–P16 dùng lại năm hạt đầu. "
        "Không coi 100 cặp là 100 mẫu độc lập của cùng một vấn đề. "
        "Bốn bài mở rộng xuất hiện ở cả hai CSV và chỉ tính một lần.",
        "",
        "| Bài | n trong một lượt | Cặp | Khoảng t 95% của Δ | Thắng / hòa / thua | Kết quả gốc | Bộ giải |",
        "|---|---|---:|---:|---:|---|---|",
    ])
    for p in projects:
        lo, hi = p["ci95"]
        lines.append(
            f"| [{p['project']}](../../{p['evidence']}) | {fmt(p['n'], 0)} {p['n_unit']} "
            f"| {p['pairs']} | {fmt(lo)} đến {fmt(hi)} | {p['wins']} / {p['ties']} / {p['losses']} "
            f"| {p['outcome']} | {p['solver']} |"
        )
    lines.extend([
        "",
        "Tính trên chênh lệch cùng hạt, khoảng t bằng trung bình ± phân vị t mức 97,5% "
        "với số bậc tự do bằng số cặp trừ một, nhân độ lệch chuẩn mẫu và chia căn số cặp. "
        "Khoảng này mô tả độ phân tán của ước lượng mô phỏng, chưa hiệu chỉnh cho việc chọn đối chứng "
        "hay so sánh nhiều bài. Chênh lệch tuyệt đối tối đa 10⁻⁸ được tính là hòa. "
        "Nếu điểm trung bình đối chứng không dương thì chỉ mục để `delta_pct` là `null`.",
        "",
        "`BETTER` yêu cầu thắng mọi đối chứng ở mọi hạt. `WORSE` và `NO_GAIN` lần lượt là thua hết "
        "hoặc hòa hết trước đối chứng mạnh nhất theo trung bình. Các trường hợp còn lại là `MIXED`. "
        "Nhãn `OPTIMAL` chỉ áp cho mục tiêu của mô hình khi lập phương án. "
        "`FEASIBLE` chỉ cho biết đã có phương án khả thi.",
        "",
        "## Kiểm tay một lượt",
        "",
        f"Trong [báo cáo P01](../../{first['evidence']}), tra `projects.P01.runs[0]`, "
        f"hạt {example['seed']}. Điểm đề xuất {fmt(example['scores']['solve'],4)} trừ "
        f"`{first['comparator']}` {fmt(example['scores'][first['comparator']],4)} cho "
        f"Δ xấp xỉ {signed(example['delta'])} {first['unit']}. "
        f"Nếu trừ mốc {fmt(example['scores']['baseline'],4)}, kết quả sẽ là "
        f"{signed(example['delta_baseline'])}. Hai phép trừ trả lời hai câu hỏi khác nhau.",
        "",
        "Trong gói dữ liệu, mở thư mục sau để so các tệp `input.json`, `solve.json`, "
        "`greedy.json`, `metrics.json` và `validator.json`. Đọc `kpi` của mỗi phương án trong "
        "`metrics.json`. Trường `objective` dùng dự báo trước quyết định.",
        "",
        f"`runs/{first['run']}/{example['seed']}/P01/`",
        "",
        "## Mã nguồn và mức kiểm",
        "",
        f"- **S** đối chiếu bảng với từng hạt, dấu mã nguồn và hồ sơ kiểm độc lập trong dự án. "
        f"Chấm lại {counts['sample_decisions']} quyết định mẫu nhỏ, kiểm mỗi hồ sơ có một phương án "
        f"sai bị từ chối. Các nhật ký của 16 bài ghi nhận {counts['sample_tests']} lượt kiểm đạt. "
        "Con số này lấy từ nhật ký đã lưu.",
        f"- **S+R** thêm [bảng tính lại {counts['scalar_checks']} điểm](../../reports/reconciliation.json) "
        "từ [công thức riêng](../../tools/reconcile.py) của P01, P03 và P07. "
        "Phải có ZIP mới có thể cộng lại từ từng dòng quyết định của lượt gốc.",
        "- **ZIP** bổ sung dữ liệu hàng gốc cho cả 16 bài. Tùy chọn này được báo riêng trong đầu ra CLI. "
        "Không suy từ mã băm hay quyết định mẫu nhỏ rằng đã chấm lại cả tập ngoại kiểm.",
        "",
        "| Bài và mã | Kết quả | Kiểm độc lập | Mức | Lệnh tái tạo một lượt ở gốc kho |",
        "|---|---|---|---|---|",
    ])

    for p in projects:
        lines.append(
            f"| [{p['project']}](../../{p['code']}) | [điểm](../../{p['evidence']}) "
            f"| [{p['sample']['tests']} lượt](../../{p['review']}) "
            f"| {p['level']} | `{p['command']}` |"
        )
    lines.extend([
        "",
        "Các lệnh `run` sinh thư mục mới, có thể khác thời gian và lựa chọn khi hòa. "
        "Trong [chỉ mục](index.json), đường dẫn bắt đầu từ gốc kho. "
        "Mỗi `runs` chứa điểm, hai chênh lệch, dấu đầu vào và dấu quyết định cho từng hạt. "
        "Mục `paired` giữ kết quả với mọi đối chứng, gồm cả những phương án không được chọn vào bảng.",
        "",
        "## Cách đối chiếu",
        "",
        "Chạy từ gốc sau khi cài [môi trường dự án](../../README.md). "
        "Các lệnh kiểm chỉ đọc dữ liệu cục bộ. Hai lệnh đầu chạy được ngay với kho nguồn.",
        "",
        "~~~sh",
        "python -m publication.evidence --check",
        "python -m pytest publication/evidence -q",
        "~~~",
        "",
        "Bản nguồn lưu điểm và dấu quyết định ngoại kiểm cùng các mẫu nhỏ. "
        "Nếu thiếu ZIP, `--check` chỉ xác minh bằng chứng trong kho và ghi rõ đã bỏ qua dữ liệu hàng gốc. "
        "Báo cáo [so hai lần chạy](../../reports/reproduction.json) lưu số lượt, số phương án "
        "và sai khác. Gói sau chỉ chứa lượt gốc, không có dữ liệu hàng của lần chạy thứ hai.",
        "",
        f"Để kiểm toàn bộ dữ liệu hàng gốc, thay tên `{archive['name']}` trong lệnh dưới bằng đường dẫn đến gói. Gói có "
        f"{fmt(archive['members'],0)} tệp, {fmt(archive['bytes'],0)} byte khi nén và "
        f"{fmt(archive['unpacked_bytes'],0)} byte dữ liệu. SHA-256 của toàn gói là "
        f"`{archive['sha256']}`.",
        "",
        "~~~sh",
        "python -m publication.evidence --check --archive portfolio-100.zip --regenerate",
        "~~~",
        "",
        "Lệnh kiểm kích thước và dấu SHA-256 trước khi đọc ZIP trong bộ nhớ, đối chiếu danh mục, "
        "mã nguồn, hạt, tham số, nhật ký, các tệp quyết định và kết quả. Sau đó gọi lại "
        "`audit.check` và `evaluate` trên dữ liệu đã lưu, chấm lại cả KPI lẫn chỉ số phụ. "
        "Ba bài S+R còn được tính lại bằng công thức riêng. Không chạy bộ giải để thay phương án lưu. "
        "Dấu băm giúp phát hiện sai khác so với bản tham chiếu. Việc kiểm do các vai trò riêng trong cùng dự án thực hiện.",
        "",
        "Cờ `--regenerate` còn đòi dữ liệu sinh từ hạt khớp từng byte. Khác thư viện số hoặc "
        "hệ điều hành có thể làm trượt bước này. Môi trường tham chiếu dùng Python 3.10.7, "
        "NumPy 2.2.6 và SciPy 1.15.3. Bỏ cờ này để chỉ kiểm các đầu vào đã lưu trong ZIP. "
        "Khi so các đại lượng tính lại, dùng sai số tuyệt đối tối đa 10⁻⁸ hoặc sai số tương đối "
        "tối đa 10⁻¹⁰. Bảng đối soát bằng công thức riêng đòi sai số tuyệt đối tối đa 10⁻⁷.",
        "",
        "Người bảo trì có thể chạy `python -m publication.evidence --write` để dựng lại "
        "`index.json` và trang này sau khi đối chiếu bằng chứng trong kho. "
        "Mọi kiểm tra dữ liệu hàng gốc phải chỉ rõ đường dẫn ZIP.",
        "",
        "## Điều cần đọc trước khi dùng kết quả",
        "",
        "Các lưu ý dưới đây tách kết quả gốc với [đính chính và hậu kiểm](../../research/ERRATA.md), "
        "[Studio](../../evidence/REPORT.md) và [Adaptive](../../adaptive/REPORT.md). "
        "Không dùng lượt đã xem làm xác nhận độc lập mới và không trộn thay đổi ở phiên bản sau vào bảng gốc.",
        "",
    ])
    for p in projects:
        lines.append(f"- **[{p['project']}](../../{p['warning_path']})** · {p['warning']}")
    return "\n".join(lines) + "\n"
