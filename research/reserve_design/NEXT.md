# Đề xuất một thí nghiệm độc lập tiếp theo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Trạng thái đề xuất.** Chưa ấn định lịch hạt hoặc sinh bất cứ hạt xác nhận nào. Mọi ngưỡng dưới đây là quy ước cho bài mô phỏng. Cần phê duyệt và khóa thiết kế trước khi đánh giá độc lập.

## Khóa điều gì?

1. Giữ hai dãy theo [giao thức phát triển](PROTOCOL.md). Dùng cùng [nhiễu bao](FOLLOWUP.md) để hiệu chỉnh cả hai. Chỉ so sánh chính cách theo vùng và cách siết đều sau hiệu chỉnh. Giữ năm đối chứng lịch sử, phương án dùng tối đa và giữ nguyên để chẩn đoán. Không chọn người thắng theo bảng phụ.
2. Mỗi danh mục nhận các luồng độc lập cho đầu kỳ, hiệu chỉnh, đo biến cố chính, ước lượng độ lớn phần thiếu và điểm. Các phương pháp chia sẻ cùng nhiễu theo cặp. Chốt dãy, thứ tự, giá trị dự báo và dấu danh sách trước hiệu chỉnh. Chốt phương án được chọn trước khi mở nhiễu chấm. Mô đun chọn chỉ nhận đầu kỳ và bộ nhiễu hiệu chỉnh mô phỏng. Không truyền mã hạt, thế giới chấm, hiện thực hay dấu vết quyết định từ lần chạy khác.
3. Giữ α = 0,05, δ = 0,025 mỗi dãy trên từng danh mục. Với m = 1.024, chỉ nhận tối đa 37 biến cố hợp. Xác suất đuôi tại 37 là 0,020894 và tại 38 là 0,030169. Nếu xác suất thật của một ứng viên cố định là 3% hoặc 4% thì xác suất qua riêng phép thử lần lượt 89,05% và 29,65%. Khả năng đến được ứng viên ấy còn phụ thuộc các mức trước. Không báo đây là công suất của cả chính sách.
4. Khóa quy tắc lùi về phương án bão hòa, giới hạn thời gian, phiên bản phụ thuộc và quy tắc hòa. Từ chối sai trạng thái, sai trần, sai ngân sách, sai cận hoặc khác quyết định giữa các thế giới. Ghi sự cố và dừng khi có lỗi kỹ thuật. Không tự chuyển lỗi thành danh mục rỗng có rủi ro thấp. Nếu có thay đổi mã sau khi mở lô, đóng lô và yêu cầu thẩm định lại.

## Hai câu hỏi chính theo thứ tự

**Cổng 1.** Đánh giá tần suất vượt hợp vô điều kiện của **toàn thuật toán**, kể cả hiệu chỉnh và lùi. Mỗi danh mục mới chỉ góp một Bernoulli từ phép bốc nhiễu bao hoàn toàn độc lập sau chọn. Bốc các danh mục độc lập cùng luật. Đặt giả thuyết không là có ít nhất một trong hai phương pháp có tần suất từ 5% trở lên. Chỉ qua khi cả hai kiểm nhị thức một phía riêng đều bác ở 5%. Đây là phép giao các điều kiện. Nếu giả thuyết không đúng, phải có ít nhất một phương pháp ở phía xấu. Xác suất qua cả hai không lớn hơn xác suất bác sai phương pháp đó. Không dùng lập luận này để tuyên bố riêng lẻ phương pháp thuận lợi sau khi thấy một bên trượt.

Với 100 danh mục, cổng riêng chỉ cho phép 1 lần vượt, công suất khoảng 19,46% khi rủi ro thật 3%. Đề xuất **1.000 danh mục**. Khi đó ngưỡng riêng là 38, công suất tại 3% xấp xỉ 93,81%, tại 4% chỉ 41,35%. Nếu cả hai cùng 3%, cận dưới xác suất qua cả hai là 87,62% theo bất đẳng thức hợp. Không cần độc lập giữa hai phương pháp. Cỡ mẫu này có thể thiếu nếu rủi ro sát 5%. Không kéo dài sau khi nhìn số vượt. Nếu giới hạn máy chỉ cho phép 100 lượt, nên công bố ước lượng và bất định, không diễn giải việc trượt là bằng chứng chắc chắn vượt 5%.

**Cổng 2.** Chỉ sau khi cổng 1 qua, kiểm lợi ích. Đơn vị là một danh mục. Lấy U bằng trung bình ba hiệu S của hai chính sách tại cùng nhiễu ẩn của khung cũ. Đặt giả thuyết E[U] ≤ 0. Yêu cầu cận dưới một phía 95% theo t ghép cặp dương. Đây là xấp xỉ trung bình mẫu lớn theo danh mục độc lập có phương sai hữu hạn. Báo sai số chuẩn, trung vị, P10, số hòa và ảnh hưởng của 1% danh mục cực trị. Khi phương sai mẫu bằng 0, không tự cấp kết luận qua. Không dùng kiểm dấu để khẳng định trung bình. Thứ tự hai cổng kiểm soát xác suất tuyên bố sai theo mức của phép kiểm đầu tiên có giả thuyết đúng, với độ chính xác của phép kiểm trung bình khi đi đến cổng 2.

S vẫn lấy bình quân đều như Adaptive. Cổng rủi ro xét luật bao, cổng hiệu quả dùng ba thế giới cũ. Phải nói rõ sự không đồng nhất đó. Không quảng cáo ưu thế trên toàn dải cú sốc về lợi nhuận. Báo thêm điểm khi độ lệch chung bằng 0,15, biến thiên trọng số thế giới, giá phạt và mức lùi. Nếu mục tiêu chuyển thành kiểm hiệu quả trên luật khác, cần thiết kế riêng.

## Chẩn đoán và điều kiện dừng diễn giải

- Thêm 2.048 nhiễu phụ mỗi danh mục để ước lượng rủi ro có điều kiện, tần suất vượt tổng riêng, từng vùng, mức thiếu, đuôi 5%, mức dư trần, EL ngoài kế hoạch. Dùng trung bình chênh theo danh mục, sai số chuẩn theo danh mục, không nhân cỡ mẫu với 2.048. Không dùng lại 2.048 lần như một cổng bổ sung chọn chiến lược. Nếu muốn cấp chứng nhận đồng thời cho từng danh mục thì cần kế hoạch sai số riêng.
- Báo mức đệm thực, số lượt rà soát, thay đổi số hành động, lợi ích trước phí, phần tránh được và phần chi phí. Nếu hai phương pháp cùng qua cổng 1 nhưng một bên dùng nhiều ngân sách rủi ro hơn, chỉ tuyên bố hiệu quả **dưới cùng trần**, không tuyên bố ưu thế ở cùng rủi ro. Thử lưới mục tiêu 2%, 3%, 4%, 5% ở nghiên cứu phụ đã chốt trước để vẽ đường đánh đổi, không nội suy chọn ngưỡng cho kết luận chính.
- Dự trù khoảng 43 bài LP trên một danh mục, chưa tính đối chứng cũ. Nên xử lý nhiễu theo khối, gom các cột hồ sơ được chọn sau khi khóa dãy, lưu số đếm mỗi mức và dấu đầu vào, ưu tiên RAM nhỏ. Trước khi khóa, kiểm nghiệm công suất máy bằng dữ liệu phát triển. Không bỏ danh mục khó vì quá giờ.
- Phép bao chỉ dành cho thay đổi độ lệch chuẩn của cùng nhân tố chung. Kiểm ngoài giả định với hai vùng nóng đồng thời, nhiễu riêng tương quan theo vùng, sai trần hoặc sai hệ số sử dụng. Ghi rõ các thử này nằm ngoài chứng nhận. Nếu lỗi xảy ra ở đây, dừng diễn giải bên ngoài mô hình.
- Kiểm độc lập phải tái tạo cả lịch sai số, chỉ số đầu tiên bị dừng, thứ tự hòa, lựa chọn, chặn xác suất, sổ EL, điểm và bằng chứng cận. Thử sửa cả quyết định lẫn số đếm rồi tính lại dấu. Kiểm riêng dịch nhãn nóng, đổi trần chấm thành trần siết, lấy trung bình vùng thay cực đại và bỏ trường hợp lùi. Bộ kiểm thử phát triển hiện tại không thay cho kiểm độc lập đó.
