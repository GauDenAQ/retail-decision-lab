# Kiểm bổ sung khi cho phép ba mức ưu đãi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Thiết kế phụ được ghi sau khi đã xem kết quả phát triển 20 điểm và các bảng tổng hợp cũ, trước khi chạy phần bổ sung. Không sửa [giao thức chính](../PROTOCOL.md). Mục đích là kiểm tra giới hạn về tập lựa chọn. Không tạo xác nhận, không thay tiêu chí chính hoặc gộp các lượt.

Dùng lại 30 hạt phát triển 4501–4530, 12 nhóm, cùng hồ sơ, giới hạn và lịch nhu cầu `base`. Mở lại 10, 20 và 30 điểm cơ bản cho cả hai bên. Hai cách lập lịch đều dùng 5 nút có điều kiện, 4 đường biên và tiêu chí 80% trung bình cộng 20% bất lợi nhất. Một bên chặn tổng vốn-ngày theo kỳ, bên còn lại chặn theo từng ngày. Đối chiếu thêm với hai lựa chọn 20 điểm đã lưu. Mỗi phương án mở rộng phải đạt ít nhất mục tiêu dự báo của lựa chọn 20 điểm tương ứng khi cả hai được chấm trên cùng hàm. Đây là kiểm miền nghiệm tại thời điểm ra quyết định, không áp lên kết quả ẩn.

Mỗi phương án chỉ chấp nhận khi có kiểm cận và tính lại điểm, không nhận riêng trạng thái thư viện. Thử cận từ giá tài nguyên của bài nới lỏng, duyệt tổ hợp chưa được loại bằng cận. Nếu hết ngân sách kiểm hoặc gặp sai khác, báo số hạt đã kiểm và lỗi, không gán tối ưu cho phần còn nghi vấn. Xác minh sổ gộp cũ và sổ theo ngày bằng các cách tính độc lập. Chỉ chấm `base` với đủ 256 đường đồng nhất sau khi chốt phương án. Báo riêng hiệu giữa hai cách khi mở ba mức, hiệu của từng cách so với chính nó ở 20 điểm, và hiệu lịch theo ngày 20 điểm so với lịch gộp đủ ba mức. Mọi so sánh phụ chỉ mang tính mô tả.

