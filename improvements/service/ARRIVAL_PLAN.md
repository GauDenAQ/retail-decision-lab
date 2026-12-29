# Kiểm tra mới khi khách đến theo lịch hẹn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Vì sao phải tách lô

Tập kiểm tra [ban đầu](PROTOCOL.md) đã được dùng để tìm cách xử lý hai điểm yếu. Có 144 cuộc hẹn chuyển từ sớm sang trễ 1–30 phút so với giờ hẹn. Nếu thay đổi mô hình để mọi người đến đúng vào giờ hẹn, áp dụng lại aligned làm 162 cuộc hẹn tốt chuyển xấu, gồm trường hợp bị hủy. Việc chỉ sửa phần đầu chắc chắn khỏi chờ không còn cải thiện trên giả định thứ hai. Vì vậy 512 ca đó chỉ còn là dữ liệu phát triển cho phần thử giờ đến.

## Cam kết trước khi chấm

- Dùng đúng 256 hạt từ 71844701 đến 71844956, cả hai đầu. Không trùng lô 704 ca đã dùng hay hai lô P07 trước đó trong kho. Một tiến trình, một luồng số học, giữ nguyên bộ sinh small, absence và cấu hình bộ giải R30 của giao thức trước. Lưu trạng thái bộ giải, không bỏ ca chạm trần. Chốt phiên bản mã chọn, danh sách hạt, sau đó niêm phong toàn bộ lịch trước khi chấm.
- Giữ nguyên lịch sử quan sát đến phút 125. Chỉ đổi quy tắc đến của việc chưa bắt đầu. Người không hẹn có mặt từ phút 125. Mỗi nhân viên chờ đến lúc khách có mặt, giữ nguyên thứ tự được chọn. Nếu biết thời điểm bắt đầu sớm nhất cộng thời lượng ước tính và 5 phút sẽ vượt ca, bỏ việc ngay để xét việc tiếp. Cùng đường thời lượng, cùng giờ đến cho mọi phương án. Thí nghiệm không mô tả quá trình khách tới trước phút 125.
- So sánh chính là **idle** với R30 khi khách đến đúng hẹn. Điểm sau phí, ngưỡng 30 phút và khoản 14.000 giữ nguyên. Chấp nhận nếu cận dưới khoảng t hai phía 95% của chênh lệch trung bình cặp theo ca lớn hơn 0, không tạo lượt xấu mới, không mất lượt đang được phục vụ, không tăng chờ ở bất kỳ lượt được cả hai phục vụ và không giảm điểm gốc từng việc. Thời điểm phục vụ sớm hơn được tính là ít chờ hơn chỉ khi dùng cùng giờ đến.
- **idle** đưa một việc sang chỗ trống chắc chắn đủ trước lúc người kế tiếp đến. Xét lỗ trống đầu tiên, thử từ việc xa nhất về. Kiểm mọi cặp đồng hồ sau chỗ cũ của việc được chuyển. Dừng khi không đổi được nữa hoặc đã thực hiện gấp đôi số việc trên tuyến. **robust** áp dụng cùng quy tắc cho mọi giờ đến nằm trong khoảng ±15 phút quanh giờ hẹn, cách nhau 5 phút. Miền sai số và các cấu hình đã được thăm dò trước trên các hạt cũ.
- Các đối chiếu phụ là aligned, xếp toàn tuyến theo giờ đến dự kiến có giữ thứ tự khi hòa, robust và idle. Cùng kiểm khi mọi người đến sớm 15 phút, muộn 15 phút hoặc mỗi người có sai lệch độc lập đều trên bảy mốc. Dùng bộ sinh Random của Python với hạt cộng 285, rút một lần cho mỗi mã việc theo thứ tự tăng dần sau khi chốt lịch. Không cộng các phép thử phụ vào cỡ mẫu. Trong các tình huống giờ đến sai, chỉ robust được yêu cầu bảo toàn kết quả từng người. Báo các trường hợp thua ở những cách còn lại.
- Thử phụ riêng trên giả định gốc mọi người sẵn sàng tại phút 125. So sánh aligned và punctual với R30. Punctual chặn mọi tăng thêm về số phút trễ dương của từng người. Vẫn có thể chuyển từ rất sớm sang sát giờ hẹn.
- Kiểm kết quả từng việc bằng hai cách chạy riêng. Các đối chiếu phụ là mô tả, không chọn lại phương án chính sau khi biết kết quả. Chưa có mô hình khách vắng hoặc tới ngoài miền quy định. Không áp dụng kết quả này cho ngân hàng thật.
