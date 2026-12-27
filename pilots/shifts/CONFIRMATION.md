# Chú thích bổ sung sau phát triển, trước xác nhận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Giao thức phát triển](PROTOCOL.md) giữ nguyên đối chiếu chính trên base. Vòng xác nhận theo [giao thức cấp kho](../CONTRACT.md) lấy một giá trị mỗi hạt bằng trung bình số học của ba hiệu điểm candidate trừ reference trên base, shift và reversal. Ba tình huống cùng hạt phụ thuộc nhau. Trọng số bằng nhau là quy ước so sánh. Từng tình huống được báo riêng như chỉ tiêu phụ. Kiểm định và hiệu chỉnh Holm theo quy tắc chung của vòng xác nhận.
