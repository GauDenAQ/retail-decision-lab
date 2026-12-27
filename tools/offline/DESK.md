# Bàn điều phối ngoại tuyến 2.2

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Mở trong phòng họp.** Giải nén toàn bộ `Lab-offline-v2.2.zip`. Mở `desk/index.html` bằng trình duyệt hiện đại có JavaScript. Cũng có thể mở `index.html` rồi chọn **Studio → Điều phối**. Giữ nguyên cây thư mục để chuyển giữa năm trang. Chỉ cần trình duyệt để sử dụng các mẫu.

## Thử một quyết định

1. Tại hạt 3701, mở **Ba thay đổi cùng lúc**. Dùng quỹ còn lại, số nhân viên có mặt và số khách rút đồng ý để mô tả những gì đã đổi so với lịch ban đầu.
2. So sánh **Lập từ đầu** và **Tính phí khi xếp**. Mở **Phép tính và cận**, phân biệt chi phí điều chỉnh với số tiền giữ chỗ. Đơn vị là đồng cho kỳ mô phỏng 30 ngày. Cận trên chỉ áp dụng cho điểm dự báo.
3. Kiểm tra một nhân viên hoặc lọc theo nhóm thay đổi. CSV xuất toàn bộ hàng thỏa bộ lọc của lịch đang xem, kể cả hàng ở trang kế tiếp.
4. Giải thích lựa chọn trước khi xác nhận. Nếu thiếu căn cứ, chọn **Tạm dừng**, ghi một trong bốn lý do rồi xác nhận. Quyết định tạm dừng không nhận điểm vì chưa mô hình hóa chi phí chờ.
5. Sau xác nhận, đối chiếu lợi ích gộp, thực chi và phí thay đổi của sáu phương án. Tải hồ sơ JSON để lưu trước khi đổi tình huống. `choice` là quyết định đã chốt hoặc mã lý do tạm dừng. `viewed` là lịch đang xem, cũng là tên phương án trong tên tệp tải xuống. Có thể xem lịch khác sau chốt mà không thay quyết định.
6. Mở lượt khác cùng hạt để thử thay đổi riêng lẻ. Ba hạt 3701, 3702, 3703 với bốn tình huống cho 12 hồ sơ, mỗi hồ sơ có 1.000 khách giả lập, tám nhân viên và sáu lịch. Cùng hạt dùng cùng lịch ban đầu.

Bàn đọc dữ liệu tính sẵn trong HTML. Mỗi lượt bắt đầu với lịch và điểm kế hoạch. Hàm đọc dữ liệu cuối kỳ chỉ phân tích chuỗi JSON của đúng lượt khi người dùng xác nhận. Đổi lượt sẽ xóa kết quả cũ trên màn hình. Người xem mã nguồn có thể đọc các chuỗi này. Cơ chế ẩn kết quả chỉ phù hợp với bài tập. Trước khi chốt, JSON không có kết quả cuối kỳ. Đổi trang, mở mẫu khác hoặc nạp lại trang sẽ mất trạng thái nếu chưa xuất hồ sơ.

Không có nhật ký máy chủ, tạo hạt tùy ý, nhập danh sách thật, liên hệ khách hàng hoặc phê duyệt nghiệp vụ. Không chạy bộ giải mới trong trang Bàn. Mã kiểm trong trình duyệt rà nguồn lực, quyền liên hệ và số học của hàng được trình bày. Việc tính lại cận và khoản chi cần dữ liệu nguồn giả lập cùng Python. Xem [phạm vi kiểm](../../desk/AUDIT.md). Bàn không có liên kết ngoài. Trang Độ bền kế thừa từ 2.1 vẫn có tham chiếu GitHub và liên kết web, chỉ nên mở khi có mạng.

## Dựng lại

Từ gốc kho mã, chạy trong PowerShell. Mã dựng và kiểm ZIP dùng thư viện chuẩn Python. Các thử nghiệm tái tạo dữ liệu và kiểm ứng dụng dùng môi trường dự án. Không cần chạy máy chủ hoặc cài tiện ích trình duyệt.

```powershell
.venv/Scripts/python.exe -B -m tools.portable_desk --out .cache/Lab-offline-v2.2.zip
.venv/Scripts/python.exe -B -m tools.portable_desk --out .cache/Lab-offline-v2.2.zip --check
Get-FileHash -LiteralPath .cache/Lab-offline-v2.2.zip -Algorithm SHA256
```

Lệnh đầu ghi tệp sau khi kiểm tra nội dung. Lệnh có `--check` chỉ đọc ZIP và so sánh với bản dựng lại từ nguồn hiện tại, gồm danh sách, từng byte nội dung, siêu dữ liệu và phần cuối ZIP. Cách nén có thể khác giữa các phiên bản thư viện. Với bản được chuyển từ máy khác, đối chiếu dấu của ZIP với mốc đáng tin cậy cùng phiên bản. `SHA256SUMS.txt` đối chiếu từng tệp đã giải nén, trừ chính nó.

[portable_desk.py](../portable_desk.py) lấy 54 tệp của [bản 2.1](../portable_adaptive.py) và kiểm dấu bảng kê. Bản mới thêm một trang, gắn liên kết từ Studio, cập nhật hướng dẫn và tạo lại bảng kê. Kiểm bốn tệp HTML, CSS, JavaScript của Bàn cùng danh mục 24 tệp mẫu theo UTF-8 và xuống dòng LF. Khi nguồn thay đổi, phải kiểm nguồn mới và xem lại các đoạn thay thế trước khi cập nhật dấu. Dữ liệu, hai khối mã, biểu tượng và kiểu trình bày đều nằm trong HTML. Chính sách nội dung chỉ cho phép chạy hai khối mã khớp SHA-256 và chặn kết nối dữ liệu. Dấu kiểm không thay thế việc xác định nguồn phát hành đáng tin cậy.

## Xác minh

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv/Scripts/python.exe -B -m desk.examples
.venv/Scripts/python.exe -B -m pytest tools/offline -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m tools.portable_adaptive --out .cache/Lab-offline-v2.1.zip --check
```

Mốc kiểm trên Windows, Python 3.10.7 và Node.js 24.11.1, các lệnh trên thoát 0. Lệnh cuối dùng khi có sẵn ZIP 2.1.

| Hạng mục | Bằng chứng |
|---|---|
| Mẫu tính lại bằng Python | Đủ 12 đề cùng 12 bộ kết quả khớp nguồn |
| Bộ kiểm ngoại tuyến | 92 phép thử qua, gồm 47 phép thử của Bàn |
| JavaScript trong ZIP | 72 cách chọn lịch, 48 cách tạm dừng, 0 lần gọi các API mạng đã theo dõi |
| ZIP 2.2 | 55 tệp, 966.369 byte, SHA-256 `7ecee9b5f02365ea312997edfe5495cdbb91c3deb6c553b8c0504c20082f9635` |
| ZIP 2.1 giữ nguyên | 54 tệp, 877.837 byte, SHA-256 `d628a8acbc7a7c2d5620041b22d7d95e11dfbd848aa751d21d47ec0fd0108da6` |

[test_desk.py](test_desk.py) thử sửa nguồn, đổi bộ kết quả, sửa dấu chính sách, chèn liên kết ngoài, mất đường dẫn và thêm byte vào ZIP. [desk_behavior.cjs](desk_behavior.cjs) chạy mã đã đóng gói với mô hình DOM tối giản, kiểm dữ liệu thực sự được phân tích trước và sau khi xác nhận, lý do trống, hủy, nhấn lặp, đổi lịch xem, đổi lượt và nội dung CSV/JSON. Nếu thiếu Node, pytest bỏ qua phép kiểm hành vi. Kiểm bằng Node không đánh giá bố cục, thao tác bàn phím, chính sách tải tệp và khả năng hiển thị trên từng trình duyệt. Phần bàn giao này chưa kiểm trực quan trong trình duyệt.
