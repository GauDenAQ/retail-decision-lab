# P07 · Kiểm tra độc lập về mẫu sau đính chính giờ đến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đánh giá đúng [quy tắc sau sửa](../service/causal.py) tại phiên bản b337c20c7c311072c7f1bd91ebcd214dc059af9f. Không thay tham số, không chọn lại chính sách. Lô 256 ca cũ chỉ cung cấp phản ví dụ và kiểm tra khi phát triển. Dùng 256 hạt mới từ 28709001 đến 28709256, kể cả hai đầu. Kiểm tra không trùng lô dịch vụ ban đầu, lô giờ đến cũ và hai tập hạt P07 đã công bố.

1. Lưu giao thức, danh sách hạt, dấu băm mã và môi trường trước khi sinh lịch.
2. Với từng hạt, giữ cấu hình small, absence, mốc 125, bộ giải, phí và bốn lựa chọn của R30. Chỉ sử dụng bài toán công khai để chọn lịch R30 và gọi causal.decide với radius bằng 15. Lưu trạng thái bộ giải, không loại ca chạm giới hạn. Niêm phong toàn bộ lịch trước khi chấm. Không thay thế ca hay loại giá trị cực đoan.
3. So hai chính sách trong cùng ca, cùng thời lượng và giờ đến. Luồng chính dùng Random của Python với hạt ca cộng 285, rút một độ lệch cho mỗi mã việc theo thứ tự tăng dần, đều trên bảy giá trị từ −15 đến 15 theo bước 5 phút. Quy ước nội bộ là số phút tới sớm. Luồng thử tải cho tất cả người có hẹn đến muộn 15 phút. Cả hai luồng chỉ cung cấp miền ±15 cho người điều phối. Người không hẹn sẵn sàng từ mốc 125. Không cộng hai luồng thành 512 ca độc lập.
4. Chạy đồng hồ theo phút và kiểm độc lập bằng các khoảng thời gian, đối chiếu từng sự kiện và từng hồ sơ. Giữ nguyên điểm gốc trên công việc còn chờ, trừ 14.000 đồng mô phỏng mỗi hẹn hủy hoặc bắt đầu muộn trên 30 phút. Chỉ xét chênh lệch theo ca, luôn lấy chính sách mới trừ R30. Khi cả hai cùng phục vụ, bắt đầu muộn hơn đồng nghĩa chờ lâu hơn vì cùng giờ đến.
5. Điều kiện chấp nhận trong từng luồng là cận dưới khoảng t hai phía 95% của mức tăng điểm sau phí dương, không hẹn tốt nào thành bất lợi, không mất lượt phục vụ và không có ai phải chờ lâu hơn. Phải đạt ở cả hai luồng. Các khoảng tính riêng, không diễn giải là khoảng đồng thời. Công bố cả kết quả âm. Đo thêm số hẹn được cứu, lượt hủy, việc mới phục vụ, điểm gốc từng việc giảm và độ lệch tuyệt đối tăng. Những chỉ số phụ không thay điều kiện chốt.

Giao thức dùng riêng cho mô phỏng này. Chưa xét sai lệch ngoài miền, khách không đến, hoặc thời lượng một việc thay đổi theo thứ tự.
