# Khi tín hiệu ở gần ngưỡng quyết định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Sau khi xem mẫu kiểm tra của quy trình có lần sửa bổ sung, phát hiện một trường hợp bật tăng có tín hiệu 0,99089. Quy tắc ngưỡng 1 chọn hướng thấp và hụt 1.482 bó. Thử lại bằng cách dùng cả hai ngưỡng 0,75 và 1 có sẵn trong bộ đo tín hiệu P13. Nếu tín hiệu nằm trong [0,75 đến dưới 1], giữ cả hai giả thuyết với trọng số bật tăng 10% và cập nhật tồn. Ngoài khoảng đó, dùng lịch `price_36` đã công bố trong giao thức vòng trước.

Bộ thử gồm 32 hạt mới lấy 15 chữ số thập lục phân đầu của SHA-256 cho `RDL286/ambiguity/v1/i`, i từ 1 đến 32 không đệm số 0. Chặn trùng cả ba tập trước. So lịch dự phòng cố định, bản chỉ cập nhật tồn, bản một ngưỡng `price_36` và bản hai ngưỡng `cautious`. Cả ba bản sửa thêm đều giữ nguyên lịch đến hết ngày 10 và cộng 100 nghìn cho lần sửa bổ sung. Giữ mức 98% trong tối thiểu 29/32 kỳ từng hướng.

Hai hướng cũ là tiếp tục giảm và tăng muộn ngay ngày 10. Thêm hai thử thách về thời điểm. `ramp` dùng mức gốc ở ngày 10 rồi tăng lên 160% từ ngày 11. `unseen` dùng mức thấp 40% ở cả ngày 10 rồi tăng từ ngày 11. Trường hợp cuối trùng dữ liệu quan sát với đường tiếp tục giảm đến hết mốc quyết định, nên lịch phải trùng. Không gộp các hướng hay các lần kiểm tra.
