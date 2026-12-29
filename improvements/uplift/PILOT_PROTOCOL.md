# B2 · Đợt thử có nhận ra khi tác động đảo dấu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[B](PROTOCOL.md) cho thấy cùng dữ liệu ban đầu có thể đi kèm hai hiệu ứng trái dấu. Mở một câu hỏi mới sau khi xem kết quả đó. Có nên thử trên một phần thị trường rồi chỉ mở rộng sau khi quan sát tác động? Không thay đổi kết luận B.

**Khóa trước khi chạy.** Dùng 256 cụm mới đánh số i = 0…255. Mỗi cụm gồm năm thị trường riêng, hạt 2950000 + 5i tới 2950004 + 5i. Có 1.250 chủ trong mẫu số mỗi cụm, kể cả người không được hỗ trợ. Thị trường đầu có thể chạy thử. Thị trường 2–5 bắt đầu sau khi đã đủ số liệu 90 ngày và hết ba ngày trễ báo của đợt đầu. Không chiết khấu khoảng đợi. Không có lan truyền, thay khách, chi phí vận hành ngoài giá gói hoặc nhu cầu hỗ trợ khẩn cấp. Giữ nguyên mô hình, chi phí, phân bổ dự kiến và sổ của B.

**Thử ngẫu nhiên theo cặp.** Trong từng loại gói được đề xuất ở thị trường đầu, xếp tăng theo giá trị 90 ngày ước từ lịch sử X = 90 × (0,0015 × thu ngoài bình quân sau hoàn + 0,02 × số dư bình quân / 365). Ghép hai chủ liền nhau. Nếu lẻ thì bỏ chủ cuối cùng. Tung đồng xu riêng cho mỗi cặp để chọn đúng một chủ nhận gói. Tối đa 10 buổi và một triệu đồng. So hiệu giá trị quan sát sau phí giữa người được chọn với người không được chọn trong từng cặp. Chỉ sau khi chốt quyết định mới chấm theo sổ tiềm năng của từng chủ. Suất bỏ trống không được chuyển qua thị trường sau.

**Sáu cách.** Không hỗ trợ ở cả năm nơi. Áp dụng ngay mô hình đã khóa ở cả năm nơi. Chỉ thử. Thử rồi mở nếu trung bình hiệu dương. Thử rồi mở nếu trung bình hiệu sau trừ chênh lệch X dương. Cuối cùng, cách chính thận trọng đòi trung bình hiệu đã hiệu chỉnh vượt 2 lần độ lệch chuẩn mẫu hiệu đã hiệu chỉnh chia căn số cặp. Đây là điểm cắt định trước, không tuyên bố kiểm soát xác suất sai. Quyết định mở dùng cho cả bốn thị trường sau, không cập nhật giữa chừng. Tất cả phương án có thử dùng đúng cùng cặp và lần rút thăm.

**Năm hướng.** Hiệu ứng kéo dài ở cả hai giai đoạn, hết từ ngày 31 ở cả hai, đảo dấu ở cả hai, kéo dài rồi đảo, đảo rồi phục hồi. Tính riêng từng hướng trên cùng 256 cụm. Không gán xác suất thực cho từng hướng. Báo số cụm mở, giá trị tăng thêm sau phí trên toàn bộ chủ so với không hỗ trợ, tỷ lệ mất số dư bình quân ngày 31–90, chi phí, số cụm âm và cụm xấu nhất. Giữ cả chi phí và tác hại đợt thử. Chỉ xét bước tiếp nếu cách thận trọng có trung bình không âm và tỷ lệ giảm số dư không quá 2% trong từng hướng. Chỉ là kiểm tra mô tả trên mẫu mới. Không chọn lại cách sau khi xem kết quả.
