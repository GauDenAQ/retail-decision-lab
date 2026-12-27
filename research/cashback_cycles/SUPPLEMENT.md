# Bổ sung chẩn đoán sau lượt thử tích hợp, trước quét dãy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã chạy thử bốn tình huống ở hạt 5101 và đối chiếu V1. Giữ nguyên tham số, lưới, mô hình hành vi, mục tiêu chính và cách chấm đã chốt. Bổ sung các phép đo sau để giải thích tác động.

- Tính kỳ vọng trên bảng đại diện của mỗi cây bằng phép cộng trực tiếp qua mọi trạng thái và chuỗi tín hiệu. Kiểm mức tối ưu trong mô hình bằng vét cạn nhỏ. Tách dự báo khỏi thực hiện.
- Tính lại lợi nhuận nếu coi giao dịch ở sao kê đầu là cuối cùng, bỏ hoàn đơn muộn, điều chỉnh thưởng và phí điều chỉnh. Đếm số hạt đổi dấu từ dương sang âm. Đây là sai số chốt sổ sớm trên cùng quyết định.
- Tính lại với đúng lịch đã chọn và đường cầu nhưng cấm dồn hóa đơn. Khi không thể đạt ngưỡng, một số giao dịch chuyển ví cũng biến mất. Vì vậy chênh lệch lợi nhuận giữa hai mô phỏng không phải doanh thu biên của hóa đơn dồn. Đối chiếu phần này ở ứng viên và đối chứng ngưỡng cố định.
- Theo dõi xác suất thực nghiệm trùng trạng thái liên tiếp, số lần tín hiệu sai, số kỳ không hứa mới, thay đổi do truy thu không đủ và các kịch bản thua. Đây là chẩn đoán bổ sung, không thay phép so sánh chính.

