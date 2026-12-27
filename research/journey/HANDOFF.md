# RDL-61 · Bàn giao P05 tuần tự

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã lập [giao thức](PROTOCOL.md) trước dữ liệu phát triển. Tách thời điểm hỗ trợ khỏi việc lựa chọn người, tác động tăng thêm khỏi tự hoàn tất. Đối chứng chính dùng tối ưu từng ngày, hai quỹ riêng.

Mốc thử đầu. Hạt phát triển 6101, bốn kịch bản, kiểm thường và kiểm sau vòng JSON khớp. Phương án mới tăng lần lượt 4, 3, −4 và 0 lượt hoàn tất ở base, fast, late_harm và null. Chưa khóa, chưa chạy xác nhận. Tiếp theo là vét cạn, thử phản ví dụ, phát triển đủ mẫu và khóa trước xác nhận.

Mốc phát triển. 23 kiểm thử đạt, kể cả đối chứng biết trước giới hạn ở 13 lịch, 100 cặp quỹ nhỏ, xác suất có điều kiện, che thông tin, thay tương lai, kiểm quy hoạch động và giả mạo. Lệnh develop hoàn tất 48 bản ghi ở 12 hạt và ba cỡ kiểm tra. Trên base, chênh lệch chính −0,0833 lượt, thắng/hòa/thua 3/7/2. Giữ nguyên thiết kế và mã sau khi đọc kết quả phát triển.

## Khóa và xác nhận

[Khóa nguồn và hạt](evidence/lock.json) được ghi lúc 05:22:28 UTC ngày 27/12/2026, mã SHA-256 của phần body là `4e51169cc9811c2662371b7f258a837129bd477680863c8bcbe359ac5a3cac42`. Lượt [xác nhận](evidence/confirm/manifest.json) bắt đầu 05:22:33 UTC sau đó, dùng 100 hạt khác với [phát triển](evidence/develop/manifest.json). Dữ liệu giả lập tái tạo bằng mã, chỉ lưu bảng, chỉ tiêu, dấu vân tay và chỉ số để phát lại, không lưu hàng nghìn sổ lặp.

Trạng thái SELF_CHECKED. Đã tái chạy và kiểm riêng 48 bản ghi phát triển cùng 400 bản ghi xác nhận. Tất cả 3.584 phương án qua kiểm. Đối soát lại CSV bằng phép cộng từng dòng, tính lại chi phí từ phút và kênh, tỷ lệ bỏ dở, số tăng ròng theo hai cách, thống kê cặp, dấu vân tay và các bảng kết quả. Đã thực chạy ví dụ trong lời giải và so dấu của hai bản ghi CLI chỉ số 3 base và 47 late_harm với days.csv. Không thay mã nguồn đã khóa sau khi mở kết quả.

Trong base, chênh lệch chính +0,09 lượt, khoảng t 95% [−0,072, 0,252]. Không đủ cơ sở kết luận cải thiện trước đối chứng tối ưu từng ngày. Trong late_harm, candidate thua booked trung bình 0,21 lượt, có ngày giảm 5 lượt so với tự hoàn tất. [Kết quả đủ](RESULTS.md) ghi cả thất bại. Chưa có phản biện độc lập từ bên khác, thẩm định dữ liệu thật hoặc thử nghiệm trên người.

## Lệnh thực chạy và mã thoát

Từ gốc kho, dùng môi trường có sẵn. Những lệnh sau đã trả 0. Mỗi phép đo dùng một luồng.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest research/journey -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m research.journey.cli tiny
.\.venv\Scripts\python.exe -B -m research.journey.cli sample --phase confirm --index 3 --scenario base --full
.\.venv\Scripts\python.exe -B -m research.journey.cli sample --phase confirm --index 47 --scenario late_harm --full
.\.venv\Scripts\python.exe -B -m research.journey.cli verify
~~~

Để kiểm bản đã giao chỉ cần các lệnh trên. Quy trình tạo lần đầu đã chạy tuần tự ba lệnh sau, đều trả 0. Chỉ dùng lại quy trình này trong bản riêng chưa có thư mục evidence của bài này. Có chặn ghi đè. Khi nguồn, khóa hay kết quả không khớp, verify trả 1. Sai cú pháp do argparse trả 2.

~~~powershell
.\.venv\Scripts\python.exe -B -m research.journey.cli develop
.\.venv\Scripts\python.exe -B -m research.journey.cli lock
.\.venv\Scripts\python.exe -B -m research.journey.cli confirm
~~~

Giới hạn kiểm. Kiểm toán dùng chung bộ sinh nhưng tính lại quyết định và điểm bằng triển khai riêng. Mốc biết trước chỉ dùng ở bài ba hồ sơ, không dùng để điều phối. Các hạt được chọn xác định theo giao thức công khai, không phải thử mù do bên độc lập giữ. Khóa cục bộ giúp phát hiện thay đổi sau khi chốt, không phải chữ ký xác nhận của bên thứ ba. Không có căn cứ ngoại suy hệ số hiệu lực, thời gian và chi phí sang hệ thống thật.
