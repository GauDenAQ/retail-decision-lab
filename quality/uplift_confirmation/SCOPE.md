# Phạm vi kiểm tra chéo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

RDL-103 kiểm hậu kỳ sau RDL-96. Bản ghi phạm vi này lập khi đã có tệp xác nhận, trước khi đọc số liệu kết quả xác nhận. Tên tệp và hồ sơ tài nguyên đã được xem. Đây không phải đăng ký trước một thí nghiệm khác. Tài liệu quyết định tiêu chí là [giao thức đã khóa](../../research/uplift/PROTOCOL.md).

- Chỉ kiểm 100 hạt mới với cam kết gốc, không chọn mẫu hoặc chạy lại đến khi kết quả thuận lợi.
- Một đối chiếu chính R trừ T trong future, tổng giá trị ẩn kỳ vọng sau phí, nghìn đồng trên lô 90 ngày. Khách không tiếp cận có đóng góp bằng không. Mỗi hạt cho một hiệu, không gộp 3 môi trường.
- Tính lại độc lập học, chọn phạt và phân bổ, kiểm cả ba môi trường, thiết kế ngẫu nhiên, phí và giá trị thông qua IPW, AIPW, ước lượng trực tiếp và nhãn chung. Tách lợi ích kỳ vọng khỏi kết quả một lượt. Phân tích độ nhiễu từ công thức phương sai có điều kiện và kiểm giả thuyết âm ở null.
- Dùng lại bộ sinh dân số chung. Không gọi mã quyết định hay chấm ở research/uplift hoặc kiểm ở quality/uplift_review. Kiểm đầu vào, bảng, nguồn đã khóa và bằng chứng sau khi tính. Sai khác được báo, không tự sửa nghiên cứu.
- Kết quả phụ, tần suất thắng, tỷ lệ có hại, thay đổi chế độ và ví dụ nhỏ nhằm mô tả. Không thêm tiêu chí kết luận xác nhận sau khi thấy mẫu.

