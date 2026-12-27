# Quyết định liên thông trước khi chấm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đơn vị là nghìn đồng tăng thêm trong một kỳ quy ước 30 ngày. Nhận đầu ra đủ điều kiện của P02, P03 và P04 ở phiên bản 1.1.0. Giữ nguyên cơ chế tạo hồ sơ, trần, dòng tiền và tác động sau quyết định. P04 chỉ chuyển yêu cầu xem xét. Việc chọn danh mục nguồn nằm ngoài bài phân công.

- Cơ sở có 1.000 khách, 40 chuyên viên, trần kênh và chi phí mặc định của tích hợp 1.1.0. Ở lượt dịch chuyển, danh sách trực được biết trước quyết định chỉ còn 12 chuyên viên, giới hạn gọi là 100 như cũ. Cùng seed giữ nguyên khách, ứng viên và kịch bản chi trả.
- Đối chứng đầu tiên sửa lịch của các bộ phận sau khi loại trùng. Đối chứng chính là lịch có mục tiêu dự báo cao hơn giữa lịch đã sửa và ba vòng phản hồi theo phiên bản cũ, chọn trước khi mở nhãn. Ghi cả lịch ba vòng. Ứng viên dùng quy hoạch nguyên theo mẫu công suất, giữ lựa chọn dự phòng của đối chứng chính nếu có thu ròng dự báo tốt hơn hoặc hết giờ không có nghiệm nguyên.
- Điểm chính là thu ròng thực hiện trong mô phỏng theo cùng biến động ẩn trên từng khách. Ghi riêng dự báo, chi, dự phòng, tỷ lệ tải, lượt gọi và số xung đột. Không cộng doanh thu của P02, P03, P04 và P07.
- Kiểm soát trước khi xem mẫu xác nhận theo [giao thức chung](../CONTRACT.md). Chỉ dùng 3701–3730 để phát triển. Mục tiêu là nâng giá trị khi công suất khan hiếm. Lợi ích ngoài mẫu khi dư công suất có thể bằng không. Không tự đổi mục tiêu chính nếu dự báo cao hơn mà thực hiện kém hơn.
- So nghiệm với vét cạn và trần đối ngẫu tự kiểm, kiểm cả trường hợp người có kỹ năng hạn chế, thiếu phút, dịch chuyển nhân sự, phí kép, thừa hạn mức, hết thời gian và tệp bị sửa. Dừng nếu phân bổ vi phạm, tổng tiền không khớp hoặc bằng chứng mâu thuẫn.

## Điều chỉnh khi còn ở giai đoạn phát triển

Khi thử các seed phát triển 3701–3705, giảm từ 40 xuống 12 người cho cùng giá trị dự báo tối ưu trên cả năm cặp. Trước khi mở tập xác nhận, đổi kịch bản dịch chuyển thành 4 chuyên viên, mỗi vùng một người, để năng lực phục vụ có thể thực sự giới hạn phương án. Giữ nguyên trần kênh và ngân sách. Mức này là phép thử tình huống cực đoan, chưa có căn cứ về tần suất ngoài đời. Báo cả kết quả thử 12 người ở bảng phát triển.
