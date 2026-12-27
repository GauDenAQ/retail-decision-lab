# Retail Decision Lab v2.2 · Điều phối lại trước khi thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Mở bài trình chiếu](Dispatch_Brief.pptx) · [Mã dựng](build.mjs) · [Mã đối chiếu số liệu và tệp](verify.py)

## Dùng khi thuyết trình

Dừng ở trang 4. Mời người nghe chọn một trong hai lịch hoặc tạm dừng và ghi lý do trước khi sang trang 5. Nếu dùng [Bàn điều phối](../../../desk/README.md), chọn danh mục 3701 và biến động **Kết hợp**. Bản trình chiếu có sẵn các trang sau nên thao tác dừng chỉ phục vụ giảng dạy. Chính ứng dụng mới tách việc xem kết quả khỏi thao tác lựa chọn.

- Trang 2–5 phân biệt chi phí đổi lịch, khoản giữ chỗ và tiền thực chi. Ca 3701 dùng để diễn tập và nằm ngoài tập 100 danh mục. Danh sách chặn gồm 60 mã chọn từ toàn bộ 1.000 khách. Có 52 khách từng đồng ý liên hệ và 8 khách chưa đồng ý. Trong 52 khách từng đồng ý, 16 người có lịch nên buộc hủy, 36 người ngoài lịch. Tổng số mã ngoài lịch là 44. Xem [quy tắc chọn](../../../dispatch/PROTOCOL.md) và [bộ sinh](../../../dispatch/market.py).
- Trang 6–9 dùng ví dụ hai khách để chứng minh tối ưu rồi quay về ca lớn. Cận trên giới hạn điểm dự báo. Lịch còn cách cận 48 đồng chưa có chứng minh tối ưu tuyệt đối.
- Trang 10–14 giải thích đơn vị mẫu, trường hợp thua và độ nhạy khi đổi phí trên lịch giữ nguyên. Trung bình dương không bảo đảm từng lịch có lợi.
- Trang 15–16 phục vụ phản biện và trình bày năng lực cá nhân. Nêu rõ phần mình thực hiện, sự phụ thuộc vào mô hình chi phí và lý do có thể tạm dừng.

Mỗi trang có ghi chú thuyết trình và nguồn. Có thể sửa trực tiếp 11 bảng và dữ liệu của 3 biểu đồ PowerPoint ở các trang 9, 11, 12. Khi thay dữ kiện để dùng lại, hãy sửa ở mã nguồn, kiểm tra cả lời diễn giải rồi dựng lại. Các câu kết luận và bảng không tự cập nhật theo biểu đồ.

## Kiểm bản đã giao

Chạy từ thư mục gốc, dùng môi trường Python 3.10 của dự án có SciPy. Không bật `-O`. Lệnh thành công trả mã 0 và `verified` bằng `true`.

```powershell
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.venv/Scripts/python.exe -B -X utf8 reports/dispatch/slides/verify.py
```

Chương trình tạo lại quyền liên hệ ban đầu từ danh mục 3701 và bốn danh sách chặn, kiểm các giao với lịch gốc, đọc lại hai tệp ví dụ của bàn điều phối, đếm thay đổi của sáu lịch, soát giới hạn và tính lại các khoản tiền. Với [bảng quan sát](../../../dispatch/evidence/observations.csv), chương trình kiểm SHA-256 sau khi chuẩn hóa CRLF về LF, kiểm đủ 2.400 dòng, chọn lại đối chứng từ điểm dự báo, gộp bốn tình huống mỗi danh mục rồi tính khoảng t. Chương trình mở lại PPTX để đối chiếu các số chính, cấu trúc ghi chú, bảng, biểu đồ và dữ liệu trong từng XLSX nhúng. Khi cung cấp thêm `content.json`, chương trình so cả văn bản ghi chú và mọi ô bảng với nội dung dự kiến.

## Dựng lại từ nguồn

Bản này dùng Node.js 24.24.0 với `@oai/artifact-tool` 2.8.268, `sharp` 0.35.6, `jszip` 3.10.1, phông Segoe UI và bộ công cụ Presentations 26.1221.11919. Môi trường dựng cần các công cụ đi kèm, không được phân phối trong kho. Để chỉ đọc hoặc kiểm tệp đã giao, không cần môi trường dựng.

Trên Windows, đặt `SKILL_DIR` trỏ đến thư mục Presentations có `container_tools`, `RUNTIME_NODE` và `RUNTIME_PYTHON` đến hai tệp thực thi của bộ công cụ, `RUNTIME_NODE_MODULES` đến thư mục gói Node tương ứng. Dùng PATH của bộ công cụ. Dưới đây là một lần dựng riêng trong thư mục trống, không ghi vào bản bàn giao.

```powershell
$env:TMP_DIR = Join-Path $PWD '.cache/dispatch-slides/rebuild01'
if (Test-Path -LiteralPath $env:TMP_DIR) { throw 'Chọn thư mục mới' }
New-Item -ItemType Directory -Path $env:TMP_DIR | Out-Null
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:VIPS_CONCURRENCY = $env:RAYON_NUM_THREADS = $env:UV_THREADPOOL_SIZE = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$link = Join-Path $env:TMP_DIR 'node_modules'
New-Item -ItemType Junction -Path $link -Target $env:RUNTIME_NODE_MODULES -ErrorAction Stop | Out-Null
try {
    $entry = Join-Path $env:TMP_DIR 'build.mjs'
    Copy-Item -LiteralPath 'reports/dispatch/slides/build.mjs' -Destination $entry
    & $env:RUNTIME_NODE --check $entry
    if ($LASTEXITCODE) { throw 'Lỗi cú pháp' }
    & $env:RUNTIME_NODE $entry run01
    if ($LASTEXITCODE) { throw 'Lỗi dựng hoặc kiểm bố cục' }
    $qa = Join-Path $env:TMP_DIR 'run01'
    .venv/Scripts/python.exe -B -X utf8 reports/dispatch/slides/verify.py "$qa/output/Dispatch_Brief.pptx" "$qa/content.json"
    if ($LASTEXITCODE) { throw 'Lỗi kiểm số liệu' }
} finally {
    $item = Get-Item -LiteralPath $link
    if ($item.LinkType -eq 'Junction' -and $item.FullName -eq $link -and
        [IO.Path]::GetFullPath([string]$item.Target) -eq [IO.Path]::GetFullPath($env:RUNTIME_NODE_MODULES)) {
        [IO.Directory]::Delete($link, $false)
    }
}
```

Xem lại `validation.json` và từng ảnh `slide-01.png` đến `slide-16.png` của lần dựng mới. Lần xuất lại có thể khác từng byte do metadata. So sánh số liệu, ghi chú và ảnh hiển thị. Bản đã giao có SHA-256 `9b3e3af82706ebcfe94fde23089392867c09b8918842cdd47e02a3ce2ea20bef`.

## Phạm vi bằng chứng

- [Quy tắc](../../../dispatch/CONTRACT.md), [thuật toán](../../../dispatch/ALGORITHM.md), [giao thức](../../../dispatch/PROTOCOL.md) và [báo cáo](../../../dispatch/evidence/REPORT.md) quy định phép so sánh.
- [Kiểm lịch](../../../quality/replan/README.md) và [kiểm bằng R](../../../quality/dispatch_stats/README.md) cung cấp các kết quả kiểm riêng. Mã đối chiếu của bài trình chiếu không thay thế kiểm chứng bộ giải hay tự chạy lại R.
- Hình thức kế thừa màu xanh đậm, xanh bạc hà và cách trình bày nguồn của [bộ trình chiếu dự án](../../source/slides/build.mjs), dùng [biểu trưng dự án](../../../docs/mark.svg).

## Kiểm tra trên Microsoft PowerPoint

Đã mở lại bản giao bằng Microsoft PowerPoint 16.0 trên Windows và xem đủ 16 ảnh 1.280 × 720. So với bản trước, nội dung hiển thị thay đổi ở các trang 1, 2, 3, 8, 10, 12 và 16. Chín ảnh còn lại khớp từng byte. Ghi chú trang 15 làm rõ chi phí do hủy việc. Đã đối chiếu 11 bảng, 3 biểu đồ và các bảng tính nhúng. Trên bản sao, đã sửa ô đầu và ô cuối phần dữ liệu của cả 11 bảng, lưu rồi mở lại. Cả 22 ô giữ thay đổi. Bản giao không chứa dữ liệu thử.

Mã kiểm trả 0 cho bản mới và loại bản cũ do diễn giải sai quyền liên hệ. Không phát hiện khung chữ có nội dung cao hơn khung quá 3 điểm hoặc nhãn bị cắt. Trình xem khác và máy thiếu phông có thể hiển thị khác.
