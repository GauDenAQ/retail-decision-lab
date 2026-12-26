# Đáp án và kiểm tra chéo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tuần 1.** Với hai dòng (5,4) và (4,0), nhắn người đầu và gọi người sau có tổng 8. Với (100,95), (90,10), (65,40), gọi người thứ hai được tổng 225 thay vì 150. Quy tắc xét thiệt hại khi đổi kênh cũng có thể sai. Xét (100,99), (2,0), (1,50), có một cuộc gọi và một tin. Quy tắc đó dành cuộc gọi cho người thứ hai rồi nhắn người đầu, tổng 101. Gọi người đầu, nhắn người thứ ba được 150. Khi thiếu suất nhắn, giá trị nhắn của người đầu chưa chắc thu được nếu chuyển họ sang kênh đó.

**Tuần 2.** Gọi F(i,c,s) là tổng lớn nhất trên khách i đến cuối, khi đã gọi c và nhắn s. Hết khách, tổng bằng 0. Chọn lớn nhất trong ba giá trị F(i+1,c,s), vᵢ₀ + F(i+1,c+1,s), vᵢ₁ + F(i+1,c,s+1). Loại nhánh vượt công suất. Mỗi lịch hợp lệ bắt đầu bằng đúng một nhánh như vậy. Sau lựa chọn đầu, phần còn lại phải tối ưu với hai số đếm mới, nếu không có thể thay nó để cải thiện lịch. Đây là bước quy nạp. Xem [lời giải Python](p01.py). Có tối đa (n+1)(C+1)(S+1) trạng thái, mỗi trạng thái so ba nhánh. Bản dạy lưu cả đuôi lịch nên thời gian và bộ nhớ có thể thêm hệ số n do sao chép tuple. Khi mở rộng, chỉ lưu điểm và một con trỏ truy vết. Mô hình này thiếu ngân sách và danh mục của P01 thực nghiệm.

Với P03, nếu xác suất tái tục tăng từ 0,90 lên 0,92, biên vốn 100 và chi phí cộng lãi 3 cho mỗi người thực sự tái tục, lợi ích là 0,02 × 100 − 0,92 × 3 = −0,76. Chỉ nhân 3 với phần tăng thêm là tính thiếu chi phí. Xem [công thức](../../projects/P03/README.md).

**Tuần 3.** Dự báo (0,2, 0,5, 0,9) cho ba nhãn 0, 1, 1 có Brier bằng (0,04 + 0,25 + 0,01)/3 = 0,10. ECE gộp theo khoảng dự báo và so xác suất trung bình với tỷ lệ nhãn dương trong từng khoảng. Hai thước đo có thể đổi khác hướng. Để đo tác động, so lợi ích kỳ vọng với và không có hành động cho cùng người rồi trừ chi phí. Kiểm tra nhật ký từng nhánh trong calibration.json. Dùng cùng seed cho cặp so sánh, tính chênh trước rồi mới lấy trung bình. Bảng thời gian một lượt không đủ ước lượng phân vị 95%.

**Tuần 4.** So 42 mặc định với 43 mặc định để xem biến động thế giới. So hai lượt 43 để tách thay đổi quỹ. Khi không có chuyên viên, hàng chờ không tạo lợi ích. Không dùng danh sách các phòng còn trùng khách làm mẫu số cho mức cải thiện. Xem [ca 3 và 4 vòng](../../docs/INTEGRATION.md). Chỉ chọn phương án dự phòng bằng thông tin đã có khi ra quyết định. Dừng nếu không đối soát được trạng thái đồng ý hoặc sổ chi. Giá bán trước thuế = giá vốn sau dự phòng / (1 − biên mục tiêu).
