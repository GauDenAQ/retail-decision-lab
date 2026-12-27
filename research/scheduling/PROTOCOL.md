# Thử nghiệm phát triển cho mô-đun điều phối mới

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giữ nguyên [hợp đồng điểm và cận](../../dispatch/CONTRACT.md), mã gốc và dữ liệu đánh giá đã công bố. Chỉ dùng đầu vào lập lịch, không đọc kết quả tương lai hay kho mẫu xác nhận. Đây là nghiên cứu kỹ thuật về chuyển từ một bài toán tổ hợp sang lịch khả thi. Không đánh giá tác động kinh doanh.

## Câu hỏi

1. Có thể giảm chi phí giải bài tuyến tính bằng cách cố định tạm các khách ít khả năng đổi rồi mở lại nếu vi phạm điều kiện đối ngẫu không?
2. Khi đã chốt các cuộc gọi, ghép hai nửa các lựa chọn kênh số theo chi phí giảm có thu hẹp khoảng cách điểm tới cận nhanh hơn tìm kiếm nguyên chung không?
3. Khi nào một phép kiểm bổ sung có thể chứng minh tối ưu dù cận giá của hợp đồng còn lỏng?

## Mẫu và cách đo

- Hạt 7021–7025 để thăm dò nút thắt và phát triển thuật toán. Ca nhỏ tổng hợp và các ca dựng tay dùng kiểm sai. Các số này tách khỏi phần đo sau cùng.
- Mốc so sánh phát triển dùng hạt 7101–7105 tại cả ba quy mô của `dispatch.market.eligible`, lần lượt 80/4, 1.000/8 và 10.000/80 khách/nhân viên. Mỗi cặp hạt và quy mô gồm đề ban đầu cùng biến động `combined`. Biến động luôn dùng lịch gốc v0 do `dispatch.optimizer.solve` lập trên đề ban đầu. Hai bộ giải nhận cùng dữ liệu, quỹ còn 80%, một người vắng và 6% khách trong tập được đưa vào danh sách chặn. Không sử dụng kết quả của một bên để chọn lịch của bên kia.
- Chạy một luồng. Chạy nóng trước khi đo. Đảo thứ tự hai bộ giải theo hạt. Mỗi cặp đo hai lượt, đảo thứ tự ở lượt sau. Lưu trung bình hai lần cho mỗi lịch. Đối chiếu tính lặp lại toàn bộ đầu ra. Chỉ tính thời gian gọi bộ giải. Sinh dữ liệu, kiểm đầu vào, đối soát và chứng nhận phụ đo ngoài khoảng này. Không dùng ngưỡng thời gian làm điều kiện dừng thuật toán.
- Mỗi đầu ra qua `dispatch.audit.audit` và `dispatch.market.source_check`. Dừng khi gặp lỗi, không thay hạt. So thời gian theo trung vị tỷ số từng cặp, điểm mới trừ cũ, khoảng cách cận riêng mỗi lịch và số thắng, hòa, thua. Công bố cả ca chậm hoặc kém hơn. Tách rõ thí nghiệm thành phần khỏi bảng đo trên cùng đề.
- Đây vẫn là mẫu phát triển. Không kiểm định suy luận, không dùng lại các hạt xác nhận từ công trình khác, không gán kết quả của một máy thành cam kết tốc độ chung. Không thay mô-đun đã khóa bằng kết quả nghiên cứu này.
