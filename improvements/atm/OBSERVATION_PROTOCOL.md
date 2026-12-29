# Mở thêm một lần sửa lịch sau ngày 10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là thay đổi quy trình sau khi xem kết quả [lần kiểm tra trước](holdout.json). Chỉ xét hai hướng giống nhau đến hết ngày 9, gồm giảm kéo dài và tăng từ ngày 10. Cả hai phải chốt cùng lịch ngày 10, gồm cả ngày ghé và mức đích. Giữ trần 604 lượt trong 14 ngày, 180 máy và cách tính chi phí chính. Báo thêm phương án cộng 100 nghìn đồng cho lần sửa thứ tư và ngưỡng chi phí tối đa để hòa vốn. Chi phí thực tế của việc thay đổi quy trình chưa biết.

## Lịch đã thử trước trên 32 kỳ phát triển

- Đối chứng cũ p360, lịch chính và dự phòng khóa toàn bộ ngày 10–13. Lịch dự phòng là đối chứng chính trong phép so sánh mới.
- `prefix` giữ ngày 10 của lịch dự phòng. `bridge` soạn lại riêng ngày 10 với giá trị tiếp diễn khác nhau cho hai hướng từ ngày 11. Giả định khi định giá là có thể phân biệt hai hướng sau ngày 10. Khi thực thi phải ước lượng lại từ số bó giao và số khả dụng đã quan sát, có thể sai.
- Đầu ngày 11, mỗi lịch trong hai lịch trên chọn mức 160% khi tín hiệu ngày 10 từ bộ ước lượng có kiểm duyệt đạt ít nhất 1, còn lại chọn 40% nếu trước đó là tín hiệu giảm kéo dài. Chỉ khóa lại ba ngày 11–13. Giá tìm khi bật tăng bằng 360. Các lịch có đuôi `_stock` chỉ cập nhật tồn đầu ngày 11, giữ tỷ trọng dự phòng 10% và dự báo theo dữ liệu đến hết ngày 9.
- Cả hai lịch có tín hiệu đều đạt 32/32 kỳ ở hai hướng trong mẫu phát triển. Chi phí khi bật tăng muộn cao hơn dự phòng. Trên lịch `bridge`, lần lượt thử giá tìm 36, 72, 180 và 360 khi nhận ra hướng cao. Các mức đều đạt 32/32 trong mẫu phát triển. Giữ `price_36` vì chi phí thấp nhất và giữ thêm `bridge` giá 360 để kiểm giá trị phục vụ tăng thêm. Chốt `price_36` là lịch chính của lượt mới. Bản có giá tìm 36 trả thêm trung bình 8,03 bó thiếu so với giá 360 trong mẫu phát triển.

## Phép kiểm tra mới

Lấy 32 hạt từ 15 chữ số thập lục phân đầu của SHA-256 cho `RDL286/observation/v1/i`, i từ 1 tới 32 không đệm số 0. Chặn giao với cả mẫu phát triển và mẫu kiểm tra cũ. Không dùng lại tập kiểm tra cũ để nhận định thành tích của lịch mới. So số kỳ đạt 98%, số chuyến ghé trống, số máy dưới 90%, chi phí trước và sau lần sửa thêm, chênh lệch theo cặp với lịch dự phòng. Vẫn yêu cầu mỗi hướng ít nhất 29 kỳ đạt. Thành tích trong hai hướng có điểm đổi đã biết không cho phép suy ra hiệu quả khi cầu thường, bật từ ngày 7 hoặc đổi tại nhiều mốc khác.
