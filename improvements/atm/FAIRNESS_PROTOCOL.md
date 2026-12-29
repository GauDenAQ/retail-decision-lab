# Mức phục vụ ở các máy yếu với cùng ngân sách lượt

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Khóa lịch cơ sở chỉ cập nhật tồn, trọng số 10%, qua hết ngày 10. Mỗi lịch mới chỉ được dùng tối đa số lượt mà lịch cơ sở **thực sự đặt** cho ba ngày cuối trên cùng bộ quan sát. Giữ cách tính phí, kể cả 100 nghìn đồng cho lần sửa thứ tư. Không cho phép biết nhãn, đường cầu, hạt hoặc cận biết trước nhu cầu.

Trên 32 kỳ phát triển đã thử ba cách. (1) Giữ mức đích cũ và thêm phạt phần tỷ lệ hụt kỳ vọng trên 3% theo từng máy ở giả thuyết cầu cao. (2) Thêm các mức đích cao hơn một bó và nạp đầy tại những ngày có lượt, giữ cách phạt trên. (3) Mở rộng các lựa chọn như cách hai và đưa cả phần hụt dưới ngưỡng vào giá tìm. Trong mỗi lượt thử so trọng số 500, 1.500, 5.000. Cách ba có lợi ích nhóm yếu lớn hơn. Hệ số 500 là mức thấp nhất trên lưới có tín hiệu cải thiện nhất quán cả ba hướng tăng, ít tốn phí hơn hai mức còn lại.

**Quy tắc trước khi kiểm tập tách.** Lấy 32 hạt từ 15 chữ số thập lục phân đầu của SHA-256 cho `RDL286/tail/v1/i`, i từ 1 đến 32 không đệm số 0. Chặn trùng năm nhóm trước. So phương án cơ sở với cách ba hệ số **500**. Giữ thêm hệ số 0 để đo tác động của việc mở rộng mức đích và 5.000 để đo mức phí nếu mạnh tay. Không chọn lại hệ số theo mẫu tách.

Đây là thử nghiệm thăm dò riêng. Xem xét giữ phương án 500 như lựa chọn cho mục tiêu phục vụ nếu đồng thời đáp ứng các điều kiện sau.

- Từng hướng đạt 98% từ 29/32 kỳ và số kỳ đạt không giảm so với cơ sở.
- Chi phí bình quân từng hướng tăng tối đa 0,5% so với cơ sở. Đây là giả định kỹ thuật để giới hạn đánh đổi, chưa có ngân sách được phê duyệt.
- Mức giao của 10% máy yếu nhất không giảm trung bình ở hướng thấp. Cận dưới khoảng t ghép cặp 95% của chênh mức giao này dương trên từng hướng tăng. Các khoảng mang tính thăm dò.
- Không vượt trần lượt từng kỳ, giữ cùng lịch ở hai hướng không phân biệt được qua quan sát.

Cận biết trước cả ba ngày cuối được tính sau khi mọi lịch đã khóa. Tối đa hóa riêng mức phục vụ nhóm yếu, cùng số lượt còn lại của lịch cơ sở, bỏ giới hạn chi phí. Đây là cận trên trong điều kiện có thêm thông tin. Không dùng cận này để chọn lịch.
