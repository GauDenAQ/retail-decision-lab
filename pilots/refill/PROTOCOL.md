# RDL-41 · Giao thức trước lượt phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và dữ liệu

Chốt phương pháp trước khi tính điểm. Liệu cập nhật lịch tồn quỹ từ số bó đã phục vụ và tồn quan sát được có giúp khi cường độ cầu thay đổi? So sánh chính là điểm lịch cập nhật có xử lý cạn máy trừ điểm lịch nhiều kịch bản cố định ở mức gốc. Phân tích riêng khi cầu giảm và đảo chiều. Không dùng tập xác nhận để chọn tham số.

Giữ 180 máy, 42 ngày lịch sử đầu vào đã che dữ liệu thiếu và trễ của P13, 14 ngày thực thi từ 0 đến 13, tối đa 604 lượt trên toàn kỳ cho mọi lịch. Mọi lịch dùng cùng sức chứa, tồn đầu và mục tiêu cuối của P13. Chi phí mỗi chuyến 25 kể cả chuyến rỗng, giữ mỗi bó cuối ngày 1, mỗi bó thiếu thực và mỗi bó hụt mục tiêu cuối kỳ 12. Đơn vị nghìn đồng. Không thêm mức phạt, phí tái lập hay chuyến giả để dùng hết quỹ. KPI chính là âm tổng bốn khoản. Theo dõi số lượt thực dùng, tỷ lệ đáp ứng theo bó, tồn, thiếu, lượng nạp, tồn cuối, số máy-ngày cạn và chi phí từng khoản.

- `base` dùng đúng cường độ 100% của P13.
- `shift` giảm 60% tức còn 40% từ ngày 0. Đo thêm cường độ 60% chỉ trong phân tích phát triển để đối chiếu RDL-23.
- `reversal` giống hệt `shift` trong bảy ngày đầu. Từ ngày 7 cường độ tăng lên 160% mức gốc. Giữ cú sốc chung theo ngày và riêng theo máy, rút lại đếm Poisson cho phần sau bằng luồng tương lai sau khi đã sinh đường cầu thấp.

Mọi phương án cùng một dãy cầu ngoại sinh trong một cặp. Chỉ lớp chấm biết nhu cầu thực. Chốt lịch ban đầu trước khi mở bất kỳ ngày tương lai nào. Không truyền hạt giống, nhãn, hệ số cú sốc, lượng bỏ lỡ hoặc ngay cả cờ cầu vượt tồn cho chính sách. Sau mỗi ngày chỉ thấy lượng có sẵn trước khi phục vụ và lượng đã phục vụ, từ đó suy ra tồn cuối. Chưa có thông tin cạn máy trong lịch sử P13 trước ngày 0.

## Chính sách đã định trước

1. `baseline` là lịch dự báo tất định P13. `reference` là lịch nhiều kịch bản cố định của RDL-23, giữ nguyên thuật toán của cả hai.
2. Cả bốn lịch cập nhật đều thực thi cùng bốn ngày đầu của `reference`. Đầu các ngày 4, 7, 10, chốt lại phần còn lại trước khi thấy cầu ngày đó. Dùng quan sát từ mốc trước tới hết ngày liền trước. Không hủy lượt đã thực hiện, không phục hồi suất đã dùng. Không có phí sửa lịch tương lai.
3. `simple` lấy tổng đã phục vụ chia tổng dự báo của cửa sổ sau khi thêm cùng một lượng làm trơn vào tử và mẫu. Cập nhật dự báo điểm, giải P13 cho phần còn lại và cộng hai bó có chặn trần.
4. `state` chỉ thay tồn và quỹ còn lại, hệ số cầu bằng 1. `naive` dùng cùng hệ số như cách đơn giản. `candidate` ước lượng hệ số chung bằng hợp lý Poisson cho số đếm bị kiểm duyệt phải. Khi lượng đã phục vụ bằng tồn khả dụng dương, chỉ biết cầu ít nhất bằng mức này. Tồn khả dụng 0 không cho thông tin về cầu. Dùng hệ số trong [0,2 đến 2], phạt lệch so với 1 bằng h(r − log r − 1) với h bằng nửa tổng dự báo trung bình một ngày của mạng trong cửa sổ. Hai tỷ số thô cộng h vào tử và mẫu và dùng cùng giới hạn.
5. Ba lịch nhiều kịch bản cập nhật lấy trung bình dự báo nhân r, độ lệch trên 128 đường dự báo nhân căn r, chặn không âm rồi làm tròn nửa lên. Tạo lại tập lịch theo đoạn RDL-23, thêm phương án tiếp tục phần chưa thực hiện của chính lịch đã chốt gần nhất. Tính lại tồn chuyển tiếp trước khi phân bổ quỹ. Chỉ khẳng định khả thi.
6. Thử tín hiệu giảm giả trên chính cầu gốc bốn ngày đầu. Giới hạn quan sát nhân tạo còn hai bó mỗi máy-ngày và thử riêng tình huống không còn bó nào. Đo hệ số và số trường hợp giảm nhầm dưới 0,8. Đây là kiểm tra bộ ước lượng, không đưa trần giả vào điểm 14 ngày. Phân tích phần đảo pha theo thời đoạn, so các lịch dùng cùng và khác quy tắc nhận diện cạn.

## Kiểm tra và báo cáo

Hạt phát triển 4401–4430, không chọn lọc. Một hạt là một đơn vị ghép cặp. Báo trung bình, độ lệch chuẩn mẫu, trung vị, phân vị 10%, cực trị, khoảng t hai phía 95% mô tả nếu không suy biến, đếm thắng/hòa/thua với sai số 10⁻⁸. Không gộp các mức cầu cùng hạt thành mẫu độc lập. Tái lập từ cấu hình và dấu vân tay. Không tự ký nghiệm thu.

Bộ kiểm độc lập đọc JSON, dựng lại dữ liệu, kiểm các mốc, tín hiệu đã thấy, hệ số, cân bằng tồn, chi phí và ràng buộc. Thử đổi cầu ẩn mà không đổi lượng quan sát, đổi tương lai sau mốc, sửa tệp sai, kiểm tay và vét cạn nhỏ. Báo chi phí thời gian, bộ nhớ, ví dụ thua và giới hạn. Chỉ chạy một luồng tính toán. Không dùng dữ liệu, ngày, địa điểm, tổ chức vận hành hay thiết bị thật.

## Phụ lục · Phân biệt hai vòng trước xác nhận

Chỉ tiêu chính (primary) đã định của **vòng phát triển** giữ nguyên là hiệu điểm candidate trừ reference ở mức cầu gốc (base). Báo cáo phát triển có thêm cách gộp cụm để đối chiếu với thiết kế chung, không thay thế chỉ tiêu ban đầu. **Vòng xác nhận** theo [giao thức chung](../CONTRACT.md) lấy trung bình số học ba hiệu điểm candidate trừ reference trong cùng hạt ở base, shift và reversal làm chỉ tiêu chính. Mỗi hạt tạo một cụm. Tình huống bổ sung còn 60% không tham gia. Hiệu hai điểm xấu nhất là chỉ tiêu phụ. Phụ lục này được thêm sau khi lưu dấu vân tay của lượt phát triển nên mã băm PROTOCOL.md khi đó chỉ áp dụng cho phần trước phụ lục.
