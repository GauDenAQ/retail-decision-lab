# P10 · Chi phí giữ chân khách hàng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Mở bài trình chiếu](Impact_Brief.pptx) · [Biên bản kiểm](QA.md) · [Mã dựng](build.mjs) · [Đối chiếu](verify.py) · [Thử chỉnh sửa](edit_test.mjs)

## Diễn tập với hội đồng

- Trang 2–6 đặt câu hỏi có nên thay T bằng R, tách nguy cơ rời đi khỏi phần xác suất thay đổi nhờ hỗ trợ. Ngân sách danh mục tách khỏi ngân sách đo lường. Mốc kết quả là còn hoạt động ở cả ngày 60 và ngày 90.
- Dừng ở trang 7. Trong [bài thực hành P10](../../../docs/impact/index.html) chọn 8801 và **Về quỹ gốc**. Yêu cầu người nghe giải thích quyết định trước khi bấm **Chốt và xem kết quả**. Sau đó chuyển qua trang 8. Ca 8801 thuộc tập phát triển. Nếu mở phiên bản web cục bộ, hãy phục vụ thư mục `docs` bằng HTTP để ứng dụng tải hai tệp ví dụ.
- Trang 9–14 dùng tập xác nhận riêng. Giữ chiều **R trừ T**, so từng cặp trước khi làm tròn. Tại trang 10, trừ hai số đã làm tròn có thể lệch 0,01 nghìn đồng. Giá trị theo xác suất ẩn chỉ biết trong mô phỏng. IPW đặt trọng số theo nghịch đảo xác suất phân công. AIPW bổ sung dự báo phụ và hiệu chỉnh phần dư. Cả hai khoảng từ nhật ký đều chứa 0.
- Trang 15–16 giới hạn bằng chứng và nêu đề xuất cho nghiên cứu tiếp. T là đối chứng kỹ thuật. Không có khuyến nghị triển khai thật.

## Tra nguồn

| Trang | Tệp có thể mở từ kho |
|---|---|
| 1–6 | [Giao thức](../../../research/uplift/PROTOCOL.md), [cách học](../../../research/uplift/learn.py), [phân bổ](../../../research/uplift/allocate.py), [phạm vi P10](../../../research/uplift/README.md) |
| 4, 7–8 | [Dự báo trước chốt](../../../docs/impact/examples/8801.json), [kết quả](../../../docs/impact/examples/8801-outcomes.json), [bộ giải của ứng dụng](../../../docs/impact/solver.js), [cách hiển thị](../../../docs/impact/app.js), [mốc phát triển](../../../research/uplift/development.jsonl) |
| 9–14 | [1.500 dòng điểm](../../../research/uplift/confirmation.csv), [100 bộ quyết định](../../../research/uplift/confirmation.jsonl), [tổng hợp](../../../research/uplift/confirmation.json), [IPW và AIPW](../../../research/uplift/off_policy.py), [kết quả đối chiếu](../../../quality/uplift_confirmation/results.json) |
| 15–16 | [Kiểm riêng](../../../quality/uplift_confirmation/README.md), [phạm vi](../../../quality/uplift_confirmation/SCOPE.md), [phát lại trên Windows](../../../quality/impact/REPLAY.md) |

Bài dùng [biểu trưng dự án](../../../docs/mark.svg), kế thừa màu xanh đậm và bạc hà, Segoe UI, kiểu bảng, chân trang và cách đóng gói từ [bài điều phối](../../dispatch/slides/build.mjs). Mã dựng của P10 tự chứa phần trình bày. Không cần tải hình hay lấy dữ liệu từ mạng. Đường dẫn trong ghi chú tính từ gốc kho. Các liên kết tương đối trong bảng trên đã được kiểm tại bản nguồn.

## Kiểm nhanh

Từ gốc kho với Python 3.10, dùng thư viện chuẩn. Không chạy với `-O`. Mã 0 và `verified` bằng `true` là đạt. Mã khác 0 là cần kiểm nguồn hoặc tệp.

```powershell
python -B -X utf8 reports/impact/slides/verify.py
```

## Dựng và thử chỉnh sửa trên bản sao

Cần công cụ Presentations 26.1221.11919, Node.js 24.24.0, `@oai/artifact-tool` 2.8.268, `sharp` 0.35.6, `jszip` 3.10.1 và Segoe UI. Đây là môi trường dùng để dựng, không phân phối kèm kho. Windows cần đặt `SKILL_DIR` là thư mục Presentations chứa `container_tools`, `RUNTIME_NODE` và `RUNTIME_PYTHON` trỏ đến hai tệp thực thi đi kèm, `RUNTIME_NODE_MODULES` trỏ đến thư mục gói Node. Dùng PATH của bộ công cụ và đặt `LAB_PYTHON` trỏ tới Python của dự án. `TMP_DIR` phải là đường dẫn tuyệt đối đến một thư mục QA **mới** chưa tồn tại ở nơi được phép ghi. Từ gốc kho, chạy lần lượt các lệnh sau.

```powershell
$ErrorActionPreference = 'Stop'
if (-not $env:TMP_DIR -or (Test-Path -LiteralPath $env:TMP_DIR)) { throw 'Chọn thư mục QA mới' }
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = '1'
$env:VIPS_CONCURRENCY = $env:RAYON_NUM_THREADS = $env:UV_THREADPOOL_SIZE = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
New-Item -ItemType Directory -Path $env:TMP_DIR | Out-Null
$link = Join-Path $env:TMP_DIR 'node_modules'
New-Item -ItemType Junction -Path $link -Target $env:RUNTIME_NODE_MODULES | Out-Null
try {
    foreach ($file in ('build.mjs','edit_test.mjs')) {
        $src = Join-Path 'reports/impact/slides' $file
        & $env:RUNTIME_NODE --check $src
        if ($LASTEXITCODE) { throw 'Sai cú pháp' }
        Copy-Item -LiteralPath $src -Destination $env:TMP_DIR
    }
    & $env:RUNTIME_NODE "$env:TMP_DIR/build.mjs" render01
    if ($LASTEXITCODE) { throw 'Lỗi dựng' }
    $qa = Join-Path $env:TMP_DIR 'render01'
    $deck = Join-Path $qa 'output/Impact_Brief.pptx'
    & $env:LAB_PYTHON -B -X utf8 reports/impact/slides/verify.py $deck "$qa/content.json"
    if ($LASTEXITCODE) { throw 'Lỗi đối chiếu' }
    & $env:RUNTIME_NODE "$env:TMP_DIR/edit_test.mjs" $deck changes01
    if ($LASTEXITCODE) { throw 'Lỗi sửa bản sao' }
} finally {
    $item = Get-Item -LiteralPath $link
    if ($item.LinkType -eq 'Junction' -and $item.FullName -eq $link -and
        [IO.Path]::GetFullPath([string]$item.Target) -eq [IO.Path]::GetFullPath($env:RUNTIME_NODE_MODULES)) {
        [IO.Directory]::Delete($link, $false)
    }
}
```

Mở `render01/validation.json` và xem từng ảnh `slide-01.png` đến `slide-16.png`. `render01/output` chứa bản đã kiểm. `changes01` chỉ dùng thử chỉnh sửa, có số liệu cố ý làm sai. Lệnh không thay bài đã giao. Tệp mới dựng có thể khác từng byte do thông tin đóng gói. Khi thay đổi giả định hoặc dữ liệu, kiểm lại lời dẫn và các tiêu đề dựa trên số liệu. Bảng trình chiếu và lời diễn giải không tự thay đổi theo Excel.
