# Kiểm tra bổ sung sau khi xem kết quả

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã thấy cả hai phương pháp hiệu chỉnh ở độ lệch chuẩn 0,095 có tần suất vượt hợp trên 5% khi mô phỏng ở 0,15. Giữ nguyên kết quả và [giao thức đầu](PROTOCOL.md). Dùng lại đúng các danh mục, hai dãy, hai luồng con phát triển, trần và phương pháp chấm. Thử **duy nhất** phép thay nhiễu hiệu chỉnh D = 0,095 Z bằng D⁺ = max(0,095 Z, 0,15 Z) với cùng Z chuẩn. Không chọn lại điểm cuối theo lợi nhuận hoặc tỷ lệ đạt. Khi đánh giá báo thêm tần suất hợp trên nhiễu bao này. Báo chi phí so với phương pháp trước, điểm thua và số lần lùi về phương án bão hòa.

Do hệ số vốn không giảm theo D, với mọi hệ số σ chung trong [0,095 đến 0,15] cho cùng Z và cùng nhiễu riêng, biến cố vượt bất kỳ trần nào nằm trong biến cố vượt ở D⁺. Do đó nếu khóa trước phép thử cho D⁺ thì một phép kiểm nhị thức đủ cho cả đoạn. Chỉ thay 0,095 bằng 0,15 trên cả hai nửa sẽ không có quan hệ chặn theo từng đường khi Z âm. Không suy ra tần suất vốn tăng đơn điệu theo độ lệch chuẩn. Đặc biệt, không suy rộng sang luật nhiễu khác.

Đây là diễn tập hậu nghiệm. Không gắn bảo đảm sai số chọn mẫu cho việc đã xem nhiều thiết kế rồi chọn lại trên cùng dữ liệu. Bước tiếp theo, nếu được chấp thuận, sẽ phải khóa riêng phương pháp trước bất kỳ đánh giá độc lập nào.
