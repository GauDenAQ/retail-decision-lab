# Giao thức phát triển RDL-22 · bản 1

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Quyết định và phép đo chốt trước so sánh

Trưởng ca chốt lịch ban đầu trước ngày, cân nhắc một lần chuyển giờ vào ca ở phút 30 và điều phối khi có sự kiện. Ngày chuẩn P09 v1.1.0 dài 600 phút, 750 hồ sơ, 68 người, mỗi người một ca liên tục 360 phút. Không tăng số người hay làm thêm. Phải đúng kỹ năng, không gián đoạn, giữ nguyên hạn khi làm lại. Chỉ biết cần sửa sau lần xử lý đầu.

- Đơn vị ghép cặp là ngày giả lập. Chỉ dùng dãy phát triển 3401–3430 cho cả hai tình huống. Không gộp thành 60 ngày độc lập. Ca nhỏ dựng tay. Dữ liệu xác nhận mới tách riêng.
- Giữ KPI P09, tối đa số hoàn tất đúng hạn, tính cả lần sửa, hòa nếu cùng số. Tồn vẫn ở mẫu số. Báo riêng số hoàn tất muộn, tồn, p50, p95, cực đại và số chờ cộng dồn trên 120 phút, tải sử dụng, số chuyển ca, tỷ lệ đúng hạn nhóm việc dài. Không gán giá tiền cho việc chuyển ca. Báo độ nhạy nếu trừ chi phí chờ dài quy đổi.
- So chính với lịch tối ưu P09 + EDF (reference) và lịch cố định + EDF (baseline) ở từng tình huống. Báo cả lịch tối ưu + Slack (p09), cố định + FIFO (fifo), một quy tắc ngưỡng chuyển 20 người khi số đến trước phút 30 ít nhất gấp đôi dự báo + EDF (trigger), lịch thích nghi + EDF (adaptive_edf), lịch tối ưu cũ + ưu tiên mới (static_guard), lịch thích nghi bỏ bảo vệ (unguarded). Không dùng kết quả để chọn đối chứng theo ngày.
- Phương án candidate giữ lịch tối ưu ban đầu. Từ số đến trước phút 30, dùng bốn giả thuyết đến sớm 0, 1, 2, 3 giờ với trọng số tiên nghiệm 55, 20, 15, 10%. Cập nhật bằng căn bậc hai của khả năng Poisson. Không đọc nhãn tình huống. Chuyển 0–6 tổ, mỗi tổ bốn người đủ bốn loại kỹ năng, từ phút 240 về phút 60. Mỗi tổ chuyển sớm cũng rời sớm. Tối thiểu hóa 90% trung bình có trọng số cộng 10% giá trị xấu nhất của tổng tồn phút công các cuối giờ cộng bốn lần tồn cuối ngày, thêm 15 đơn vị mỗi người chuyển. Dùng 92% công suất danh nghĩa trong dự báo. Hòa chọn ít người chuyển hơn.
- Chọn việc đủ điều kiện chờ cộng dồn ít nhất 90 phút trước, lâu nhất trước. Sau đó chọn việc còn kịp theo hạn gần, ưu tiên ngắn nếu cùng hạn. Cuối cùng đến việc đã chắc chắn muộn, lâu nhất trước. So riêng các mốc 60, 90, 120 và tắt trên cùng lịch. Không được bỏ hồ sơ. Đây là bảo vệ thứ tự, không cam kết trần tuyệt đối.
- Kiểm tay. Một người, hai việc đến phút 0, lần lượt (thời lượng, hạn) là (30,20) và (10,25), không làm lại. EDF được 0, nhận việc ngắn trước được 1. Ngược lại, khi đang có một việc quá hạn chờ 90 phút và một việc mới đến chỉ vừa kịp hạn, bảo vệ việc cũ có thể mất 1 đúng hạn.
- Báo trung bình, độ lệch chuẩn mẫu, cực trị và thắng/hòa/thua theo cặp, khoảng t 95% mô tả từng tương phản. Không suy ra tần suất dịch chuyển ngoài đời hay hiệu quả thực tế. Báo riêng từng tình huống, không chỉnh sau xác nhận. Soát từng nhật ký JSON bằng đồng hồ phút độc lập. Lỗi ràng buộc hoặc sai tái lập phải điều tra, không loại ngày bất lợi.

## Ranh giới

Đổi ca linh hoạt là giả định mới có chi phí và cần thỏa thuận trước. Vẫn phải báo kết quả không đổi ca, đối chứng có cùng quyền và các lần thua. Mã và kết quả phát triển phải có dấu vân tay trước khi xác nhận. Mọi sửa đổi sau khóa phải có phiên bản riêng.

## Bổ sung đối chứng sau chạy thử 3401

Chỉ trong phân tích phát triển, thêm ngưỡng 23 hồ sơ chuyển ngay 24 người, kết hợp với EDF và với cùng quy tắc bảo vệ 90 phút. Đây là phép thử xem dự báo nhiều kịch bản có hơn một ngưỡng đơn dùng hết quyền điều động hay không. Giữ nguyên mọi phương pháp, thước đo và dãy đã định. Thử thêm thước đo phụ số đúng hạn trừ số chờ trên 120 phút nhân trọng số 0, 0,5, 1 và 2. Không dùng các thước đo phụ để thay điểm chính.
