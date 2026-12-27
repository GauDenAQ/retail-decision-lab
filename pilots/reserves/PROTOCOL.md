# RDL-39 · Thiết kế trước thực nghiệm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chốt ngày 27/12/2026 trước khi sinh danh mục phát triển. Mọi tham số là giả định đào tạo D. Điểm chính và cấu hình P04 kế thừa [RDL-21](../../studies/capital/PROTOCOL.md). Không dùng để tư vấn hay ra quyết định tín dụng thật.

## Câu hỏi và thước đo

Việc chặn đồng thời cú sốc chung và một vùng tập trung có giảm phần vượt vốn tổng, vùng và phần thiếu ở đuôi không? Phải đánh đổi bao nhiêu thu ròng và điểm khi nhu cầu tăng, giữ nguyên hoặc giảm?

- Chốt một danh mục tại đầu kỳ, đo phần tăng thêm trong 12 tháng. Giữ nguyên, tăng bậc thấp/cao hoặc chuyển rà soát theo P04. Không nhận thông tin mới trong kỳ. Mỗi hồ sơ tối đa một hành động, đúng điều kiện đủ, khả năng chi trả và đề xuất P04. Giới hạn cứng khi lập kế hoạch là C = 55n vốn tổng, R = 0,31C mỗi vùng, EL = 5n và ⌊0,02n⌋ lượt xem xét. Tiền tính bằng nghìn đồng.
- Điểm S = G − 0,02H − E. G là thu ròng P04 sau biến động đã trừ EL một lần. H là C trừ phần vốn dự báo đã phân bổ, gồm cả phần lẻ. Với vốn sau biến động theo vùng y, E là số lớn hơn giữa phần dương của Σy − C và tổng các phần dương yᵣ − R. Không trừ thêm EL hoặc phạt trùng. Vượt vốn và EL sau biến động không tính vào lỗi kế hoạch. Không thay mức phạt khi xem kết quả.
- Phép chính là chênh điểm candidate trừ reference trên base. Cũng báo từng tình huống, từng đối chứng, thu trước phạt, phí giữ chỗ, phần thiếu, số lượt và quy mô vượt tổng, vùng, EL, trung bình ba phần thiếu cao nhất của mỗi phương pháp trên 30 danh mục. Chênh lệch đuôi so phân phối từng phương pháp, không coi hai nhóm ba seed xấu nhất là cùng nhóm. Báo cả khi thua, không tối ưu lại theo điểm chấm.
- Trên mỗi tập 30 chênh lệch theo seed, báo trung bình, độ lệch chuẩn mẫu, khoảng t hai phía 95% nếu độ lệch chuẩn dương, trung vị, phân vị 10%, cực trị và số thắng/hòa/thua với ngưỡng tuyệt đối 1e−8. Không gộp ba tình huống thành 90 quan sát độc lập. Không kiểm định nhiều giả thuyết ở đây.

## Thế giới giả lập và chống rò rỉ

- Dùng 30 seed phát triển 4201–4230 và bài nhỏ tự tạo. n = 3.000 trên mỗi seed, cùng bộ sinh và dữ liệu trước chốt của P04. Không truy cập tập xác nhận. Mọi phương pháp chỉ nhận đề xuất, hồ sơ quan sát được và giới hạn. Không truyền seed, nhãn tình huống, nhiễu ẩn hay điểm chấm cho bộ chọn.
- Sau khi khóa quyết định mới xác định vùng h = ⌊4u₀⌋ từ số đều ẩn đầu tiên của luồng chấm P04. Không dùng mã hồ sơ làm tín hiệu. Giữ nguyên PD, độ nhạy và các nhiễu gốc. Nhân nhu cầu ẩn trước khi chặn xác suất dùng ở 1. Base giữ nguyên P04. Shift nhân 1,20 toàn danh mục và dùng 1,45 tại h (tăng 20% và 45% so với gốc). Reversal nhân 0,80 và 0,55 tại cùng h. Hai tình huống đối xứng theo mức thay đổi hệ số, không giả định dòng tiền đối xứng. Dùng phép chấm phụ tăng đồng đều 10% để nối với nghiên cứu trước, không thay shift.
- Bắt buộc cùng mã băm đầu vào và cùng chỉ số quyết định từng phương pháp giữa cả ba tình huống. Bộ kiểm tra phải đọc lại JSON, tự dựng hồ sơ và chi phí, kiểm lại cận cùng các chỉ tiêu. Cố tình sửa nghiệm và tính lại checksum. Mọi lỗi cứng đều phải báo lỗi, không thay seed.

## Phương pháp chốt trước

- baseline là P04.solve nguyên bản không đệm. reference là cùng P04.solve với trần tổng và từng vùng còn 95%. scenario_v2 là nghiệm của mô hình kịch bản RDL-21 gốc, kể cả các lựa chọn dự phòng cũ. fixed_10 giữ 10% làm đối chứng thận trọng đơn giản. Mọi phương pháp đều chấm trên trần gốc.
- candidate tối đa hóa thu danh nghĩa trừ phí 0,02H và yêu cầu không thiếu vốn với mọi cú sốc trong tập thiết kế. Mỗi hệ số vốn lấy từ EAD tại xác suất sử dụng đã chặn, với hai mức nhân u là 1,16 và 1,32. Gọi Bᵣ là tổng vốn vùng ở mức đầu, Dᵣ là phần tăng lên mức sau. Tập bất định cấp vùng là 0 ≤ yᵣ ≤ Bᵣ + zᵣDᵣ, 0 ≤ zᵣ ≤ 1, Σzᵣ ≤ 1. Đây là nội suy trên vốn sau chặn. Không áp một xác suất bảo đảm. Bảo vệ mức tăng chung lớn hơn phép thử 10% cũ và thêm một phần tăng bằng mức chung tại một vùng bất kỳ. Các hệ số độc lập với h và kết quả chấm.
- Tương đương ΣBᵣ + max Dᵣ ≤ C và Bᵣ + Dᵣ ≤ R với mọi r. Giải thư giãn tuyến tính thưa, sửa nghiệm khả thi và cung cấp cận đối ngẫu kiểm lại được. Không tuyên bố tối ưu nguyên từ LP. Hết thời gian thì dùng phương án khả thi và báo trạng thái. Kiểm tra dạng thu nhỏ bằng liệt kê độc lập và kiểm tra cận khi nằm ngoài tập bảo vệ.
- Phân tích phụ theo cùng seed. So bỏ phần tăng riêng (ngân sách 0 vùng), ngân sách 1 và 4 vùng, thay biên tăng bằng 8% / 16% / 24% cho mỗi bậc tại ngân sách 1. Tách chi phí sửa nghiệm, độ chênh tới cận và tỷ lệ vùng vượt. Cùng dữ liệu cho mọi nghiệm. Không thay cấu hình chính từ bảng phụ.
- Đo thời gian API, chấm lại, kích thước bản ghi, đỉnh bộ nhớ tiến trình nếu có. Chạy tuần tự một luồng. Lưu mã băm nguồn và dấu vết theo cặp, khóa trước bàn giao. Kết quả phát triển chỉ là kiểm tra nội bộ.

## Phụ lục RDL-46 trước xác nhận

Phần trên giữ nguyên thiết kế phát triển. [Quy ước chung](../CONTRACT.md) quy định **chỉ tiêu chính cho xác nhận** là trung bình số học ba hiệu điểm `candidate − reference` của `base`, `shift` và `reversal` trong từng hạt, sau đó so sánh theo hạt. Ba tình huống cùng hạt là một cụm. Phân tích riêng `base` vẫn là phép chính đã đăng ký của giai đoạn phát triển và là chỉ tiêu phụ khi xác nhận. Không đưa phép tăng đều 10% vào hiệu ứng chính.

Bộ giải nội bộ vẫn báo phương án dự phòng khi hết thời gian. Cổng đánh giá chỉ nhận đủ năm trạng thái `FEASIBLE` và chứng nhận cận đầy đủ cho phương án mới, như điều kiện đã dùng trong thực nghiệm phát triển. Hết thời gian phải báo lỗi, dừng lượt, không thay hạt. Kiểm toán độc lập kiểm công thức, các điều kiện cần của chính sách và cận. Bước tái giải riêng với mã đã khóa kiểm nguồn gốc quyết định.

