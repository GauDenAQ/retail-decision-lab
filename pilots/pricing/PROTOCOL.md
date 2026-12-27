# P02 · Chọn một biểu phí chung khi dự báo sai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giao thức RDL-43 chốt trước mọi phép đo phát triển ngày 27/12/2026 giờ Hà Nội. Không chỉnh v1/v2. Không dùng để định giá cho khách thật. [Quy ước ghép cặp](../../studies/CONTRACT.md) áp dụng với ba tình huống thay cho hai.

## Câu hỏi và phương án

Mỗi hạt tạo 1.000 hồ sơ qua make_world. Thông tin lúc chốt gồm id, phân khúc gốc 0–2, thu nhập, số dư, chi tiêu, mức hoạt động và mức dùng kênh số theo P02. Tất cả phương án dùng duy nhất dữ liệu này và cùng danh mục [P02](../../projects/P02/market.py). Một biểu phí cho toàn thị trường giữ nguyên 12 tháng, miễn toàn bộ khi số dư giả lập đại diện cho kỳ đạt ngưỡng. Không phân biệt theo cá nhân hoặc nhóm. Khách chọn tối đa một gói hoặc giữ dịch vụ cũ, dùng lẻ, ngừng dùng. Dùng logit nhiều lựa chọn với mẫu số chung. Đơn vị nghìn đồng cho cả kỳ, trừ lợi nhuận cơ sở của các lựa chọn ngoài và phí vận hành 0,85 mỗi tháng trên mỗi hồ sơ cho mỗi bậc mở. Không cộng doanh thu cũ lần nữa.

Có hai bậc bắt buộc và một bậc tùy chọn. Mỗi bậc có 3 mức giá × 2 ngưỡng × 2 quyền lợi theo P02. Tổng cộng 12 × 12 × 13 = 1.872 danh mục. Ưu tiên thứ tự niêm yết P02, bậc ba trống đứng trước trong từng cặp. Bốn chính sách và một đối chứng phụ đều được xác định trước khi chấm.

- baseline giữ hai gói gốc chỉ số 4 mỗi bậc, phí 25 và 65 nghìn/tháng, ngưỡng 15.000 và 45.000 nghìn, quyền lợi mức 1.
- reference tối đa hóa lãi kỳ vọng G ở hàng danh nghĩa. Đây là đối chứng chính.
- candidate tối đa hóa điểm bền vững âm của hối tiếc lớn nhất. Mỗi trạng thái w có cận trên U(w) là lãi cao nhất trong 1.872 danh mục. Điểm của danh mục d là min theo w của G(d,w) − U(w). Hối tiếc là mức lợi ích bỏ lỡ so với biết trước trạng thái. Càng gần 0 càng tốt.
- guard dùng cùng mục tiêu và cận U, thêm điều kiện hai bậc đầu không tăng phí hay ngưỡng miễn so với biểu cố định. Bậc ba vẫn tùy chọn. Đây là điều kiện về thiết kế sản phẩm, không bảo đảm nhóm nào cũng tốt hơn. Không đưa nhãn nhóm vào tối ưu.
- worst tối đa hóa mức lãi thấp nhất trong sáu trạng thái, giúp phân biệt hối tiếc với lãi tối thiểu.

Duyệt đủ mọi danh mục. So sánh mục tiêu kế hoạch sau làm tròn tới 0,000001 nghìn đồng để ổn định số học, chọn chỉ số nhỏ nhất khi bằng nhau. Trình kiểm độc lập đối chiếu lựa chọn, điểm mỗi trạng thái, cận, thứ tự ưu tiên, chỉ tiêu chấm và ràng buộc bằng cách tính riêng, không gọi bộ giải.

## Sáu trạng thái kế hoạch cố định

Mỗi bộ ba liệt kê theo phân khúc gốc. Tỷ trọng nhân số hồ sơ từng nhóm, sau đó chuẩn hóa tổng khối lượng về 1.000. Nhạy phí nhân hệ số bất lợi của giá trong tiện ích, không đồng nhất với độ co giãn cầu. Dùng quyền lợi nhân xác suất sử dụng trước khi chặn từng tháng. Cầu nhân cả mức dùng lẫn trọng số chọn. Số dư nhân trước kiểm miễn, không đổi phân khúc.

| Trạng thái | Tỷ trọng | Nhạy phí | Dùng | Cầu | Số dư |
|---|---|---|---:|---:|---:|
| Danh nghĩa | 1, 1, 1 | 1, 1, 1 | 1 | 1 | 1 |
| Cầu yếu | 1.4, 1, 0.75 | 1.55, 1.35, 1.2 | 0.9 | 0.9 | 0.8 |
| Dùng nhiều, miễn nhiều | 1.4, 1, 0.75 | 1.55, 1.35, 1.2 | 1.25 | 0.9 | 1.25 |
| Đổi cơ cấu | 0.75, 1, 1.4 | 0.8, 0.85, 0.9 | 1.3 | 1.1 | 1.25 |
| Dùng dồn | 1, 1, 1 | 1.25, 1.25, 1.25 | 1.5 | 1 | 1.45 |
| Cầu mạnh | 0.75, 1, 1.4 | 0.8, 0.85, 0.9 | 0.8 | 1.1 | 0.8 |

## Chấm sau khi chốt

Hệ số cầu và nhạy phí ẩn lấy từ truth của make_world. Nhân thêm số dư với exp(0,18 Z − 0,18²/2), Z chuẩn độc lập từ truth["rng"]. Cùng hạt giữ nguyên hồ sơ, nhiễu, lựa chọn, mã băm đầu vào và toàn bộ điểm kế hoạch. Chỉ bộ chấm biết các hệ số nhân bổ sung dưới đây. Cấu hình là giả định thử tải, không có ước lượng từ dữ liệu thực.

| Tình huống | Tỷ trọng | Nhạy phí | Dùng | Cầu | Số dư |
|---|---|---|---:|---:|---:|
| base | 1, 1, 1 | 1, 1, 1 | 1 | 1 | 1 |
| shift | 1.6, 1, 0.45 | 1.9, 1.55, 1.2 | 1.3 | 0.85 | 1.3 |
| reversal | 0.45, 1, 1.6 | 0.65, 0.75, 0.9 | 0.7 | 1.15 | 0.7 |

Phép so chính là candidate − reference trên base. Điểm sau chốt là lãi đóng góp kỳ vọng trong thế giới ẩn sau mọi chi phí, càng cao càng tốt. Giữ cả lần thua. Báo thêm mức xấu nhất trên ba tình huống của mỗi hạt, không suy rộng ra mọi thị trường. Chỉ khi trung bình và cận dưới khoảng t mô tả của phép so chính đều dương mới nêu tín hiệu tốt ở cơ sở. Báo riêng các tình huống phụ dù xấu đi. Không chọn lại phương pháp hay tham số theo kết quả.

Báo tổng phí, chi phí quyền lợi, số khách kỳ vọng chọn từng gói, lựa chọn ngoài, miễn phí, mất miễn và thu nhập nhóm giả lập dưới 9.000 nghìn/tháng. Theo dõi tỷ lệ phí tháng phải trả vượt 0,5% thu nhập trên toàn nhóm, kể cả người không mua. Ghi thêm số dự kiến thuộc diện này và tỷ lệ mua để tránh nhầm giảm số khách mua với cải thiện khả năng tiếp cận. Ngưỡng chỉ là giả định giám sát, không gán tình trạng dễ tổn thương cho người thật. Kết quả xấu sau quyết định được ghi riêng với lỗi cứng khi lập kế hoạch.

Phát triển dùng 30 hạt 4601–4630, cụm là hạt. Báo số thắng, hòa trong 10⁻⁸, thua, trung bình, độ lệch chuẩn mẫu, khoảng t 95% theo cặp khi có phương sai, trung vị, phân vị 10%, cực trị. Tách riêng ảnh hưởng từng yếu tố bằng cách chỉ bật một cột của shift trên base. Đánh giá hối tiếc thực nghiệm bằng duyệt lại toàn lưới trên thế giới ẩn sau chốt trong phân tích phát triển. Hai kiểm tra này chỉ để giải thích. Không hiệu chỉnh lại, không xem tập xác nhận. Kiểm tay trường hợp một hồ sơ, vét cạn nhỏ, so P02 gốc, sửa nghiệm giả, thay đổi tương lai và tái lập. Dừng nếu có lỗi, lưu dấu vết và mô tả lần chạy lại.
