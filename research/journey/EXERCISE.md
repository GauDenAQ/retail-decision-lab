# Bài thực hành · Tối ưu có đáng chờ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đọc [giao thức](PROTOCOL.md). Nộp một bảng lựa chọn theo thời điểm, phần chứng minh ngắn, phép tính kiểm tra và một đề xuất dừng khi có hại. Chỉ dùng lô phát triển hoặc ví dụ dựng tay, không điều chỉnh mã đã khóa theo tập xác nhận.

## Đề bài

1. **Xác suất và thời điểm, 20 điểm.** Một người chỉ còn kích hoạt, xác suất tự xong 0,4. Tỷ lệ qua sớm trong số có khả năng xong là 0,525. Hỗ trợ ngày hai giúp thêm một nửa phần chưa hoàn tất có điều kiện. Tính xác suất đến ngày hai còn dở, xác suất tự xong sau đó trong nhóm còn dở và giá trị tăng trước ngày hai nếu xác suất giữ quyền là 0,92. Giải thích vì sao không bốc lại U toàn bộ.
2. **Hai quỹ, 25 điểm.** Mỗi ngày 3 phút, một tin mất 3 phút, gọi cần 6 phút. Có ba hồ sơ ở bước cuối, đủ quyền. Cùng thông số nền như câu 1. Mức nâng phần chưa xong vào hai phiên là (0,25 và 0,50), (0,40 và 0,20), (0,30 và 0,30). Lập lịch đặt trước tối ưu và chứng minh không thể giúp cùng người hai lần. Nếu gộp thành 6 phút rồi chọn hai tin ngày đầu thì vi phạm gì?
3. **Kiểm tay phản thực, 20 điểm.** Với U cho ba người lần lượt 0,65, 0,25, 0,52 và không rút quyền, tính kết quả tự hoàn tất và tăng thêm của lịch vừa tìm. Liệt kê mọi lịch kể cả bỏ trống. So với phương án biết trước. Kiểm lại bằng lệnh tiny.
4. **Thử đối kháng, 20 điểm.** Chạy sample cho hạt phát triển đầu tiên với --full. Trong bộ nhớ, sửa bước của một hồ sơ ở giờ 24, đảo cờ đồng ý hoặc thay chi phí. Chứng minh audit phát hiện. Thiết kế phép thử sao cho thay tương lai nhưng cùng đầu vào ngày đầu. Vì sao quyết định ngày hai có thể khác?
5. **Bảo vệ, 15 điểm.** Dựa trên [bảng kết quả](RESULTS.md), phân biệt thắng FIFO, thắng tối ưu từng ngày và lợi ích của tái lập lịch so với giữ đặt chỗ. Vì sao số lượt tự xong, chi phí và tác động âm phải cùng xuất hiện? Nêu tình huống cần tạm dừng hỗ trợ chủ động.

Đạt từ 80/100 và không có vi phạm cứng. Bỏ bước, dùng tương lai, liên hệ người đã rút quyền, giúp hai lần hoặc dùng phút sai ngày đều không đạt. Xem [lời giải](ANSWERS.md) sau khi tự làm.
