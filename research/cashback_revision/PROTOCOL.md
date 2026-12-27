# RDL-79 · Giao thức phát triển P06 trước lượt tính phiên bản mới

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Hậu kiểm.** Đã biết kết quả [RDL-56](../cashback_cycles/README.md) và [RDL-72](../../quality/cashback_review/README.md), đặc biệt trường hợp mất kỳ mạnh do báo cáo đúng nhưng thị trường đảo hướng. Lặp lại đúng 30 hạt phát triển 5101–5130, 1.000 thẻ, bốn kỳ và một mốc cuối, cùng bốn kịch bản base, reversal, shift, iid. Không tìm hạt hay điều chỉnh theo kết quả mới. Chưa có xác nhận. Dùng giả định mô phỏng của [giao thức gốc](../cashback_cycles/PROTOCOL.md), [chẩn đoán](../cashback_cycles/SUPPLEMENT.md) và [phụ lục](../cashback_cycles/CONDITIONAL.md). Thêm kiểm báo luôn đúng trong đảo chiều như RDL-72. Giữ nguyên mã và bằng chứng trước.

## Điểm, giả thuyết và phép đo

Điểm là lợi nhuận sau mọi điều chỉnh quy về kỳ gốc, đồng nguyên cho cả nhóm, lớn hơn tốt hơn. Khớp tổng năm mốc hạch toán gồm lãi tạm và chênh lệch quyết toán trễ đúng một kỳ. Truy thu đã nằm trong chênh lệch. Quỹ chỉ giữ trần thưởng. So cùng đầu vào, cùng đường cầu, giữ lịch cũ của phẳng mặc định (baseline), phẳng hiệu chỉnh (reference), ứng viên Bayes RDL-56 (legacy), chỉ tiếp tục sau tín hiệu mạnh (simple) và không mở (none).

Tiêu chí chính là mức giảm thiệt hại đuôi khi đảo chiều. Với từng phương pháp, sắp tăng 30 hiệu điểm trừ reference trên reversal. Lấy trung bình ba hiệu thấp nhất. Mục tiêu là chỉ tiêu này cao hơn legacy. Đuôi hai phương pháp có thể gồm hạt khác nhau. Báo riêng trung bình ba lãi tuyệt đối thấp nhất, hạt tệ nhất, số lỗ và số lần kém lịch phẳng trên 5 triệu đồng. Không coi cải thiện đuôi tương đối là bảo đảm không lỗ tuyệt đối. Không chọn lại tham số sau khi xem kết quả.

Mỗi kịch bản báo cả trung bình, khoảng t mô tả theo hiệu ghép cặp, trung vị, P10, cực trị, thắng hòa thua và tổn thất trên các đối chứng. Tích phân trạng thái chung và tín hiệu hữu ích trên từng hạt để kiểm độ nhạy. Thử báo đúng, vô ích trên base và đúng trên reversal. Giữ nguyên nhiễu thẻ và toàn bộ cây khi tính điều kiện. Không gộp tình huống hoặc coi đường con là quan sát độc lập.

## Quy tắc dự kiến và giới hạn

Dùng cùng danh mục RDL-56. Chia quỹ thành hai khối kỳ (1,2) và (3,4), mỗi khối tối đa 70.000 đồng/thẻ. Trong một khối, chọn hành động đầu và ba phản ứng tùy tín hiệu, có tính dồn hóa đơn. Với mọi cặp trạng thái thật khả dĩ, lãi mô hình đại diện của từng cặp hành động phải ít nhất bằng lãi đại diện lịch phẳng hiệu chỉnh trừ B. Chốt B = 1.000.000 đồng mỗi khối cho nhóm, tương ứng 1.000 đồng mỗi thẻ. Đây là mức dung sai thiết kế. Kiểm độ nhạy ở B = 0, 4.000.000 và bỏ rào, giữ nguyên cách chia quỹ. Tối đa kỳ vọng theo xác suất cơ sở trên các cặp hợp lệ, ưu tiên thứ tự trần, ngưỡng, tỷ lệ thấp khi hòa. Không dùng nhãn kịch bản, hạt hay tín hiệu tương lai để ra quyết định. Cận 2B chỉ áp dụng trên bảng đại diện. Kiểm cả vi phạm cận trên dữ liệu chấm, tách khỏi vi phạm quỹ thực.

Tính tọa độ đảo chữ số bằng thương nguyên, giá trị đại diện nhân hai và trọng số nguyên đa chính xác. Dùng cây gốc nguyên trạng cho đối chứng cũ. Kiểm tất cả nhánh, kể cả nhánh chưa đi bị đổi rồi băm lại. Đối chiếu độc lập sổ, đầu vào, quyết định, phương pháp và trọng số. Dùng ca nhỏ, biên đồng, mất mốc cuối, kiểm tiền tố, độ nhạy và đối chiếu số gốc. Chỉ giữ kết quả phát triển đã kiểm, khóa tệp nguồn bằng SHA-256 chuẩn hóa LF để phát hiện thay đổi khi tái lập.
