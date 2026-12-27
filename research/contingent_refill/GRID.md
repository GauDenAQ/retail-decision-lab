# Lưới chốt trước lượt 32 kỳ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã thử các giá 72, 180, 360, 600 và trọng số 25%, 50%, 70%, 75% trên bốn kỳ đầu trong 32 kỳ. Trọng số là giả định thiết kế về hướng bật tăng khi tuần đầu giảm. Giá tìm là hệ số phạt hụt trong dự báo cho cầu gốc và bật tăng, luôn chấm ở 12. Đã thử mục tiêu ban đầu coi máy rỗng trước chuyến, sau đó bổ sung hai lượt sửa mức nạp dùng phân phối tồn đầu ngày. Dùng kết quả của phiên bản sau để chốt lưới. Đã sửa điều kiện kiểm dữ liệu sai khi báo nhiều chuyến hơn số ngày-máy khả dụng dương. Không dùng hạt ngoài bốn kỳ cho điều chỉnh mới.

So sánh chính giữa `p180-w75-c1-s1` và `p180-w75-c0-s0`. Đây là mức giá thấp nhất trong các cặp giá và trọng số thử mà biến thể có cả hai điều chỉnh đạt ngưỡng ở cả bốn kỳ gốc lẫn bốn kỳ bật tăng. Trong bốn kỳ đó, hai lịch cùng đạt 4/4 ở cả ba hướng. Lịch có hai điều chỉnh làm mất bình quân 124,75 bó khi cầu gốc và 137 bó khi bật tăng, so với 163,50 và 151,25 của lịch bỏ cả hai. Trường hợp bật tăng có chi phí lần lượt 55.194,50 và 52.706,75 nghìn đồng. Đây là tín hiệu phải kiểm tra phần chi thêm.

Giữ bốn tổ hợp của giá 180, trọng số 75%. Ký hiệu `c1` tính giá trị ở ngày 4, `c0` thay giá trị ấy bằng 0 trong cùng dự toán số chuyến và phụ phí khan hiếm. Ký hiệu `s1` cân hai hướng ở mốc 7 sau tuần thấp, `s0` chỉ dùng kịch bản áp lực cao tại mốc ấy. Cả hai vẫn phải thực hiện cùng lịch trong hai môi trường có cùng quan sát. Tiếp tục đo năm cặp giá và trọng số khác chỉ ở `c1-s1` gồm 72/50, 180/25, 180/50, 360/50 và 600/70. Thêm 14 đối chứng đã ghi trong [kế hoạch](PILOT.md). Tổng cộng 23 lịch mỗi môi trường và mỗi kỳ.

Các biến thể được dùng chung bảng chuyển trạng thái tính từ lịch sử, không dùng chung lượng rút ẩn. Sau khi chọn giá và hạn mức, giữ đúng hai lượt điều chỉnh mức nạp theo thứ tự ngày ngược, không đổi các ngày có chuyến trong từng lịch đề xuất cho một máy. Chấm cả cải thiện trên chi phí dự báo lẫn thay đổi thực hiện. Các con số này không chứng minh lợi ích kinh tế hay khả năng giữ cam kết ngoài mẫu.
