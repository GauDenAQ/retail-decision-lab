# RDL-56 · Biên bản P06

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã đối chiếu mô hình gốc, quy tắc kiểm, tài liệu P06 và nguồn công khai. [Giao thức](PROTOCOL.md) đã ghi trước khi chạy. Chỉ dùng dãy phát triển cho phép và ví dụ nhỏ. Giữ riêng chấm một kỳ của V1 với chấm lại chính sách đó trong thế giới nhiều kỳ.


## Mốc 2 · Quét phát triển

Đã chạy trọn bộ 30 hạt phát triển với 4 tình huống và 9 lịch, 120 hồ sơ qua sổ độc lập. 47 ca kiểm thử đầu đạt. Trên 30 hạt V1 đều chọn đúng chính sách phẳng hiệu chỉnh. Trong mô phỏng mới, hiệu lợi nhuận trung bình gốc dương nhưng khoảng t mô tả chứa 0. Đảo chiều có kết quả bất lợi. Chưa ấn định khuyến nghị từ một đường chấm mỗi hạt.

## Mốc 3 · Phân tích bổ sung

Giữ nguyên quyết định đã ghi. [Thiết kế tích phân hữu hạn](CONDITIONAL.md) bổ sung sau khi xem lượt chính. Không đưa thông tin ẩn vào bộ chọn, không tìm tham số để thay mô hình.


## Mốc 4 · Chuyển phản biện

Đã chạy độc lập [bộ kiểm](verify.py) trên 120 bản ghi gồm 1.080 sổ, mã thoát 0. Kiểm đủ nguồn theo [thiết lập khi đo](development/setup.json), mọi lịch sử cam kết, giao dịch, thu hồi kể cả mốc cuối, chỉ tiêu và [phụ lục](conditional.json). Tổng hợp lại 30 nhóm phụ lục cho kết quả khớp. Đã đối chiếu 162 giá trị trong các bảng [README](README.md) với JSON và sửa lỗi làm tròn khi viết bảng. Không thay số liệu gốc.

Đã chạy 52 kiểm thử, gồm 21 trường hợp được trích chạy lại trong [bài tự học](EXERCISE.md). Hai demo 5107 đảo chiều và 5109 hoàn đơn đã mở được, có lãi tạm, khoản hủy muộn và lãi quyết toán. Lệnh một đề 5101 gốc trả JSON đọc được bằng PowerShell 7 với `ConvertFrom-Json -AsHashtable`, mã 0. Thử lưu chồng thư mục phát triển bị chặn với mã 1. Xem các lệnh trong README.

Phép so chính trên nhóm 1.000 thẻ suốt bốn kỳ có hiệu bình quân +2.145.967 đồng so với lịch phẳng hiệu chỉnh, khoảng t mô tả 95% từ −53.598 đến +4.345.531 đồng. Ứng viên lỗ ở 12/30 hạt gốc, kém đối chứng mạnh ở 25/30 hạt đảo chiều và kém đối thủ đơn giản ở toàn bộ 30 hạt có làn sóng hoàn đơn. Không vi phạm quỹ thưởng 140 triệu đồng, chi vận hành được trừ riêng. Chưa đề xuất thay phiên bản hiện hành. Tín hiệu, phản ứng, chi phí và cơ chế thu hồi đều là giả định D. Chỉ tối ưu trên bảng đại diện, chưa có xác nhận ngoài dãy phát triển. Chờ nghiệm thu độc lập.

