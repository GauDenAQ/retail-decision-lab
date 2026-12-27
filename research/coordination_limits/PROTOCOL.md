# RDL-49 · Giao thức phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mục tiêu là giữ cùng quyết định trên cùng đề khi máy chạy nhanh chậm khác nhau. Không thay tiêu chí thực hiện. Đã đọc ca công khai 313893907 base và thăm dò nghiệm thư giãn tuyến tính ở ca này cùng 3701, 3702. Dùng chúng để thiết kế thuật toán. Không xem ca công khai như phép kiểm mù. Không đọc tập xác nhận khác.

- Giữ nguyên bộ sinh small, quy tắc, đối chứng chọn trước, hạn mức, giá trị dự báo, bộ chấm và cách tạo biến ẩn của P01 + P07. So với thuật toán nguyên theo mẫu của studies/coordination, hạn 5 giây mỗi lần gọi như cũ. Cả hai bắt đầu từ cùng lịch đối chứng. Gọi cả hai trước khi mở biến chấm.
- Với phương án mới, phân nhánh trên các lựa chọn chi phí lớn của một khách phân số, tính lại giá ở từng nhánh. Thử cắt bằng tổn thất đối ngẫu, cấp sẵn nhân viên nếu đủ cho toàn bộ cuộc gọi còn xét. Đặt trần số nút từng bài con và đồng hồ an toàn chung 5 giây cho bộ giải mới. Khi đồng hồ ngắt, hủy kết quả dở, trả lịch dự phòng, gắn cờ chưa đạt. Không coi cận của bài thu hẹp tùy ý là cận toàn bài. Kiểm cận giá theo từng nhánh tách khỏi trạng thái do bộ giải báo.
- Toàn dãy phát triển 3701–3730 liên tiếp ở base và shift (40 và 4 người), mỗi cặp chạy hai lần, đảo thứ tự hai bộ giải giữa lần đầu và lần sau. Tách hẳn ca 313893907 base, chạy ba lần. Hai lần cùng đầu vào phải so băm cả lựa chọn và mã người phụ trách. Đối chiếu riêng với bản ghi chạm trần lưu sẵn. Không chọn lần có điểm tốt nhất. Đo biến động theo lần, tổng hợp chất lượng bằng lần đầu của mỗi hạt, từng tình huống riêng. Nếu phát hiện lỗi, giữ dấu vết và ghi rõ đợt lại.
- Báo số trùng đầu vào, quyết định, giá trị, trạng thái, tốc độ, độ lệch với cận và vi phạm. Đo hiệu dự báo và thực hiện riêng, dung sai 10⁻⁷, ghi phản ví dụ. Nghiệm nhỏ phải qua vét cạn, thử mất dữ liệu, sửa lịch, điểm và cận. Chỉ công bố như nghiên cứu cục bộ để phản biện, không đưa vào Studio.


## Khóa cấu hình trước phép so sánh toàn dãy

Thử phát triển thăm dò các hạt 3701–3703 cùng ca đã biết bằng mục tiêu dự báo. Thử trần pha sau 96 và 256 ở một số ca, thêm cắt theo giá của phần năng lực còn trống. Chốt phương án so sánh ở ngưỡng dự phòng 40, ngưỡng thu hẹp ban đầu 0,10 nghìn đồng, trần nút 16 rồi 128 mỗi nhánh. Pha thứ hai chỉ mở khi chứng minh bằng pha đầu chưa đủ. Chấp nhận lịch khả thi ở trần nút với trạng thái chưa chứng minh tối ưu. Chỉ đồng hồ an toàn mới hủy toàn bộ kết quả tạm. Giữ sai số nới khi so giới hạn. Không chạy chọn tham số theo điểm thực hiện.

