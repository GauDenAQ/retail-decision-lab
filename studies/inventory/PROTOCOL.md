# RDL-23 · Giao thức phát triển và xác nhận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chốt trước lượt đo. Dùng lại P13 v1.1.0, cấu hình standard gồm 180 máy, 42 ngày lịch sử có mặt nạ, 14 ngày thực thi, quỹ tối đa 604 lượt. Phí chuyến 25, phí giữ 1 mỗi bó-ngày, phạt thiếu 12 mỗi bó, phạt hụt mục tiêu cuối kỳ 12 mỗi bó. Đơn vị tiền là nghìn đồng. Không gán địa điểm, ngày thật hay thông số vận hành thực.

- KPI chính là âm tổng bốn khoản chi phí trên cùng kỳ. So chênh lệch theo cặp với cả lịch tối ưu dự báo gốc và lịch cộng hai bó có chặn trần. Báo riêng tỷ lệ số bó được đáp ứng, phí giữ, số bó thiếu thực và phần hụt cuối kỳ. Không gộp thiếu cuối kỳ vào mẫu số phục vụ. Không đặt ngưỡng phục vụ cứng.
- Bộ dự báo chỉ nhận lịch sử nhìn thấy. Học mùa vụ chung chu kỳ 14 ngày, tăng trọng số tuần gần nhất. Đo sai số cuốn chiếu ở ba gốc 21, 28, 35 (chỉ số tính từ 0 trong lịch sử), bỏ ba ngày sát mốc khi huấn luyện hồi cứu. Dùng sai số chuẩn hóa, co ước lượng phương sai từng máy về toàn mạng với trọng số tương đương 42 quan sát. Dựng 128 đường cầu từ phân vị kinh nghiệm với lưới xác định, không dùng hạt giống của bộ chấm.
- Lập lịch theo chi phí trung bình của các đoạn giữa hai lần bổ sung, rồi tính lại tồn chuyển tiếp trên từng đường cầu. Giữ cả hai đối chứng trong tập lịch cục bộ, phân bổ số lượt bằng quy hoạch động. Chỉ cam kết khả thi. Không yêu cầu phương án mới phải thắng.
- Tập phát triển gồm mọi số nguyên từ 3501 đến 3530. Với mỗi số, chốt cùng lịch khi chấm ở `base` (100%) và `shift` (60%), thêm tình huống 160% chỉ để khảo sát. Các mức nhân áp dụng cho cường độ của P13, không nhân trực tiếp số bó đã rút. Không coi ba kịch bản cùng hạt giống là độc lập. Kiểm JSON ghi và đọc lại, tách thời gian giải và kiểm. Báo trung bình, độ lệch chuẩn mẫu, cực trị, thắng/hòa/thua và khoảng t hai phía 95% mô tả chênh lệch theo từng kịch bản. Lấy hạt giống làm đơn vị lặp. Không chọn ví dụ để thay tổng hợp.
- Bổ sung đối chiếu lịch định kỳ P13, lịch dự báo mới cộng hai bó, và bỏ riêng hiệu chỉnh phương sai cá thể. Đánh giá sai số dự báo theo thời gian và ngoài mẫu giả lập. Các đối chiếu này phục vụ phân tích phát triển. Không đưa chúng vào gói quyết định tích hợp.
- Kiểm tay, vét cạn, thử dữ liệu thiếu, thay đổi tương lai, hoán vị máy, bảo toàn, giới hạn và bản ghi bị sửa. Đối chiếu sổ tính độc lập với P13. Không hiệu chỉnh theo tập xác nhận. Chốt dấu vân tay mã trước khi bàn giao. Tập xác nhận mới do bên đánh giá giữ riêng.

Phép so sánh chính theo [giao diện chung](../CONTRACT.md) là điểm đề xuất trừ điểm cộng hai bó trên `base`. Báo thêm trung vị, phân vị 10% nội suy tuyến tính và đếm hòa với sai số tuyệt đối 10⁻⁸. Dữ liệu phát triển chỉ dùng mô tả. Không thực hiện kiểm định giả thuyết xác nhận trong nhánh này.
