# Trọng số dự phòng ở lần cập nhật ngày 11

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Sau [thử sai lệch thời điểm](ambiguity.json), chọn lịch chỉ cập nhật tồn, giữ trọng số bật tăng 10% làm đối chứng chính mới. Giữ cả dự phòng cũ khóa bốn ngày làm mốc thứ hai. Bốn hướng giữ nguyên định nghĩa [trong phép thử bất định](AMBIGUITY_PROTOCOL.md). Các lịch có lần cập nhật thêm đều giữ nguyên cả ngày 10. Chỉ thay trọng số dự phòng trong tối ưu ngày 11–13, không thay tín hiệu hay phân bổ theo tên kịch bản. Trần chuyến giữ ở 604. Chi phí mỗi kỳ gồm phí giả định 100 nghìn đồng cho lần sửa thêm nếu có.

Trên 32 kỳ phát triển, thử 2,5%, 5%, 7,5% và 10%. Chọn mức nhẹ nhất trong ba mức đầu thỏa đồng thời các điều kiện dưới đây trên từng hướng. Hai biên bổ sung về số kỳ mất và nhóm yếu là ngưỡng kỹ thuật tự đặt để so đánh đổi, chưa được xác nhận bởi đơn vị vận hành.

1. Số kỳ giao ít nhất 98% đạt từ 29/32 trở lên.
2. Số kỳ đạt giảm ròng nhiều nhất 1 so với mức 10%.
3. Bình quân mức giao của nhóm 10% máy yếu nhất giảm tối đa 1 điểm phần trăm.
4. Chi phí chính trung bình đã tính phí sửa thêm không tăng so với mức 10%.

Nếu không có mức nhẹ hơn đạt, giữ 10% và vẫn thử 7,5% để đo phần đánh đổi. Trên mẫu mới, so phương án đã chốt với 10%, dùng lại cả bốn điều kiện. Chỉ ghi nhận thắng thuyết phục về chi phí nếu không vi phạm các cổng và khoảng t ghép cặp 95% của chi phí tiết kiệm có cận dưới dương ở cả bốn hướng. Các khoảng chỉ là thăm dò, chưa hiệu chỉnh nhiều phép so sánh. Mức 10% vẫn phải đạt tối thiểu 29/32 từng hướng khi đứng riêng.

Bộ kiểm tra cuối dùng 32 hạt khác lấy 15 chữ số thập lục phân đầu của SHA-256 cho `RDL286/stock/v1/i`, i từ 1 tới 32 không đệm số 0. Không được trùng với bốn nhóm hạt trước. Không chọn lại tỷ trọng hay chỉnh mốc quan sát trên mẫu này.
