# Thiết kế trước khi chạy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phép thử bổ sung sau khi xem P08 trong bộ đánh giá gốc. Dùng đủ 20 hạt 2401–2420. Trên mỗi hạt sinh 800 kịch bản huấn luyện theo P08 rồi dùng 220 hàng đầu làm mẫu nhỏ lồng nhau. Giữ nguyên mọi hệ số. So sánh chia đều, tối đa lợi nhuận và tối ưu có phạt CVaR trên từng cỡ. Bất kỳ lỗi khả thi hoặc quá thời gian nào đều dừng phép thử, không bỏ hạt hoặc thay hạt.

Thước đo chính là thay đổi điểm ngoài mẫu của phương án có phạt khi tăng từ 220 lên 800 kịch bản. Dùng đúng 1.200 hàng ngoài mẫu của P08, cùng một ma trận chấm cho sáu phương án, hệ số cú sốc chung 0,60 và trọng số phạt 0,45. Báo cả lợi nhuận, CVaR 95%, phí, điểm phạt, số kịch bản vượt giới hạn và vị trí so với các đối chứng. Kiểm tra riêng việc đảo thứ tự giữa phương án có phạt và chia đều ở mỗi hạt.

Để xem độ chính xác của phép ước lượng khi giữ nguyên danh mục, đo sai số tuyệt đối CVaR của chia đều so với tham chiếu giả lập độc lập cùng hệ số cú sốc 0,38. Mỗi hạt dùng 10 khối 1.200 hàng mới sau khi chấm. Tham chiếu không được dùng để ra quyết định hay xếp hạng. Chọn minh họa bất lợi nhất theo thay đổi điểm chính. Dùng khoảng t ghép cặp hai phía 95% theo hạt, đọc theo hướng thăm dò. Không điều chỉnh tham số bằng kết quả mới.
