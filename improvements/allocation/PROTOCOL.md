# P08 · Khi nào nên dừng điều chỉnh tỷ trọng?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi và mẫu khóa

Nghiên cứu sau [lô cũ 2401–2420](../../research/p08_followup/README.md). Không sửa P08 hoặc bảng cũ. Đơn vị của điểm là triệu đồng quy đổi mỗi năm. Mọi mức phí, lỗ và ngưỡng đều là giả định cho thí nghiệm, không phải khuyến nghị đầu tư.

[Thiết kế](design.json) dùng các dải hạt bao gồm hai đầu. Đã thăm dò 64 hạt 28901000–28901063, thử các kích thước và hướng chuyển, ước lượng trung bình thô hoặc từ log, nhiều mức co về cú sốc chung. Chọn quy tắc cố định sau thăm dò. Hạt xác nhận 289000001–289000512 và kiểm tra cận 289100001–289104096 tách biệt, chỉ mở sau khi lưu phiên bản. Loại khỏi phép ghép mọi lịch sử mà chia đều đã vượt trần 11,5%. Công bố mã từng lượt bị chặn, không thay hạt. Chỉ suy luận có điều kiện trên lịch sử so sánh được. Dừng cả lượt chạy nếu một quyết định còn lại không đạt kiểm toán, bộ giải lỗi hoặc thiếu dòng kết quả.

Mỗi hạt sinh 800 hàng lịch sử với hệ số cú sốc chung 0,38. Xóa cả hai hệ số cú sốc trước khi quyết định. Kiểm các phương án đã chuyển qua JSON bằng bộ kiểm P08. Sau đó dùng luồng chấm riêng, cùng số ngẫu nhiên giữa 3 mức 0,38, 0,60 và 0,90, cùng 1.200 hàng mỗi mức giữa mọi phương án. Phép thử thứ tư giữ dữ liệu 0,60 và nhân riêng tổn thất tất cả kỳ dài với 1,20, không chặn lại tại biên cũ. Đây là cú sốc ngoài họ phát sinh, không cộng vào cỡ mẫu. Kiểm lại điểm, phí, vượt trần và CVaR bằng phép sắp xếp riêng.

## Quy tắc và 14 đối chứng

Ký hiệu ô theo (dòng sản phẩm, kỳ, vùng), đánh số từ 0. Bắt đầu từ 1/24 mỗi ô. **fill** chuyển tối đa phần thanh khoản dư 8% vốn. Rút hết (0,0,3), phần còn lại từ (0,0,2). Tăng (2,1,0) tới trần 10%, phần còn lại tăng (2,1,1). Chuyển gộp để trả phí một lần cho mỗi đơn vị vốn thực chuyển. Cấu trúc này phụ thuộc thứ tự nhóm giả lập P08. Với mọi quy tắc cố định, nếu chạm trần lỗ lịch sử thì co toàn bộ bước về chia đều tới điểm xa nhất còn khả thi.

- **paired** cùng nguồn vốn, nhưng chia vào hai ô đích theo đúng lượng rút lần lượt của hai ô nguồn. Đây là đối chứng mạnh sau thăm dò. **short_move** dừng khi ô nhận đầu tiên đầy. **middle** cũng dừng tại đó, thay nguồn rút thứ hai bằng (1,0,3).
- **term** chuyển đều từ ngắn sang dài trong 12 cặp cùng dòng và vùng. **spread** chuyển từ dòng 0 ngắn sang dòng 2 dài, chia đều bốn vùng.
- **fixed** chia đều. **profit** tối ưu lợi nhuận. **empirical** tối ưu có phạt như P08. **free_fit** giải lại bài có phạt với phí bằng 0. Khi chấm, cả bốn đều chịu phí gốc 0,38%. **shrink10**, **shrink25**, **shrink50** đi 10%, 25%, 50% đoạn từ chia đều đến empirical.
- **smooth** hồi quy tổn thất trung bình theo hằng số và ba chỉ số nhóm. Lấy trung bình các hiệp phương sai log có cùng kiểu trùng dòng, kỳ, vùng. **cautious** pha 50% hiệp phương sai log với ma trận mọi phần tử bằng phương sai log bình quân. Ghép hai mômen danh mục thành lognormal rồi dùng SLSQP với giới hạn lịch sử gốc. Chỉ ghi nhận nghiệm khả thi. Không dùng hệ số tổn thất hay tương quan từ bộ sinh.

## Điều kiện dừng và cách đọc

Điểm bằng lợi nhuận sau tổn thất bình quân và phí, trừ 0,45 lần CVaR 95%. Chỉ tiêu chính là điểm fill trừ từng đối chứng ở 0,60. Dùng khoảng t ghép cặp hai phía theo hạt với Bonferroni cho 14 so sánh, độ bao phủ đồng thời danh nghĩa 95%. Chỉ gọi vượt tất cả khi mọi cận dưới dương. Chỉ tiếp tục thay thế đối chứng mạnh bằng quy tắc phức tạp hơn nếu mọi cận dưới vượt 0,25 điểm, tương đương 0,25 điểm cơ bản của quỹ. Đây là ngưỡng thực hành giả định đã chọn sau thăm dò. Chỉ gọi giữ được rủi ro nếu cả CVaR bình quân và số lần vượt trần không tăng so với chia đều trong cả bốn tình huống. Các khoảng khác là mô tả từng cặp. Không tinh chỉnh rồi chấm lại lô xác nhận.

So với chia đều, tách lợi thế trong mẫu, biến động do lỗ trung bình và điểm phạt đuôi khi chấm lại độc lập cùng phân phối, rồi chênh do đổi hệ số cú sốc. Đây là đồng nhất thức kế toán, không nhận diện nguyên nhân duy nhất. Cộng lại phí đã trả để tính điểm nếu miễn phí, giữ nguyên tỷ trọng. Phí hòa vốn theo phần trăm bằng 100 lần lợi thế trước phí bình quân chia cho vốn thực chuyển bình quân, không phải trung bình các tỷ số. Báo cả giải lại khi không có phí.

## Cận bổ sung chỉ dùng sau quyết định

Với 4.096 khối chấm độc lập mỗi mức, lấy a là fill đầy đủ trước khi co. Trên từng khối, lấy g bằng biên trước lỗ trừ tổn thất trung bình và 0,45 lần trung bình từng cột ở 60 hàng xấu nhất của a. Với mọi w, chính 60 hàng này tạo cận dưới cho CVaR của w. Bởi vậy chênh điểm w so với a trên toàn bảng chia cho vốn không vượt

    trung bình(g) · (w − a) − f (‖w − b‖₁ − ‖a − b‖₁)

với b chia đều và f = 0,0038/2. Tối đa hóa biểu thức tuyến tính từng đoạn với mọi giới hạn phân bổ, bỏ riêng trần lỗ lịch sử. Kết quả là cận trên số học cho bảng hữu hạn khi dùng chung một w. Đây không phải cận cho từng lượt hoặc cho fill sau khi phải co.

Để ước lượng độ bất định của cận, trừ khỏi mỗi g một hằng số bằng g · b. Dùng 75 khoảng t Bonferroni cho 24 tọa độ và g · (a − b) tại ba mức. Với bán kính r và h, cộng r · |w − b| + h vào biểu thức trên rồi tối đa hóa. Đây chỉ là ước lượng xấp xỉ dưới giả định các khối độc lập cùng phân phối. Không dùng cận hoặc danh mục của bài toán cận để chọn chính sách.
