# Hậu kiểm P02 · Độ phủ bằng nhau vẫn có thể mất lãi?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phép tìm phản ví dụ **sau khi đã thấy kết quả chính**. Chốt mô tả trước khi giải các bài phụ, không thay đổi chính sách, tham số, lịch chấm hoặc kết luận theo giao thức chính. Giữ cùng 12 hạt phát triển ngoài mẫu học, ba tình huống và lãi kỳ vọng 12 tháng. Mọi giả định dưới đây thuộc loại D.

Cho mỗi hạt một vectơ y gồm 1.000 khối lượng bị loại trong [0,1]. Dùng **cùng vectơ** cho cả ba tình huống. Một phần y của hồ sơ không xét gói mới và không tham gia khảo sát có trả phí. Đặt t bằng trung bình của y. Buộc trung bình y trong từng phân khúc ban đầu bằng t. Do khối lượng chỉ đổi theo phân khúc giữa các tình huống, mọi thị trường vẫn có đúng q = 1−t phần cân nhắc. Trong mỗi tình huống s còn buộc tổng theo i của b_si (p_si − p_s)y_i bằng 0 với b là khối lượng, p_si là xác suất chọn trả phí của biểu 676 ở từng hồ sơ và p_s là trung bình có trọng số trước loại. Vì vậy nếu q dương thì phân phối K trong nhóm cân nhắc không đổi. J nếu được đo đúng cũng giữ nguyên phân phối khi so với thế giới đồng nhất cùng q. Không đòi giữ phân phối K theo từng nhóm riêng vì chính sách đã chốt chỉ thấy tổng.

Với chính sách option cũ, tính v_i là phần đóng góp 12 tháng so với ba lựa chọn ngoài của hồ sơ i nếu cân nhắc, đã nhân b, xác suất hành động và thời gian còn lại, lấy trung bình ba tình huống. Trừ riêng C là kỳ vọng tổng phí thử và vận hành trên toàn thị trường. Lãi chung bằng tổng v_i(1−y_i) trừ C. Các bài tuyến tính sau tách theo hạt.

- Tối thiểu t làm lãi option không còn dương. Đối chiếu ngưỡng loại cùng tỷ lệ ở mọi hồ sơ. Dùng y liên tục nên không hiểu t là số người nguyên.
- Giữ t = 0,25. Chọn y làm lãi option thấp nhất, sau đó chấm tất cả phương pháp trên chính y đó. So với y_i = 0,25 cho mọi i. Đây là cùng đối thủ cho các chính sách, chưa phải phản ví dụ riêng xấu nhất cho từng chính sách. Nếu nhiều nghiệm dùng một nghiệm đạt cận. Không gán bảo đảm cho phương pháp chỉ vì tình cờ ít tổn thất trên nghiệm đã chọn.

Đối thủ được xem bề mặt ẩn của cả ba tình huống để tạo cận và phản ví dụ. Không phương pháp chọn biểu nào được xem. Dùng nghiệm khả thi và nhân tử đối ngẫu lưu lại, kiểm không gọi bộ giải bằng sổ tháng độc lập. Yêu cầu sai lệch cân bằng tuyệt đối dưới 10⁻⁶ khi tính bằng khối lượng, độ lệch lãi và khoảng cách đối ngẫu dưới 10⁻⁵ nghìn với bài cố định, dưới 10⁻⁸ tỷ lệ với bài ngưỡng. Nếu phải sửa số học thì ghi lại. Đây là cận mô hình khi cho phép khác biệt không quan sát được ở từng hồ sơ, chưa phải ước lượng tần suất.
