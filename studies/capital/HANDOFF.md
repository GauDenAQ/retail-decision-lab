# RDL-21 · Bàn giao nghiên cứu dự phòng vốn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Mốc thiết kế. Đã đối chiếu P04, kiểm toán và nghiên cứu đệm cố định của v1.1.0 với mã 7138090. [Quy ước](PROTOCOL.md) ghi trước đầu vào, tiêu chí chấm và phân tích phụ. Chưa chạy mẫu phát triển ở mốc này.

- Mốc API. Đã chạy lần đầu 3301 trên cả hai kịch bản. Mỗi lượt gồm bốn quyết định, JSON đọc lại đạt kiểm nội bộ, thời gian gọi lần đầu 0,168 s và lần sau 0,154 s, đỉnh tiến trình khoảng 81 MiB. Cùng nghiệm động ở cả hai lượt. Phần vượt vốn tổng tăng từ 0 lên 403,58 nghìn đồng khi dịch chuyển. Chưa tổng kết mẫu ở mốc này.

- Mốc kiểm thử. 22 kiểm thử đạt. Phát hiện phản ví dụ làm tròn 6 so với 5 + 5. Kiểm tra độc lập đọc lại JSON kể cả khi tính lại checksum sau sửa lỗi. Đã đọc [giao diện chung](../CONTRACT.md) được bổ sung sau mốc thiết kế. Trước khi chạy cả dãy, bổ sung so sánh chính candidate trừ reference trên base, khoảng t 95% và số thắng/hòa/thua với sai số 1e−8 theo giao diện. Giữ thêm kiểm tra kết quả đếm ở 1e−7 đã ghi trong quy ước, không đổi điểm hay thuật toán.

- Mốc phát triển. [Bằng chứng](development.json) đã lưu đủ 30 cặp, kiểm lại 60 JSON và 240 danh mục chính, không có lỗi kế hoạch. Điểm so với đệm 5% chênh +66,02 và −151,74 nghìn đồng cho base và shift. Giữ nguyên thiết kế chính. Phân tích sai số lấy trung bình có điều kiện là kiểm tra bổ sung sau khi xem mẫu.

- Mốc cận sai số. Tái lập đủ 30 mã băm quyết định và đầu vào. [Cận Jensen](checks/bounds.json) và cận LP ghép lại tối đa 1,344% giá trị kế hoạch xấp xỉ trong mô hình rời rạc giả định có nhiễu riêng độc lập. Kết quả này không khống chế sai lệch ngoài mô hình. 25 kiểm thử đạt.

## Chốt gói phát triển · SELF_CHECKED · MIXED

- [API](api.py) gồm run và audit. [Hướng dẫn](README.md), [toán và phản ví dụ](MATH.md), [thực nghiệm](RESULTS.md). Cấu hình, mã nguồn chính và dữ liệu thí nghiệm được băm trong development.json. [LOCK.sha256](LOCK.sha256) băm các tệp công khai của gói theo đường dẫn tương đối với xuống dòng LF, trừ bản khóa. Không dùng làm chữ ký xác thực.
- Từ gốc kho với môi trường dự án và một luồng, `python -m pytest studies/capital -q` đạt 25/25, mã thoát 0. `python -m studies.capital.experiment --save` và `python -m studies.capital.checks.approximation --save` đã tạo bằng chứng lần đầu, mã 0. Hai lệnh ghi mới này từ chối khi tệp đã tồn tại.
- `python -m studies.capital.checks.reproduce` mã 0, khớp 60 JSON theo các trường tổng hợp, điểm ghép cặp, băm đầu vào và quyết định, kích thước JSON lớn nhất, cùng toàn bộ cận bổ sung. Phép so thử ban đầu trả lỗi do so tuple tên trường trong bộ nhớ với mảng JSON. Lệnh tái lập đã chuẩn hóa hai phía qua JSON trước khi so, giữ nguyên bộ chọn và điểm. Thời gian và RAM được đo lại, không yêu cầu trùng khít.
- Rủi ro còn lại gồm độ nhạy giá phạt, lưới kịch bản, giả định độc lập và khả năng kẹt khi làm tròn. Chưa có xác nhận trên tập mới hay nghiệm thu độc lập. Mức căn cứ cho chính sách và số liệu là D. Không có khuyến nghị tín dụng thật.
