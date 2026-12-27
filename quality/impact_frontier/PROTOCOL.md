# RDL-121 · Phản biện phân bổ khi quỹ thay đổi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ghi trước lượt quét quỹ đầu tiên, ngày 27/12/2026. Đây là phân tích thăm dò nối tiếp [giao thức P10](../../research/uplift/PROTOCOL.md). Người viết đã biết kết quả một số quỹ trong ví dụ phần mềm và kết quả chung ở quỹ gốc. Không coi đây là một nghiên cứu xác nhận mới. Không đọc, chạy lại hay trộn thêm các hạt xác nhận.

## Mẫu và thời điểm

1. Dùng đủ 32 danh mục phát triển từ 8801 đến 8832, đúng thứ tự. Mỗi danh mục là một đơn vị phân tích. Tạo dự báo ngày 0 một lần bằng [giao diện chuẩn](../../impact/examples.py) với lịch sử trước đó. Giữ nguyên hai mô hình T và R, hệ số, lựa chọn phạt, người đủ điều kiện, phí và dự báo khi thay quỹ.
2. Quỹ từ 0 đến 6.144.000 đồng cho 90 ngày. Hai gói giá 4.000 và 12.000 đồng. Vì mọi mức chi đều chia hết cho 4.000, quét cả 1.537 quỹ bội 4.000 bao trùm mọi giới hạn nguyên đồng trong miền này. Không bắt buộc tiêu hết. Quỹ gốc là 3.072.000 đồng.
3. Với mỗi danh mục, lập và lưu trong bộ nhớ đủ năm lịch ở mọi mức quỹ trước khi gọi hàm kết quả. Không điều chỉnh theo kịch bản, không dùng kết quả của người trước để chọn cho người sau. Sau đó chấm cùng lịch ở `future`, `shock`, `null` theo [định nghĩa phần mềm](../../impact/README.md). Biến đều chung mỗi người giữ nguyên ở mọi quỹ, hành động và môi trường.
4. T và R tối đa tổng lợi ích dự báo làm tròn từng người đến đồng. Khi hòa, ưu tiên hành động có mã nhỏ hơn tại người có UID lớn nhất còn khác. `risk` dành gói 1 cho người có xác suất tiếp tục thấp nhất theo dự báo không hỗ trợ của T. `ratio` xếp lợi ích dương dự báo của T trên phí rồi lần lượt cấp nếu còn đủ quỹ, tối đa một gói mỗi người. `none` luôn không liên hệ.

## Kiểm chéo đã định trước

- Tách thuật toán cho quỹ tăng dần theo người cuối được chọn, đối chiếu giá trị tối ưu bằng quy hoạch động chi chính xác theo từng dòng. Kiểm các bài nhỏ bằng liệt kê trực tiếp cả lựa chọn khi hòa. Chấm mọi lịch bằng cả hai mô hình cố định để so lịch trên cùng thước đo. Kiểm các ràng buộc, điểm bằng số nguyên và tính không giảm của tối ưu từng mô hình.
- Sau khi khóa quyết định, cũng dùng hai cách tính cho cận lý tưởng biết xác suất ẩn, hành động nguyên, lợi ích kỳ vọng **không làm tròn**. Đây là cận cho giá trị kỳ vọng. Một lượt mô phỏng có thể vượt cận. Trường hợp `null` phải bằng âm chi và cận bằng 0.
- Đối chiếu mọi danh mục ở quỹ gốc với [nhật ký phát triển](../../research/uplift/development.jsonl). Dùng Node chạy nguyên [solver.js](../../docs/impact/solver.js) cho cả 32 danh mục ở 9 quỹ chuẩn 0, 4.000, 52.000, 768.000, 1.536.000, 2.304.000, 3.072.000, 4.608.000, 6.144.000 đồng và 6 quỹ kiểm biên 3.999, 12.000, 3.068.000, 3.072.001, 3.076.000, 6.143.999 đồng. Kiểm cả chuỗi hành động, số lượng, chi và điểm dự báo nguyên. Đối chiếu kết quả JavaScript ở quỹ gốc cho đủ năm phương pháp và ba chế độ. Phần mềm dùng cùng bộ sinh và mô hình với kiểm tra này. Kiểm độc lập tập trung vào giải, chọn và chấm.
- Mọi danh mục phải đủ mã, khớp thứ tự, chi đúng phí và trong trần, dự báo nguyên khớp tuyệt đối. Ngưỡng cho tiền thực và hòa khi so kỳ vọng hay kết quả một lượt là 0,00001 đồng, như trong bộ thử giao diện. Vi phạm phép kiểm thì dừng, không loại hạt. Sửa sau xem kết quả phải công khai.

## Thống kê mô tả

- Tại mỗi quỹ, báo trung bình ngang 32 danh mục cho số liên hệ, chi, điểm dự báo, giá trị kỳ vọng ròng, giá trị ròng ở một lượt, cận biết xác suất và số lần T bị từng đối thủ vượt trong môi trường cơ sở. Đếm số lần T thuộc nhóm cao nhất trong năm lịch, có thể hòa. Hiệu suất của cùng hai lịch phải được so trên cùng môi trường, không lấy hiệu hai điểm dự báo từ hai mô hình làm lợi ích thực.
- Tại từng danh mục, đếm lần giảm trên 1.536 bước tăng quỹ liền nhau của số liên hệ, mức chi, điểm dự báo theo chính sách, giá trị kỳ vọng và giá trị một lượt. Báo cả số danh mục có giảm. Tìm ví dụ cụ thể, ưu tiên bước gần quỹ gốc, hòa ưu tiên hạt nhỏ hơn rồi mức quỹ đầu thấp hơn. Kiểm tra cả trường hợp R hoặc `ratio` hơn T và trường hợp bỏ qua mọi hỗ trợ hơn T. Báo cả kết quả bất lợi. Không chọn mô hình hoặc quỹ mới bằng số liệu ẩn.
- Không xem các quỹ, phương pháp, người hay chế độ cùng danh mục là các quan sát độc lập. Không kiểm định nhiều điểm, không ước lượng hiệu quả ngân hàng, không đề xuất tự động áp dụng lên người thật.
