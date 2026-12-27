# Phụ lục phân tích điều kiện, chốt trước khi cộng hết đường

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Lý do bổ sung sau lần chạy chính là mẫu 30 đường chứa cú sốc chung cho cả 1.000 thẻ. Cộng thêm thẻ không tạo thêm cú sốc độc lập. Dùng chính những hồ sơ, nhiễu từng thẻ và toàn bộ cây quyết định đã chốt. Chỉ lớp đánh giá được đọc chúng. Không thay kết quả gốc, biến ẩn từng thẻ, quy tắc chọn hay dữ liệu phát triển.

1. Giữ mỗi thị trường và các số ngẫu nhiên riêng của thẻ. Tích phân chính xác theo phân phối rời rạc đã mô tả cho bốn trạng thái theo thời gian và ba tín hiệu ảnh hưởng đến quyết định. Tín hiệu thứ tư đến sau khi đã hứa xong nên tổng xác suất bằng 1. Mỗi hạt có tối đa 81 × 27 đường. Phân phối ban đầu có mẫu số 10, mỗi hàng chuyển trạng thái có mẫu số 100 và mỗi hàng tín hiệu mẫu số 40. Dùng trọng số nguyên. Trước khi cộng, kiểm rằng mỗi đường chấm đã lưu cho đúng điểm của từng phương pháp.
2. Tách base, shift, reversal và iid. Báo lợi nhuận bình quân có điều kiện, xác suất lỗ có điều kiện trung bình, hiệu ứng so với đối chứng, khoảng t mô tả trên chính 30 giá trị điều kiện. Không coi hàng nghìn đường cùng hồ sơ là độc lập. Không gọi kết quả này là cực đại theo dữ liệu ẩn.
3. Chỉ ở base thử thêm hai cực trị chất lượng tín hiệu. Một trường hợp tín hiệu rút theo phân phối ban đầu độc lập với trạng thái, một trường hợp luôn đúng. Cả hai vẫn dùng đúng cây được xây cho tỷ lệ cơ chế 0,75. Đây là ảnh hưởng của thay thông tin với quyết định đã cố định, không phải giá trị tối ưu của thông tin hoàn hảo. So sánh với static để suy ra mức chi bổ sung hòa vốn cho ba lần lấy tín hiệu hữu ích nếu chi phí là cố định và không trừ vào quỹ cam kết.
4. Tích phân theo cường độ thị trường và tín hiệu, không theo toàn bộ phân phối thẻ hay mọi nguồn sai đặc tả. Thử vi phân trên cây nhỏ bằng cộng trực tiếp. Mọi kết quả ở phụ lục này có tính khám phá.

