# Phân tích bổ sung sau khi đã xem điểm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ghi ngày 27/12/2026 sau lần chạy đầu của [giao thức chính](PROTOCOL.md). Không thay giao thức, lưới, cách chọn biểu, phí thử hay phép chia. Mục tiêu là kiểm tra hai điểm yếu thấy trong kết quả và giải thích điều kiện thay đổi quyết định ở một ca thua.

1. **Tỷ trọng tình huống.** Giữ nguyên các bảng hành động đã học. Cho tình huống bất lợi có khối lượng q, hai tình huống kia có khối lượng bằng nhau (1 − q)/2. Tìm q tại đó chênh lệch trung bình 12 hạt đổi dấu. Chỉ đo độ nhạy của hai bảng cố định. Nếu biết trước q khác, chính sách tối ưu có thể khác.
2. **Chứng cứ cho một ca.** Lấy hạt 4625 vì chênh lệch trung bình ba tình huống thấp nhất ở phép chia chính. Lượt mẫu bất lợi có 7 phản hồi dương và vẫn chọn mở. Giải thích cả chuỗi K từ 0 đến m, kiểm kỹ số 5, 6, 7 bao quanh điểm chuyển. Lập phiếu quyết định chỉ bằng hồ sơ đã biết của hạt, 18 hạt lịch sử và K, tách phần chấm ngoài mẫu. Tính cả xác suất theo mô hình rằng biểu tốt nhất trong nhóm bắt buộc mở có lãi âm. Đây là mô tả hậu nghiệm của mô hình, không phải xác suất hiệu chuẩn ngoài đời.
3. **Phân bổ tác động.** Phân tích riêng theo quy ước [P02](../../pilots/pricing/PROTOCOL.md). Nhóm theo dõi giả lập có thu nhập tháng dưới 9.000 nghìn. Tính kỳ vọng tỷ lệ chọn gói mới, tỷ lệ phải trả phí tháng vượt 0,5% thu nhập và tỷ lệ mất miễn trên toàn nhóm. Tính tỷ lệ trên tháng có thể triển khai, không giảm tỷ lệ theo số tháng. Nếu bỏ, cả ba chỉ tiêu gắn với gói mới đều bằng 0. Tích phân theo K sau khi chốt. Báo trung bình theo thị trường của các tỷ lệ trong từng nhóm. Không suy từ giảm tỷ lệ chung ra công bằng theo cá nhân hay định giá theo nhóm.

Dùng kết quả chính `split`, không dùng lượt giữ ngoài luân phiên. Lưu riêng `diagnostics.json` và `explain.py`. Các phép tính này giúp soi lỗi, không dùng để chọn lại chính sách.
