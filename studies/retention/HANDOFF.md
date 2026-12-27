# RDL-25 • Giữ chân khách giảm hoạt động

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- 10:23 ngày 27/12/2026 +07. Đã đọc lại checkpoint và P10, đối chiếu các phần phương pháp gốc về DR, AIPW, chi phí, nhắm chọn theo nguy cơ và đánh giá hiệu chỉnh. Giữ nguyên v1.1.0. Nhánh mới nằm riêng tại `studies/retention`. Chỉ dùng hạt phát triển 3101–3130, ví dụ nhỏ, một luồng, không thử tải. Tiếp theo chốt giao thức trước lượt đầu, xây chứng cứ độc lập từ nghiệm.

- 10:25 +07. [Giao thức](PROTOCOL.md) ghi trước khi tính. Đã tách tập lịch sử, bộ học và dữ liệu kỳ sau trong `cohort.py`, `learner.py`. Kiểm tại hạt phát triển đầu tiên so trực tiếp `P10.generate`, `baseline`, `solve` trả mã 0, trùng toàn bộ xác suất và hai danh sách. Chưa mở lượt chấm chính.

- 10:27 +07. `api.run` và `api.audit` hoạt động với cả hai kịch bản tại hạt phát triển đầu. Kiểm qua vòng JSON chuẩn trả [] cả hai, mã 0. Kiểm độc lập điều kiện gradient của các hồi quy, thứ tự và cận ngân sách, điểm giả lập, phân tầng và chênh AIPW. Tiếp theo thử thay nghiệm và chạy đủ giao thức phát triển.

- 10:29 +07. `python -B -m pytest studies/retention -q -p no:cacheprovider` qua 41 ca trong 1,89 giây, mã 0. Gồm đối chiếu P10 gốc cả hai kịch bản, nhiễm nhãn, tách phần, nghiệm vét cạn, phản ví dụ hiệu chỉnh và sửa bản ghi sau khi lưu. Tiếp theo đo cả 30 cặp, kiểm độc lập từng lượt và đối chứng cùng dữ liệu.

- 10:31 +07. Chạy `run_development()` qua đủ 30 hạt × 2 kịch bản, mã 0, 8,667 giây và 96,98 MiB. Ở cơ sở, tăng trung bình 206,13 nghìn so với P10 nhưng ước lượng chỉ dùng thử nghiệm ngẫu nhiên có dấu ngược trên 18/30 hạt. Đối chứng đủ nhãn cho thấy cần tách phần thay cách phạt khỏi phần tăng số dòng. Thêm phân tích **sau khi đã xem kết quả phát triển** về từng bước thay đổi và phương sai điều kiện AIPW so với IPW. Giữ nguyên giao thức, thuật toán và so sánh chính, chưa dùng hạt xác nhận.

- 10:33 +07. Khóa tám tệp Python sau định dạng và thêm phân tích phụ. Đã báo kiểm định viên. `python -B -m pytest studies/retention -q -p no:cacheprovider` đạt 43/43 trong 2,52 giây, Ruff kiểm không có lỗi. `python -B -m studies.retention.development --record` ghi và đối chiếu [kết quả](development.json) trong 9,004 giây. Mã thoát đều 0. Dấu mã, giao thức và các phụ thuộc mô hình ghi ở khóa `code`, giá trị `307bb3058d3b84efba054885e584ab8189da4487ff4a6d741e755433348a85a2`.
- 10:40 +07. `python -B -m studies.retention.development` phát lại 60 lượt chính và các đối chứng phụ, 8,499 giây, mã 0. Đo riêng 60 lượt API qua JSON và kiểm, một luồng, 4,906 giây tổng, CPU 4,859 giây, đỉnh tiến trình 61,10 MiB, mỗi lượt kể cả kiểm tối đa 0,086 giây. Hạt 3101–3130. Đã đối chiếu đủ 136 số trong bảng thực nghiệm, sửa một lỗi làm tròn Brier ở kịch bản dịch chuyển. Đã kiểm liên kết nội bộ và sáu dòng [sổ nguồn](sources.csv). Liên kết AR25 từ danh mục cũ không mở lại được khi rà đợt này.
- Bàn giao [báo cáo phát triển](README.md), [phương pháp](METHODS.md), [API](api.py), [bộ kiểm](audit.py), [kiểm thử](test_retention.py). Ở cơ sở DR hơn P10 gốc 206,13 nghìn đồng/lượt nhưng kém hồi quy cùng đủ nhãn 41,62 nghìn. Khi dịch chuyển, DR lỗ 29/30 lượt. Chưa dùng hạt xác nhận, chưa có dữ liệu thật hay chứng nhận bên ngoài. Để điều phối viên và kiểm định viên quyết định nghiệm thu.
