# Đổi lịch khi có người nghỉ giữa ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[PowerPoint 16 trang](Shift_Brief.pptx) · [Bản đồ nguồn từng trang](manifest.json) · [Giao thức](../../../research/shift_assignment/PROTOCOL.md) · [Kiểm chéo](../../../quality/shift_review/README.md)

## Trình bày và phản biện

- Trình bày ngắn bằng trang 2, 3, 5, 9, 10, 11 và 16. Trước khi mở kết quả ở trang 5, đề nghị người nghe chọn việc nào làm trước. Hỏi liệu có thể dùng số phút thực của việc chưa nhận để thay đổi quyết định hay không.
- Khi thảo luận kỹ thuật, xem trang 4–8 và 12–15. Mỗi trang có ghi chú người nói, câu hỏi hoặc lời giải thích và vị trí chứng cứ. Trang 4 dùng cách gọi của [giao diện](../../../docs/shift/index.html). Lịch theo hạn hẹn là `reference`, lập theo thời lượng danh nghĩa. Lịch theo thời lượng là `candidate`, tìm cách tăng kỳ vọng khi thời lượng biến động.
- Trang 6 phân biệt điểm danh nghĩa và kỳ vọng phần chưa bắt đầu với điểm toàn ca. Ở ca 19730 có người nghỉ, cả `reference` và `screen` chạm cận 2.037.058 đồng. Hai dòng ghi cùng một lịch, kiểm cả thứ tự lẫn hàng chờ. Mức chênh kỳ vọng trên trang dùng [số trước khi làm tròn từng lịch](../../../quality/shift_review/findings.json). Trừ hai số đã làm tròn từng ca rồi lấy trung bình có thể cho kết quả khác vài xu mô phỏng.
- Khoảng t 95% ở trang 2 và 12 chỉ mô tả 30 hiệu theo ca. Hệ số t với 29 bậc tự do xấp xỉ 2,04523. Giá trị dùng khi tính là 2,045229642132703. Trang 12 làm tròn hai đầu khoảng đến đồng. Không gộp bốn tình huống thành 120 ca độc lập, không dùng làm xác nhận ngoài mẫu.
- Trang 10–11 và 13 là [phân tích sau quan sát](../../../research/shift_assignment/posthoc/README.md). Ngưỡng 12.967 đồng áp dụng cả hủy lẫn bắt đầu trễ trên 30 phút. Ngưỡng 12.173 đồng chỉ tính hẹn đã phục vụ trễ trên 30 phút. Cả hai là mức nguyên đầu tiên đảo dấu khi giữ nguyên lịch. Trang 15 dùng [phép kiểm lặp riêng](../../../research/shift_assignment/reliability/README.md) trên các ca đã chạm giới hạn tính toán. Không suy ra tần suất thay lịch trên ca mới.

## Đối chiếu bằng chứng

Từ gốc kho với Python trong môi trường dự án, chạy các lệnh sau. Hai lệnh `--case` dùng bản ghi đã lưu. Lệnh `verify.py` đọc lại tệp trình bày cùng các dấu nguồn trong manifest.

```text
python -B -X utf8 -m quality.shift_review --check
python -B -X utf8 -m quality.shift_review --case 19727 absence
python -B -X utf8 -m quality.shift_review --case 19721 cluster
python -B -X utf8 -m research.shift_assignment.reliability.study
python -B -X utf8 -m pytest -q -p no:cacheprovider research/shift_assignment/test_shift.py
python -B -X utf8 reports/shift/slides/verify.py
```

[Trình dựng](build.mjs) kế thừa bố cục, biểu trưng và tông màu của [bộ lập lịch P01](../../scheduling/slides/Scheduling_Brief.pptx). [Chương trình đối chiếu](evidence.py) cộng lại sổ, kiểm cặp chậm, liệt kê ví dụ hai việc và chấm lại lịch lặp thứ tư. [Trình đọc lại](verify.py) đối chiếu lời dẫn, ô bảng, nhãn và số trên biểu đồ với bảng tính nhúng. Bản đồ nguồn chứa dấu SHA-256 chuẩn hóa LF cho văn bản và giữ nguyên byte ZIP. Nếu có thay đổi nguồn, kiểm lại sự khác biệt trước khi dựng bản mới.

## Dựng lại ở thư mục tạm

Cần Python của dự án với các phụ thuộc đã khóa, bộ công cụ trình bày cục bộ có Node.js, `@oai/artifact-tool`, `jszip`, `sharp` và các tiện ích kiểm tệp trong `container_tools`. Đặt biến `SKILL_DIR` trỏ tới thư mục chứa `container_tools`, `RUNTIME_NODE` và `RUNTIME_PYTHON` tới hai trình chạy đi kèm, `RUNTIME_NODE_MODULES` tới thư mục gói Node đi kèm. Dùng phông Segoe UI. Không cần gọi dịch vụ mạng để dựng. Từ gốc kho, chọn một mã phiên chưa tồn tại.

```powershell
$env:LAB_PYTHON = (Get-Command python).Source
$env:TMP_DIR = Join-Path $PWD '.cache/shift-slides'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = '1'
New-Item -Type Directory -Force -Path $env:TMP_DIR | Out-Null
$rev = 'review01'
& $env:RUNTIME_NODE --check reports/shift/slides/build.mjs
& $env:RUNTIME_NODE reports/shift/slides/build.mjs $rev
& $env:LAB_PYTHON -B -X utf8 reports/shift/slides/verify.py "$env:TMP_DIR/$rev"
```

Bản mới nằm trong `output` bên dưới mã phiên. Mỗi lần dựng tạo tệp mới, không thay bản đã lưu. Dùng PowerPoint mở tệp, xuất PNG ở 1280 × 720 và soát từng trang trước khi thay bản trình bày. Bảng ở 9 trang dùng ô gốc. Các biểu đồ ở trang 5, 8 và 10 có bảng tính nhúng kèm nguồn. Chọn biểu đồ rồi dùng **Chart Design → Edit Data** trên bản sao để kiểm. Dấu thập phân trên nhãn biểu đồ có thể phụ thuộc thiết lập Office. Không tự cập nhật lời giải thích và ghi chú khi sửa số trên biểu đồ.
