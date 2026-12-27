# RDL-29 · Giao thức trước lượt chạy đầu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là nghiên cứu khám phá trong phần mềm, không phải kế hoạch thử nghiệm trên người. Chốt ngày 27/12/2026 trước khi sinh dữ liệu nghiên cứu. Không đọc mẫu xác nhận. Toàn bộ ngưỡng, kích thước và chi phí là giả định.

## Đơn vị so sánh

Hạt phát triển 4101–4130. Mỗi hạt tạo bốn luồng độc lập cho 7.200 nhãn lịch sử, 2.000 hồ sơ đợt đầu, 10.000 hồ sơ đợt sau và phân công thử. Mỗi đợt có người, nhu cầu ẩn và biến động riêng. Giữ mã chỉ trong từng đợt. Không ghép người theo số thứ tự. Mọi quy tắc trong một hạt dùng lại đúng các biến của hai đợt.

Giữ nguyên bộ học DR từ [RDL-25](../../studies/retention/PROTOCOL.md). Huấn luyện một lần trên lịch sử đã trưởng thành tại ngày 0, không cập nhật từ thí điểm. Lập danh sách theo điều kiện P10 rồi chọn tối đa 13% cả đợt theo lãi dự báo dương cao nhất, một hỗ trợ mỗi người. Giá trị nếu duy trì hoạt động, hai hình thức ngày 1 và ngày 7, phí 5 nghìn và kết quả sau 90 ngày giữ nguyên. Quỹ liên hệ tách theo đợt, 1.300 và 6.500 nghìn đồng. Không chuyển phần thừa.

## Thí điểm

Đợt đầu bắt đầu ngày 0. Tất cả người được chính sách dự kiến chọn tham gia thí điểm giả lập, không chỉ chọn người dễ liên hệ hoặc có dự báo cao nhất trong số đó. Phân tầng theo độ quen số dưới 0,5 và từ 0,5 cùng nhánh dự kiến. Trong từng tầng sắp theo giá trị khi không hỗ trợ dự báo tăng dần, phá hòa bằng mã. Ghép liền kề, mỗi cặp có đúng một người nhận hỗ trợ với xác suất 1/2. Người lẻ ở cuối tầng được tung đồng xu riêng. Không bỏ người lẻ. Mỗi khối dùng đồng xu riêng.

Kết quả nhị phân của nhánh thực sự nhận đến sau 90–95 ngày. Chỉ xem một lần vào cuối ngày 95. Nếu thiếu nhãn thì tạm dừng. Từ dữ liệu quan sát của thí điểm, tính lợi ích ròng trên mỗi người nếu toàn danh sách được hỗ trợ so với không ai nhận, dùng điểm AIPW với xác suất 1/2 và dự báo đã đóng băng. Tính riêng tác động lên duy trì hoạt động. Đơn vị độc lập là khối phân công. Nhiễu chuẩn xấp xỉ bằng căn tổng bình phương phần hiệu chỉnh theo khối chia số người. Báo thêm cận Hoeffding một phía theo phạm vi có thể của từng khối. Không xem kết quả đợt sau khi quyết định.

## Quy tắc và chi phí

Đợt sau bắt đầu ngày 96 và chấm sau 90 ngày. Người trong đợt sau được chọn theo đúng quy tắc ban đầu. Không điền bù khi một nhóm bị dừng. Bảng dưới xác định toàn bộ các cách trước khi tính.

| Quy tắc | Đợt đầu | Đợt sau |
|---|---|---|
| `none` | Không hỗ trợ | Không hỗ trợ |
| `immediate` | Toàn danh sách | Toàn danh sách |
| `point` | Ngẫu nhiên hóa | Mở nếu ước lượng ròng thí điểm dương |
| `lower95` | Như trên | Mở nếu cận dưới chuẩn một phía 95% của lãi ròng dương |
| `bounded95` | Như trên | Mở nếu cận dưới Hoeffding một phía 95% của lãi ròng dương |
| `group` | Như trên | Xét riêng hai nhóm quen số, mở nhóm khi cận dưới chuẩn của cả lãi ròng và duy trì đều dương, Bonferroni một phía 0,05/4 |

Mọi quy tắc thí điểm dùng chung một lần phân công. Không chọn quy tắc dựa trên hạt. Cần đủ 12 khối và cả hai phía có nhãn cho phạm vi tính hoặc giữ đóng. Phí quản lý thí điểm là 120 nghìn cộng 0,5 nghìn cho mỗi người được phân công, gồm cả đối chứng. Khoản này cùng phí liên hệ thực trả trừ đúng một lần trong điểm, kiểm cả trần tổng của đợt đầu. Cận mở chỉ xét phần tăng ròng tương lai theo giả định chuyển được tác động, không trừ lại phí đã chi. Chi phí hỗ trợ giả định gồm toàn bộ chi phí kênh. Không chiết khấu, không mô phỏng thời gian chờ ngoài hai đợt.

## Chế độ sau quyết định

Độ dịch log-odds áp dụng cho hai nhánh hỗ trợ, nhánh không hỗ trợ đứng yên.

| Chế độ | Đợt đầu | Đợt sau |
|---|---:|---:|
| `stable` | 0 | 0 |
| `decline` | −0,8 | −0,8 |
| `reversal` | 0 | −0,8 |
| `uneven` | −1,2 chỉ với nhóm ít quen số | −1,2 chỉ với nhóm ít quen số |

Dùng cùng hồ sơ và biến đều giữa các chế độ. Hai chế độ đầu cho quan hệ tương đối ổn định giữa hai đợt, hai chế độ sau thử điểm yếu ngoài thời gian và theo nhóm. Tham số −0,8 có thể đảo dấu trung bình, không buộc mọi người đều chịu hại.

## Báo cáo

Tiền tính bằng nghìn đồng. Điểm chính là tổng kỳ vọng tăng thêm cả hai đợt theo xác suất ẩn của các hành động đã chọn, trừ phí. So `lower95` trừ `immediate` cùng hạt từng chế độ, thêm `none` và mọi đối chứng. Báo trung bình, độ lệch chuẩn, khoảng t 95% mô tả, phân vị 10%, trung vị, cực trị và thắng/hòa/thua. Không cộng bốn chế độ như mẫu độc lập, không chọn riêng chế độ thắng. Không kiểm giả thuyết xác nhận.

Tách phí, kết quả kỳ vọng và phát sinh, số liên hệ làm giảm xác suất hoạt động, số mất hoạt động trong mô phỏng và số không bù phí ở từng đợt. Đo theo nhóm, tỷ lệ mở, mở dù đợt sau lỗ, dừng dù đợt sau lãi, mức chênh do thiếu thông tin. So hiệu duy trì thí điểm với so sánh sai lệch dùng nhóm bị loại. Kiểm mốc nhãn, đổi chế độ sau thí điểm, sửa phân công, điểm và quỹ. Kiểm chứng trọng số và sổ kết quả từ JSON không gọi lại bộ giải. Chỉ dùng một luồng, không đo tải.
