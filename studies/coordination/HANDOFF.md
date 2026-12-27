# Giao kiểm định phương án liên thông

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Vòng phát triển dùng [giao thức](PROTOCOL.md), [mô hình và kết quả](README.md) cùng ca cực nhỏ và 90 lượt đo. `python -m pytest studies/coordination -q` kiểm nghiệm, giá và bản ghi sửa sai. `python -m studies.coordination.compare` tạo dữ liệu đo mới. Bộ kiểm độc lập cấp kho nằm trong [verification](../verification/HANDOFF.md).

Điểm rủi ro là đồng nhất thu dự báo với thu thực hiện, trộn ba mức nhân sự thành các lần lặp độc lập hoặc suy từ một bộ kỹ năng nhỏ ra bài tổng quát. Giữ đối chứng chính dù nó thắng. Các kết quả xác nhận được quản lý riêng tại cấp kho. Khi mở rộng sang thời gian bắt đầu cụ thể, phải thêm chống chồng lịch và lịch vắng mặt. Lịch hiện tại kiểm tổng phút từng người trong kỳ.
