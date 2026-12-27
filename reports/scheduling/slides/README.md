# Khi nào nên xếp lại lịch liên hệ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[PowerPoint 10 trang](Scheduling_Brief.pptx) · [Nguồn dựng](build.mjs) · [Bảng đối chiếu 63 đề](../../../quality/scheduling_release/comparison.csv) · [Ba hồ sơ mẫu](../../../scheduling_app/examples/)

## Cách trình bày

Trong buổi phỏng vấn ngắn, dùng trang 2 để giải thích ràng buộc và cách tính điểm, trang 3–4 để bảo vệ lựa chọn v0, rồi trang 7–9 để đổi một tham số và đọc kết quả. Trang 5–6 dành cho câu hỏi về cận và chi phí chứng minh. Trang cuối dẫn tới ba hồ sơ có thể mở ngay. Mỗi trang có lời dẫn và vị trí nguồn trong phần ghi chú của PowerPoint.

Bộ này dùng nền xanh đậm, biểu trưng [Retail Decision Lab](../../../docs/mark.svg), chữ Segoe UI và tông xanh bạc hà của [bộ Điều phối](../../dispatch/slides/Dispatch_Brief.pptx). Hai biểu đồ trên trang 4 và 6 lưu số liệu trong bảng tính nhúng. Trong PowerPoint, chọn biểu đồ rồi chọn **Chart Design → Edit Data**. Các bảng trên trang 3, 8, 9, 10 dùng ô văn bản gốc của PowerPoint. Khi đổi dữ liệu nên sửa từ nguồn, dựng lại và đối chiếu cả ghi chú.

## Đọc đúng phạm vi

- [Hợp đồng](../../../dispatch/CONTRACT.md) quy định một người nhận tối đa một đề xuất. Giá trị ròng dự báo trong 30 ngày trừ phí đổi lịch là điểm để so sánh, tính bằng đồng. Quỹ giữ chỗ là giới hạn khả thi. Kết quả không đo doanh thu thực hay hiệu quả liên hệ thật.
- [Bảng tổng hợp](../../../quality/scheduling_release/summary.json) và [quy tắc ghép](../../../quality/scheduling_release/README.md) chỉ so trên cùng 63 đề. Nhóm 30 đề chiến dịch gồm 5 hạt × 3 cỡ × 2 trạng thái từ bộ sinh. Các đề cùng hạt có liên hệ. Trong 33 đề dựng tay, cả bốn phiên bản đều đạt tối ưu ở 10 đề `regional` và `shared` thuộc các hạt 7601–7605, tương ứng `source_row` 44–53. Không gộp tỷ lệ đạt tối ưu để suy ra hiệu quả triển khai. Các dòng 23 và 29 của trường `source_row` cho thấy khi nào v3 hơn v0. Các dòng 24 và 27 cho thấy lịch tìm được còn có thể cải thiện.
- [Báo cáo chứng thư](../../../quality/certificate_review/review.json) dùng lại 30 đề chiến dịch, mỗi đề có lịch v0 và v3. Có 60 lịch × 4 cách kiểm. Trang 6 chọn riêng đúng 4 lịch còn hở cận theo cách chuẩn ở hai đề đầu kỳ 7501 và 7503. So sánh 56 lịch còn lại giúp thấy ảnh hưởng của việc chọn sau khi biết kết quả. [Nhật ký](../../../research/certificate_engine/followup/timings.json) đo phần tạo và kiểm chứng thư, tách khỏi thời gian lập lịch trên trang 4.
- Ở chế độ `screen30`, trước hết thử bác bỏ phương án tăng ít nhất 1 đồng. Khi chưa kết luận, tìm tiếp với hạn mềm 30 giây. Bước kiểm nhanh (`screen`) khép cận cho 39/60 lịch, gồm cả 4 lịch chọn riêng sau khi xem kết quả chuẩn. Trong 21 lịch cần tìm tiếp trên cây (`tree`), 15 lịch đã tối ưu và 6 lịch tăng điểm trước khi khép cận. Nguồn dựng đọc từng bản ghi `rows[].modes.screen30` để phân loại theo `method`, `original` và `gain`, rồi kiểm `score` khớp `upper`.
- [Đo toàn lệnh](../../../scheduling_app/QA.md) có sáu cấu hình, mỗi cấu hình chạy một lượt. Bốn cấu hình minh họa chính gồm combined, exchange và cùng đề 13603 với hai hạn tìm thêm. Ba [hồ sơ đóng gói](../../../quality/scheduling_cli_review/evidence.json) là combined, exchange, open. Lượt 5 giây là phép thử bổ sung trên đề open. Kết quả sau này không sửa nhãn của hồ sơ ban đầu.
- [Kiểm giảm 1%](../../../quality/scheduling_cli_review/test_cli_review.py) có hàm `test_one_percent_on_identical_thousand_customer_source`. Dòng `generated.no_calls` trong bảng chứng cứ dùng cỡ 80. Trang 8 lấy kết quả đối chiếu trên cùng nguồn 1.000 mã của exchange và kiểm cả hai biến thể bằng lệnh dưới đây.

## Chạy thử tại thư mục gốc

Dùng môi trường dự án đã cài phụ thuộc. Nếu `.venv` ở thư mục khác, gán lại `$py` cho đúng. Các lệnh trên trang 9 giả định đã kích hoạt môi trường. Mỗi lần chạy cần thư mục đích mới.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -S -m quality.scheduling_release --check
& $py -B -S -m quality.scheduling_cli_review --check
& $py -B -S -m quality.certificate_review --check --followup

& $py -B -m scheduling_app run --out runs/combined
& $py -B -m scheduling_app run --scenario exchange --profile small --seed 13601 --out runs/pair
& $py -B -m scheduling_app run --scenario exchange --profile small --seed 13601 --budget-pct 99 --out runs/cash99
& $py -B -m scheduling_app run --scenario exchange --profile small --seed 13601 --capacity-pct 99 --out runs/cap99
& $py -B -m scheduling_app run --profile small --seed 13603 --seconds 0 --out runs/s0
& $py -B -m scheduling_app run --profile small --seed 13603 --seconds 5 --out runs/s5
foreach ($case in 'combined','pair','cash99','cap99','s0','s5') {
    & $py -B -S -m scheduling_app verify --input "runs/$case/result.json" --bundle
    Write-Output "$case $LASTEXITCODE"
}
```

Với lần dựng này, các mã thoát theo thứ tự là 0, 0, 0, 0, 3, 0 cho cả chạy và kiểm. Mã 3 giữ nguyên ý nghĩa lịch hợp lệ, còn hở cận. Mã 7 báo một bước tùy chọn hết thời gian. Mốc 5 giây áp dụng cho phần tìm dự phòng, thời gian toàn lệnh có thể lớn hơn. Nếu kết quả thay đổi theo tải máy, không cập nhật số cũ để khớp một lần đo mới. Hãy đối chiếu [hồ sơ mở](../../../scheduling_app/examples/open/) và mục `generated.closed` trước.

## Dựng lại bộ trình chiếu

Dùng Node.js 24, bộ công cụ Presentations với `container_tools`, Python của bộ công cụ để kiểm gói, môi trường Python dự án để kiểm bằng chứng và nguồn phụ thuộc Node có `@oai/artifact-tool`, `jszip`, `sharp`. Cần phông Segoe UI. Đặt `SKILL_DIR` thành thư mục Presentations chứa `container_tools`, `RUNTIME_NODE_MODULES` thành đường dẫn tuyệt đối tới thư mục `node_modules` tương ứng, `RUNTIME_NODE` và `RUNTIME_PYTHON` thành hai tệp thực thi của bộ công cụ. Không cần dùng Office để dựng tệp. Office dùng cho bước kiểm trình bày cuối.

```powershell
$env:LAB_PYTHON = (Resolve-Path $py).Path
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:VIPS_CONCURRENCY = "1"
$env:UV_THREADPOOL_SIZE = $env:RAYON_NUM_THREADS = "1"
$env:TMP_DIR = Join-Path $PWD ".cache/scheduling-slides"
New-Item -ItemType Directory -Path $env:TMP_DIR -Force | Out-Null
& $env:RUNTIME_NODE reports/scheduling/slides/build.mjs review01
```

Chọn tên lượt mới thay cho `review01` khi dựng tiếp. Chương trình từ chối thư mục lượt đã có. Nó kiểm ba gói bằng chứng, chạy sáu cấu hình, đối chiếu đầu vào và điểm, tạo PowerPoint cùng hai bảng tính nhúng rồi kiểm cấu trúc và hình học. Nếu dữ liệu hay mã thoát khác dự kiến, chương trình dừng để tránh tạo bản trình bày mâu thuẫn với nguồn. Bản dựng nằm trong `.cache/scheduling-slides/review01/output/Scheduling_Brief.pptx`. Xem `validation.json` và `content.json` cạnh thư mục `output`. Quy trình giữ nguyên bản bàn giao.

Có thể xuất từng trang bằng PowerPoint trên Windows để kiểm lại.

```powershell
$folder = Join-Path $env:TMP_DIR "review01"
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open((Join-Path $folder "output/Scheduling_Brief.pptx"),-1,0,0)
try {
    foreach ($slide in $deck.Slides) {
        $slide.Export((Join-Path $folder ("ppt"+$slide.SlideIndex+".png")),"PNG",1280,720)
    }
} finally {
    $deck.Close()
}
```

## Đối chiếu bản bàn giao

- PowerPoint trên Windows đã mở, xuất và kiểm tra trực quan từng trang ở 1280 × 720. Trên bản sao thử, đã sửa ô đầu và ô cuối ở cả bốn bảng, đổi dữ liệu nhúng của hai biểu đồ, dịch một thành phần bố cục chung, lưu và mở lại để kiểm tra.
- Đã so số trong hai bảng tính nhúng với dữ liệu biểu đồ và báo cáo gốc. Dữ liệu lưu tới mili giây, nhãn biểu đồ làm tròn hai chữ số thập phân theo thiết lập Office. Đã kiểm tra đủ 50 ý thuyết trình, nguồn và dòng cảnh báo trên 10 trang. Ba tệp `result.json` sinh lại của các ví dụ trùng từng byte với bản đóng gói.
- Chưa giải lại toàn bộ 63 đề bằng từng phiên bản, chưa đo lại tốc độ lịch sử, chưa kiểm giao diện bằng thao tác trình duyệt hay kiểm phần mềm trình chiếu ngoài PowerPoint. Bằng chứng nguồn và lệnh kiểm không chứng thực đồng hồ hay kết quả kinh doanh.
- SHA-256 của bản trình chiếu đã kiểm là `be6b7bae4db4d18694c0834899a28c5a5a121a91348ac3c2b3fab32e07b59671`. Dựng lại có thể thay đổi thuộc tính của gói, nên đối chiếu cả dữ liệu và ảnh.
