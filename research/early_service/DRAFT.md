# Điều kiện xem xét một vòng xác nhận riêng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tạm dừng ở diễn tập.** Không mở hạt ngoài 32 kỳ phát triển. Chênh lệch hướng tác động khi bật tăng cùng kết quả tốt nhất chỉ 14/32 kỳ đạt trong cảnh đó khiến việc xác nhận ngay một cam kết 98% thiếu cơ sở. Nếu nghiên cứu tiếp, nên sửa cách định giá tồn chuyển sang ngày 4, tối ưu đồng thời hai hướng cầu ở mốc 7 và kiểm thêm chế độ khác trước khi chốt. Các thay đổi cần được thử riêng trên tập phát triển.

## Điều kiện trước khi chạy

1. Chốt **một** lịch đề cử, mô tả cấu trúc tuần được phép biết và chi phí giữ tiền, đối chiếu với lịch khóa cùng quy tắc sửa và ít nhất `joint`, `full`, `premium`. Duy trì trần 604, phí sửa 100 mỗi mốc và đơn giá thiếu 12. Nếu thay bài toán phải viết giao thức khác. Không dùng độ tin cậy ước tính trên mẫu phát triển để chọn ngưỡng sau khi nhìn kết quả mới.
2. Người khác giữ độc lập danh sách 150 kỳ chưa từng tham gia lựa chọn hoặc đánh giá trước, cam kết mã băm bên ngoài và kiểm tra không trùng trước khi mở. Chỉ sau khi chốt gói nguồn, phụ thuộc, dữ liệu, hàm chấm, phương pháp kiểm và biên bản mới cho phép mở. Mã ở thư mục hiện tại chỉ nhận tập phát triển và không có tùy chọn mở vòng mới.
3. Dùng từng kỳ độc lập làm đơn vị. Các cảnh cùng kỳ là cặp, cùng kỳ không được tính ba lần vào cỡ mẫu. Chốt lịch mở đầu trước khi rút cầu. Giữ lại đủ lịch và nhật ký để tái giải. Dừng nếu có sai lệch dữ liệu, dấu, vi phạm lịch, quan sát tương lai hoặc không tái lập được. Không tự thay kỳ khó. Lỗi mã ảnh hưởng lựa chọn phải được mô tả và áp dụng quy tắc mở vòng khác.

## Phép thử gợi ý, chưa đăng ký

Với từng cảnh, kiểm một phía giả thuyết tỷ lệ kỳ đạt mức phục vụ 98% của lịch đề cử không vượt 90%. Nếu 150 kỳ độc lập và phân phối như nhau, ở biên 90% thì xác suất đạt từ k kỳ trở lên là tổng từ j = k đến 150 của C(150,j) × 9ʲ / 10¹⁵⁰. Dùng Bonferroni cho ba cảnh với mức mỗi phép thử 0,05/3. Xác suất đuôi từ 143 kỳ là 0,0140193 và từ 142 kỳ là 0,0307376. Do đó cần ít nhất 143/150 **trong từng cảnh** để qua cả ba. Đếm các kỳ trượt kể cả kỳ có cận bất khả thi.

Báo đầy đủ tỷ lệ máy dưới 90%, chi phí chính, chi phí cả hụt sàn và chênh lệch theo cặp với các đối chứng. Ghi rõ cả hai đầu của độ nhạy khi dự phòng. Những biến này mang tính mô tả. Vượt cả ba phép thử vẫn chưa chứng minh tiết kiệm hay an toàn triển khai. Nếu muốn khẳng định hiệu quả kinh tế, cần chốt riêng tiêu chuẩn chi phí, sai số, điều chỉnh đa kiểm định và cỡ mẫu phù hợp trước khi mở dữ liệu.

Mức tốn CPU ước từ lượt diễn tập 32 kỳ với cả lưới 30 chính sách, một luồng. Giữ nguyên cường độ đó thì 150 kỳ cần khoảng (392,53 + 38,56) × 150/32 ≈ 2.021 giây CPU, gần 34 phút cho một lượt giải và hậu kiểm. Tái lập đầy đủ thêm một lượt có thể cần gần từng ấy thời gian. Ước tính chưa gồm rà mã và kiểm độc lập.
