# Ba quyết định bán lẻ khi giả định thay đổi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bài trình chiếu PowerPoint](Stress_Brief.pptx) · [Nguồn dựng](build.mjs) · [Báo cáo đối chiếu](../../../quality/stress_release/README.md) · [Dữ liệu](../../../quality/stress_release/summary.json)

## Chọn cách trình bày

Khi trao đổi với người phụ trách bộ phận, dùng trang 2 để nêu điều kiện dừng. Chọn một câu hỏi ở trang 4, 5 hoặc 9, rồi kết thúc với phép kiểm đề xuất ở trang 10. Khi phỏng vấn kỹ thuật, mở phần ghi chú từng trang. Các ghi chú có câu hỏi dẫn dắt, cách tính và địa chỉ nguồn trong kho.

- **Trang 3–4, P02.** So phần lãi bỏ lỡ trên 1.000 hồ sơ trong 12 tháng. Trước khi mở trang 4, hỏi liệu có thể kết luận gói có lãi nếu đã biết tỷ lệ trả phí theo phân khúc. Hậu kiểm hạt 4620 giữ tỷ lệ từng phân khúc cho −322,09 nghìn đồng. Kết quả −803,46 ở ví dụ ban đầu chỉ giữ tỷ lệ chung. Trang 3 dùng các giá trị làm tròn đến hai chữ số thập phân. Ký hiệu thập phân trong biểu đồ phụ thuộc thiết lập của PowerPoint.
- **Trang 5–6, P03.** Khi cả hai lịch tái tục đều lỗ, đặt cạnh phương án không mời. Trang 5 cùng thưởng 20 điểm cơ bản năm. Trang 6 là hậu kiểm phí bù vốn ở kịch bản cơ sở trên lịch giữ cố định. Khi cả hai lịch được chọn thưởng 10, 20 hoặc 30 điểm, chênh lệch lãi bình quân đổi dấu ở khoảng **237,144499277 điểm cơ bản năm**. Tại mức phí 237,14 điểm, lịch theo ngày vẫn hơn lịch gộp 0,051599 nghìn đồng. Tại 237,15 điểm, lịch theo ngày kém 0,063084 nghìn đồng. Khoảng t 95% của hiệu chứa 0 trong dải phí xấp xỉ 157,67–355,01 điểm. Hai đầu dải đều đã làm tròn. Đây là hậu kiểm trên 30 danh mục, chưa đủ để đặt ngưỡng vận hành.
- **Trang 7–9, P13.** Phân biệt tỷ lệ số bó phục vụ trong một kỳ, xác suất một kỳ đạt chuẩn và mức phục vụ từng máy. Biểu đồ trang 7 so ba lịch trong chín lịch khi cầu còn 40%. Trên mẫu này, Premium có chi phí vận hành bình quân thấp nhất trong 7 lịch qua ngưỡng. Lịch đơn giản chỉ đạt 111/150 kỳ nên nằm ngoài nhóm đó. Tính Premium trừ lịch đơn giản trên cả 150 cặp, kể cả kỳ hụt, Premium chi thêm 1.320,67 nghìn đồng mỗi kỳ cho 180 máy trong 14 ngày. Tiền phạt hụt tồn cuối kỳ của Premium thấp hơn 149,76 nghìn đồng. Cộng cả phạt, Premium chi thêm 1.170,91 nghìn đồng. Trang 8 tách lịch đủ bằng chứng khỏi giới hạn khi biết trước cầu sau bốn ngày cố định. Trang 9 nêu kỳ thấp nhất và số kỳ có máy dưới 90%.

P02 và P03 dùng lại mẫu phát triển. Chỉ P13 có 150 hạt đánh giá riêng sau khóa, vẫn trong cùng mô hình giả lập. Các khoảng t 95% trong ghi chú mô tả hiệu theo cặp. Không cộng tiền của ba bài, không suy ra hiệu quả ngoài mô phỏng.

## Bằng chứng và cách kiểm

Chạy từ gốc kho trong môi trường dự án. Nếu worktree dùng chung môi trường với kho chính, đặt `LAB_PYTHON` trỏ tới trình thông dịch của môi trường đó.

```powershell
if (-not $env:LAB_PYTHON) { $env:LAB_PYTHON = (Resolve-Path .venv/Scripts/python.exe).Path }
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = '1'
& $env:LAB_PYTHON -B -X utf8 -m quality.stress_release check
& $env:LAB_PYTHON -B -X utf8 -m quality.stress_claims --check
& $env:LAB_PYTHON -B -X utf8 -m pytest -q -p no:cacheprovider quality/stress_claims quality/stress_release
Get-FileHash -Algorithm SHA256 reports/stress/slides/Stress_Brief.pptx
```

Lệnh kiểm dựng lại tổng hợp từ 30 tệp đã gắn dấu. Đã đối chiếu với [P02](../../../research/menu_stress/README.md), [kiểm P02](../../../quality/menu_review/README.md), [P03](../../../research/funding_stress/README.md), [kiểm P03](../../../quality/funding_review/README.md), [P13](../../../research/service_level/README.md) và [kiểm P13](../../../quality/service_review/README.md). [Bộ đối chiếu](../../../quality/stress_claims/README.md) kiểm thêm báo cáo Word, PowerPoint và web. Cả hai nhóm có 36 kiểm thử, đều đạt. Cần Node.js để kiểm phần web. Phần trình bày không chạy lại bộ giải hoặc sinh dữ liệu.

Bản bàn giao có SHA-256 `39f9fd0a44a7b84425a134a7661463043d8b55698653cc1fdd036d906709b58e`. Kiểm tra cấu trúc và bố cục không báo lỗi. Đã xuất và xem cả 10 trang trong PowerPoint 16.0 trên Windows ở 1.280 × 720. Khi so với bản trước, chỉ ảnh trang 6 và 7 thay đổi. Đã kiểm 5 bảng, 2 biểu đồ kèm bảng tính nhúng và đối chiếu 38 ý trong ghi chú cùng các nguồn với bản dựng. Trên hai bản sao riêng, đã sửa hai ô mỗi bảng, thay số liệu và đổi kích thước từng biểu đồ rồi lưu, mở lại để kiểm. Chưa thử trên máy thiếu Segoe UI hoặc phần mềm trình chiếu khác.

## Dựng lại

Giữ bảng màu xanh đậm, xanh bạc hà, Segoe UI, bố cục tiêu đề, bảng và chân nguồn theo [bộ Điều phối](../../dispatch/slides/Dispatch_Brief.pptx). Mã dựng kế thừa các hàm định dạng và xuất tệp từ [nguồn của bộ Điều phối](../../dispatch/slides/build.mjs), dùng [biểu trưng dự án](../../../docs/mark.svg). Cần bộ Presentations 26.1221.11919 có `container_tools`, Node.js và Python đi kèm, các gói `@oai/artifact-tool`, `sharp`, `jszip`. Không cần cài môi trường dựng để mở PPTX.

Đặt `SKILL_DIR`, `RUNTIME_NODE`, `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON` theo môi trường công cụ và thêm thư mục chương trình đi kèm vào PATH. Chạy tiếp sau khối kiểm trên. Giữ bản PowerPoint hiện có tại đường dẫn gốc để đối chiếu trang bìa. Dùng thư mục trống cho mỗi lượt.

```powershell
$env:TMP_DIR = Join-Path $PWD '.cache/stress-slides-rebuild'
$env:VIPS_CONCURRENCY = $env:RAYON_NUM_THREADS = $env:UV_THREADPOOL_SIZE = '1'
if (Test-Path -LiteralPath $env:TMP_DIR) { throw 'Hãy dùng thư mục mới' }
New-Item -ItemType Directory -Path $env:TMP_DIR | Out-Null
$link = Join-Path $env:TMP_DIR 'node_modules'
New-Item -ItemType Junction -Path $link -Target $env:RUNTIME_NODE_MODULES -ErrorAction Stop | Out-Null
try {
    $entry = Join-Path $env:TMP_DIR 'build.mjs'
    Copy-Item -LiteralPath 'reports/stress/slides/build.mjs' -Destination $entry
    & $env:RUNTIME_NODE --check $entry
    if ($LASTEXITCODE) { throw 'Lỗi cú pháp' }
    & $env:RUNTIME_NODE $entry run01
    if ($LASTEXITCODE) { throw 'Dựng hoặc kiểm không đạt' }
} finally {
    $item = Get-Item -LiteralPath $link
    if ($item.LinkType -eq 'Junction' -and $item.FullName -eq [IO.Path]::GetFullPath($link) -and
        [IO.Path]::GetFullPath([string]$item.Target) -eq [IO.Path]::GetFullPath($env:RUNTIME_NODE_MODULES)) {
        [IO.Directory]::Delete($item.FullName, $false)
    }
}
```

Xem `run01/output/Stress_Brief.pptx`, `validation.json`, `content.json` và các ảnh `slide-01.png` đến `slide-10.png` trong thư mục dựng. Dấu tệp có thể đổi do siêu dữ liệu. Khi đổi số, kiểm lại câu chữ, bảng và ghi chú vì chúng không tự liên kết với biểu đồ.
