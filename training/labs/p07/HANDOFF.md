# P07 · Bàn giao bài thực hành

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**RDL-31 · SELF_CHECKED.** [Đề học viên](README.md) · [Giao diện lệnh và bộ chấm](cli.py) · [Đáp án](answers/README.md) · [Kiểm thử](test_lab_p07_schedule.py).

- Thiết kế ban đầu. Tám hồ sơ, hai chuyên viên cùng địa bàn, hai kỹ năng, khoảng nghỉ lệch nhau. Giữ phí đổi người của P07. Chuyển thời hạn thành ràng buộc cứng. Người học chỉ nộp JSON quyết định. Bộ chấm tính chuẩn bằng quy hoạch động tập con, lời giải mẫu tách riêng dùng tìm kiếm trên lưới thời gian.
- Mốc chạy thử. Kiểm tra lệnh đầu cuối, biên điểm, đề bị sửa, JSON lỗi, tệp đích có sẵn và đối chiếu độc lập trên nhiều seed. Đã điều chỉnh gợi ý để lịch không mất phí đổi người không bị đề nghị giảm phí.
- Mốc bàn giao. Chạy trực tiếp cả ba lệnh với Python 3.10.7 tắt thư viện bên ngoài, trong thư mục thử riêng. Chuỗi tạo đề → chấm mẫu trống → sinh đáp án → chấm đáp án trả mã 0, 1, 0, 0. Đã đối chiếu toàn bộ lịch trong tài liệu đáp án, liên kết tương đối và JSON UTF-8. Mẫu trống được 0 điểm, đáp án đạt 100 điểm. Đã kiểm riêng các lịch 79 và 80 điểm.

## Sửa lỗi lặp tham số

Đã tái hiện lỗi khi `grade` nhận `--submission` hai lần, lần đầu trỏ tới mẫu trống và lần sau tới lời giải. Bản cũ lấy tệp sau và trả 100 điểm. Cả ba kiểm thử hồi quy mới đều thất bại trên bản cũ.

Bản sửa kiểm tra tên tùy chọn trước khi phân tích lệnh, tạo đề, đọc tệp, gọi lời giải hay ghi dữ liệu. Áp dụng cho `new`, `grade` và `solve`, kể cả cách viết `--key=value` xen với `--key value`, giá trị trùng nhau và các dạng trợ giúp. Lệnh lặp trả JSON có `score=0`, `passed=false`, lý do trong `feedback` và mã thoát 1. Kiểm thử đã xác nhận lệnh hợp lệ vẫn chấm đáp án đúng 100 điểm. Không thay dữ liệu, thang điểm hay thuật toán mẫu. Đang chờ kiểm tra chéo lại bản sửa.

## Kiểm tra lại

Tại gốc dự án, cả hai lệnh dưới đây đã trả mã 0 và đạt 12/12 nhóm kiểm thử sau khi sửa lỗi. Lệnh đầu chỉ dùng thư viện chuẩn. Lệnh sau dùng trình kiểm thử của dự án.

~~~powershell
.\.venv\Scripts\python.exe -B -S -m unittest training.labs.p07.test_lab_p07_schedule -v
.\.venv\Scripts\python.exe -B -m pytest training/labs/p07 -q -p no:cacheprovider
~~~

Kiểm chứng bằng liệt kê mọi tập việc khả thi và hoán vị cho từng chuyên viên ở các seed 0, 1, 2, 42, 99 và 2147483647. Cả giá trị quy hoạch động và lịch mẫu đều khớp. Lệnh chấm không nạp bộ giải mẫu và không chạy mã người nộp.

## Giới hạn

- Các tệp được đọc dưới dạng JSON tối đa 64 KiB. Bộ chấm dựng lại toàn bộ đề theo seed và so nội dung, kể cả khi người sửa tính lại mã đề. Mã đề ràng buộc bài nộp với đề, không xác thực danh tính. Nếu thay cả hai tệp bằng một cặp hợp lệ khác, cần đối chiếu mã đề với bản do người ra đề giữ. Khi dùng trong lớp, người chấm giữ bản case.json gốc và chỉ nhận submission.json.
- Chỉ dùng cho bài nhỏ cùng địa bàn. Mốc 80 điểm và ràng buộc giờ nghỉ là quy ước thực hành. Chưa có đánh giá độc lập hoặc kiểm thử trên lớp thật.
