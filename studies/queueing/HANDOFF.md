# RDL-22 · Điều phối hàng chờ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**RDL-22.1 · SELF_CHECKED · MIXED · chờ kiểm định độc lập.** [Đọc kết quả](RESULTS.md) · [Chạy lại](README.md) · [Giao diện](api.py) · [Khóa](lock.json).

Hai tình huống có kết luận khác nhau. Trên ngày thường, phương án mới kém lịch P09 + EDF 2,90 hồ sơ đúng hạn/ngày và p95 chờ cao hơn 12,13 phút. Khi đến sớm, phương án mới hơn lịch cố định + EDF 5,87 hồ sơ/ngày. Với cùng quyền đổi ca, một ngưỡng đếm đơn giản và cùng quy tắc bảo vệ chỉ kém một hồ sơ trên toàn bộ 30 ngày đến sớm. Quyền chuyển tối đa 24 người với báo trước 30 phút là giả định quan trọng nhất.

## Nhật ký mốc

- Mốc thiết kế. Đã đối chiếu P09 v1.1.0 và nghiên cứu tách lịch khỏi quy tắc. Chốt [giao thức](PROTOCOL.md) trước khi đo so sánh phát triển. Chưa có kết luận hiệu quả.
- Tiêu chí kiểm tra gồm phát lại sự kiện từ quyết định, đối soát đúng hạn và thời gian chờ, xác minh ca, bảo toàn hồ sơ, thử thay tương lai, phá nghiệm và đo tài nguyên. Chờ kiểm định độc lập.
- Mốc API. Đã chạy thử `run` và `audit` sau vòng JSON cho cả hai tình huống của ngày 3401. Đối chiếu giá trị dự báo bằng tổng các đoạn cuối độc lập cho mọi số quan sát từ 0 đến 750. Chưa tổng kết dãy phát triển.
- Mốc kiểm tra ban đầu. 19 ca đạt, gồm so từng hành động với P09 gốc, thay tương lai, đổi thứ tự đầu vào, làm sai nhiều trường cùng lúc và ví dụ vét cạn. Sau lượt thử 3401, bổ sung đối chứng ngưỡng cùng trần nhân sự để kiểm tra giá trị của dự báo đa kịch bản trước khi tổng hợp.
- Mốc phát triển. Đã chạy 30 cặp, 13 phương pháp kể cả phân tích phụ, 780 nhật ký được kiểm. Kết quả trái chiều. Thêm kiểm chứng cận lịch, báo động nhầm và hoán đổi hai hồ sơ cùng phút. Đã sửa giả định của một kiểm thử vì hạn có thể bị chặn ở phút 600 trong cả hai tình huống. Không thay bộ sinh hoặc cách tính điểm. 24 ca đạt.
- Mốc khóa. Đã đối chiếu hai lượt ghi bằng SHA-256 và chạy lại sau khóa. Ba tệp `days.csv`, `summary.json`, `lock.json` khớp. Tệp `measurement.json` ghi số đo của lượt tạo bản khóa, tách khỏi bằng chứng tất định.
- Mốc bàn giao. Chạy lại 24 kiểm thử đạt. Đã đối chiếu 60 dấu vân tay đầu vào và bản ghi theo ngày, 116 ô số liệu trong các bảng chính, liên kết nội bộ và nguồn đã khóa. [Đề bài kỹ sư](EXERCISE.md) có câu hỏi bảo vệ và thang chấm.

## Tái lập và xác nhận

Từ gốc dự án, giới hạn một luồng như hướng dẫn trong README. Các lệnh sau đã trả mã 0.

~~~powershell
.\.venv\Scripts\python.exe -m pytest studies/queueing -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m studies.queueing.evidence
~~~

Để xác nhận mới, nhập `run` và `audit` từ `studies.queueing.api`. Với mỗi hạt mới chạy đủ base và shift, ghi JSON chuẩn, đọc lại, yêu cầu `audit(record) == []`, giữ cả các ngày thua. Không dùng lại dãy phát triển làm xác nhận. Kiểm tra thêm ngày đầu giờ đông nhưng cuối ngày vẫn tải cao, ảnh hưởng tới việc dài và trường hợp không cho phép đổi ca. Chưa chạy tập xác nhận mới hoặc ký nghiệm thu.
