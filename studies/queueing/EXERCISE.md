# Bài giao kỹ sư · Phát hiện báo động nhầm khi chuyển ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Đề bài độc lập

Ngày dài 600 phút, 750 hồ sơ và 68 nhân viên. Mỗi người có một kỹ năng 0, 1, 2 hoặc đa kỹ năng 3. Có 17 người mở ca ở phút 0, số còn lại vào phút 240. Mỗi ca liên tục 360 phút. Ở phút 30, có thể chuyển 0–6 tổ từ phút 240 về phút 60. Mỗi tổ bốn người gồm đủ bốn loại kỹ năng. Không thay đổi ca đã bắt đầu.

Từ `studies.queueing.inputs.day`, bộ mô phỏng nhận danh sách hồ sơ, cờ sửa ẩn và dấu vân tay. Người lập lịch chỉ nhận lịch ban đầu, tải lịch sử và thống kê đã biết trước thời điểm quyết định. Hồ sơ lộ khi đến, gồm mã, phút đến, hạn, kỹ năng và số phút xử lý. Chỉ sau khi kết thúc lượt đầu mới biết có cần sửa. Lượt sửa đến sau 12 phút, cần kỹ năng chuyên môn kế tiếp theo vòng 0, 1, 2 và nửa thời lượng làm tròn lên. Hạn gốc giữ nguyên.

Hãy viết chính sách giảm thiệt hại khi một đợt đến sớm ngắn khiến trưởng ca tưởng cả ngày dịch sớm. Có thể dùng tổng số phút công đã đến theo kỹ năng trong nửa giờ đầu để bổ sung số đếm. Không dùng cờ sửa chưa tiết lộ, mã ngày hay thông tin về đợt đến tương lai. Không thêm nhân sự.

1. Tạo hai ngày nhỏ có cùng phần đầu. Một ngày cần nhiều công suất trong giờ cuối. Một ngày chủ yếu cần nhân sự trước phút 240. Chứng minh quyết định phút 30 phải giống nhau.
2. Tính tay lợi hại của từng lựa chọn chuyển ca trên cả hai ngày. Tìm lựa chọn giảm thiệt hại lớn nhất giữa hai ngày và nêu rõ thế nào là thiệt hại.
3. Viết quy tắc chọn hồ sơ có bảo vệ thời gian chờ, gồm cả lượt quay lại. Tìm một trường hợp mà bảo vệ hồ sơ cũ làm mất ít nhất một hồ sơ đúng hạn. Kiểm tra ngưỡng bằng đúng, trước một phút và sau một phút.
4. Nộp mã, giải thích, tệp quyết định, bộ kiểm toán tự tính điểm, một tệp sai cố ý và bảng chênh lệch theo ngày. Dùng các ngày phát triển 3401–3430 của cả hai tình huống. Giữ mã tham chiếu và tệp khóa nguyên trạng. Đo cả số chuyển, p95 chờ, chờ trên 120 phút, tỷ lệ đúng hạn của việc dài hơn 30 phút và số đúng hạn trên 100 giờ công.

Chạy bộ kiểm tham chiếu ở gốc dự án bằng `.\.venv\Scripts\python.exe -m pytest studies/queueing -q -p no:cacheprovider`. Bài làm thêm phải có kiểm thử riêng. Lệnh trên chỉ xác nhận bản tham chiếu.

## Thang chấm

| Hạng mục | Điểm |
|---|---:|
| Hai luồng cùng tiền tố, không nhìn trước, không đọc cờ bí mật | 25 |
| Mô hình điều động, vét cạn nhỏ, phân tích báo động nhầm | 25 |
| Tái hiện sự kiện, chống bỏ đói, bảo toàn và kiểm thử tệp bị sửa | 30 |
| Đối chứng công bằng, phân tích ngày thua, chi phí và khả năng tái lập | 20 |

Không đạt nếu đọc trước, vượt ca, làm mất hồ sơ hoặc chỉ chọn những ngày thuận lợi.

## Câu hỏi bảo vệ

- Khi hai ngày có cùng thống kê nửa giờ đầu, có thể phân biệt ngày dịch sớm kéo dài và ngày chỉ có đợt dồn việc ngắn không?
- Tại sao người rảnh vẫn có thể không giúp được hồ sơ đang chờ lâu nhất?
- Một người đa kỹ năng được giao hồ sơ trước người chuyên môn hẹp có thể gây thiệt hại thế nào?
- Tỷ lệ sử dụng nhân sự gần bằng nhau có đủ để kết luận hai lịch có chất lượng như nhau không?
- Nếu không được đổi giờ bắt đầu ca, phép so sánh nào còn hợp lệ?
- Nếu chỉ được xem một số trung bình, làm sao biết quy tắc đang gây hại cho nhóm việc dài?

[Đọc phân tích sau khi làm bài](RESULTS.md)
