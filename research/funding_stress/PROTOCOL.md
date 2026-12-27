# RDL-108. Khớp kỳ hạn theo ngày thay cho tổng vốn-ngày

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giao thức phát triển ngày 27/12/2026, viết trước khi chạy phép so sánh mới. Đã biết kết quả công bố của P03 và các điểm yếu của mô hình cũ. Dùng lại đúng 30 hạt phát triển 4501–4530 của [nghiên cứu tái tục](../../pilots/deposits/PROTOCOL.md), không đọc hoặc chọn bất kỳ kế hoạch xác nhận nào. Không xem đây là xác nhận ngoài mẫu.

## Một giả thuyết

Trên cùng miền lựa chọn và cùng phép dự báo bền vững, **khớp vốn với nhu cầu từng ngày khi lập kế hoạch làm tăng giá trị ròng chấm theo ngày**. Thống kê chính là trung bình của 30 hiệu `dated − bucket` trong `base`. Điểm mỗi bên là trung bình 256 đường cùng nhiễu trong một danh mục. Báo hiệu, độ lệch chuẩn mẫu, khoảng t 95% mô tả với 29 bậc tự do, phân vị 10%, trung vị, cực trị và số thắng/hòa/thua theo ngưỡng 10⁻⁷ nghìn đồng. Hướng kỳ vọng dương. Nếu khoảng chứa 0, không kết luận có cải thiện ổn định. Tất cả so sánh khác là chẩn đoán. Không điều chỉnh cách chọn sau khi xem điểm. Không loại hạt bất lợi. Bất nhất giữa phép kiểm, thiếu hạt hay vi phạm quỹ phải dừng, lưu lỗi và giải thích khi sửa.

## Thông tin chung và giới hạn

Dùng lại bộ sinh giả lập và điều kiện P03. Mỗi hạt có 8.000 hồ sơ trước lọc. Mọi người trong nhóm có cùng quyết định. Giữ đủ 12 nhóm phân khúc × hoạt động × nửa tháng đáo hạn, mỗi nhóm chọn giữ nguyên hoặc mời tái tục 3, 6, 12 tháng với **20 điểm cơ bản năm cố định**. Đây là bài toán riêng về thời điểm. Không so như thể đã tối ưu đủ lưới 10/20/30 của P03 cũ. Nhóm trống chỉ được giữ nguyên.

Đơn vị tiền nghìn đồng. Tính giới hạn bằng số nguyên theo 0,01 nghìn và mẫu số chung 3.650.000. Tổng chi cam kết gồm 0,40 cho từng lượt mời và lãi cộng thêm nếu mọi người nhận không vượt 5 điểm cơ bản của tổng gốc đủ điều kiện P. Trần gốc mời ở từng kỳ là 42%, 60%, 40% P. Chỉ có các giới hạn trên và mỗi nhóm nhiều nhất một đề xuất là ràng buộc quyết định. Khoản hụt sau khi mở nhãn là rủi ro phải báo.

## Kế hoạch và đối chứng

Ngày 0 là 30/09/2026 giả lập. Sổ cũ đến hạn ngày d = 1 + mã gốc modulo 30. Ngày hết hạn e cộng 3, 6 hoặc 12 tháng theo lịch. Lãi đơn ACT/365 tính trên D = e − d. Nhu cầu theo ba kỳ có mức 1,8%, 3,0%, 2,2% P trong 91, 182, 365 ngày, bắt đầu lần lượt ở ngày 1, 12, 24 (ba đợt giải ngân giả định trong tháng). Số ngày bắt đầu và kết thúc đã chốt, không dùng nhãn. Quan sát đủ cả khi các khoản hết hạn. Không giả định tái tục thêm lần nữa.

Hai mốc chính cùng dùng dự báo p₀, p₁, nhân tố chuẩn chung ρ = 0,16 và 5 nút Gauss–Hermite như bản thích nghi. Cùng tính tiền ở từng nút trên lượng kỳ vọng có điều kiện, rồi lấy trung bình theo trọng số nút. Bỏ qua dao động riêng còn lại trong phép chặn. Bốn đường biên, trọng số và mục tiêu 80% trung bình cộng 20% mức thấp nhất giữ nguyên như [giao thức tiền gửi](../../pilots/deposits/PROTOCOL.md). Phương án danh nghĩa phụ dùng kỳ vọng biên, không tích phân, và chỉ đường cơ sở.

- `bucket` tối ưu robust như nghiên cứu cũ thu hẹp về 20 điểm, khớp mỗi kỳ bằng min(tổng vốn-ngày ròng, tổng nhu cầu vốn-ngày).
- `dated` tối ưu robust với tổng của min(vốn ròng khả dụng, nhu cầu) trên từng ngày cùng kỳ.
- `nominal` tối ưu khớp từng ngày theo dự báo danh nghĩa. `uniform` mời kỳ 6 tháng theo mã nhóm tăng dần khi còn đủ giới hạn. `keep` giữ nguyên.
- Tối ưu rời rạc chính xác trên bảng dự báo hữu hạn bằng kiểm hết tổ hợp, đối chiếu bằng cách duyệt độc lập không dựa vào trạng thái thư viện. Hòa đúng chọn bộ ba mặt nạ nhóm theo kỳ nhỏ nhất theo thứ tự từ điển. Soát số lựa chọn hợp lệ, danh mục tốt nhất và chênh tới cận kiểm. Không gán chứng nhận cho lợi ích ẩn.


## Sổ đối ứng và rủi ro

Với cùng ngưỡng mô phỏng, R₀ ≤ R₁ là cờ tự tái tục và nhận ưu đãi. Gốc A, tiền từ nguồn khác I = min(số dư khác, 0,21A). Sản phẩm thêm A(R₁−R₀), ngân hàng tăng ròng (A−I)(R₁−R₀). Giả định cơ sở người tự tái tục có thời gian nguồn vốn giống nhau trong hai trạng thái. Chỉ phần tăng ròng đóng góp các ngày [d + trễ, e). Ngày hết hạn không còn tiền. Ngày có hiệu lực được dùng ngay, các khoản cùng ngày bù trừ trước khi đo cuối ngày. Trễ làm vốn bị khóa tạm thời, không đổi ngày hết hạn hay phí.

Mỗi kỳ có tổng vốn-ngày ròng C trên thời hạn hợp đồng và phần khớp M theo phương pháp trên. Lợi ích = M nhân biên vốn năm. Phí vốn không khớp = (C−M) nhân 25 điểm, gồm cả phần tạm khóa. Trừ riêng 60 điểm trên I(R₁−R₀) nhân D và 20 điểm trên A R₁ nhân D. Chia tổng các tích với điểm cơ bản cho 3.650.000 rồi trừ 0,40 cho mọi lượt mời. Cùng trả phí cho người tự tái tục. Không cộng gốc vào lãi. Không thêm phạt cuối kỳ, không phạt thiếu vốn lần hai. Báo thêm chênh lệch do chấm gộp thay vì theo ngày cho cùng một danh mục.

Đo riêng khả năng đáp ứng dòng tiền gốc giả định, cho phép bù tiền giữa các kỳ, dù lợi ích thương mại chỉ ghi khi khớp cùng kỳ. Nhu cầu là phần cần tài trợ tăng thêm sau các nguồn nền. Dòng tiền ròng tại ngày t bằng vốn mới có hiệu lực trừ vốn trả lúc hết hạn, cộng phần nhu cầu kết thúc trừ phần mới giải ngân. Cộng dồn trên ngày, lấy phần âm đổi dấu là vốn cần bắc cầu. Báo đỉnh trên từng đường, xác suất đỉnh vượt đệm giả định 2% P, mức đỉnh thiếu sau đệm, trung bình 10% đỉnh thiếu cao nhất (CVaR 90%, lấy 25 đường và 0,6 đường tiếp theo), thời lượng thiếu. Không cộng các thiếu hụt theo ngày rồi gọi đó là tiền gốc. Sổ chỉ xét gốc tăng thêm và tách sổ phí. Không mô phỏng giao dịch trong ngày, tính thanh khoản của mọi tài sản hay bảng cân đối ngân hàng.

Thử giả định phụ trên cùng nhãn `base`. Nếu người vốn sẽ tự tái tục luôn chọn 6 tháng khi không mời, nay chuyển sang kỳ được mời thì sổ gốc chênh lệch thêm A R₀ nhân hiệu cờ tồn tại giữa hai kỳ. Tính lại đỉnh thiếu sau đệm như một phép thử hành vi. Không thay kết luận điểm vì chưa có mô hình giá vốn nền cho chuyển kỳ này.

## Thế giới sau khi chốt

Mỗi hạt giữ nguyên hồ sơ, 5 quyết định và các biến chuẩn gốc của [P03](../../pilots/deposits/population.py). Dùng 128 đường và đường đối dấu, cùng nhiễu theo khách giữa các cách chọn. Các thế giới đều dùng bộ chấm p₀, p₁ ẩn của P03. Không thể xem các đường và thế giới là mẫu độc lập.

| Chế độ | Biên theo kỳ | ρ | Ngày đầu ba nhu cầu | Trễ |
|---|---|---:|---|---:|
| base | 165, 190, 215 | 0,08 | 1, 12, 24 | 0 |
| lag | Như base | 0,08 | 1, 12, 24 | 7 |
| late | Như base | 0,08 | 31, 31, 31 | 0 |
| stress | 105, 130, 155 | 0,36 | 1, 12, 24 | 7 |
| reversal | 235, 165, 75 | 0,36 | 1, 12, 24 | 0 |

Hạt đầu 4501 dùng minh họa và kiểm chéo chi tiết. Chỉ ra trường hợp chênh nhỏ nhất trong cơ sở sau khi đo, gồm cả trường hợp không thua. Dùng phản ví dụ nhân tạo riêng nếu cần. Tài liệu phương pháp chỉ định hướng mô hình, không có dữ liệu khách hàng hoặc giá thực.

