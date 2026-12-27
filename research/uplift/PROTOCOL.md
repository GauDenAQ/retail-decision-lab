# RDL-88 · Hai cách liên hệ có phí khác nhau

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Quy ước trước lượt phát triển đầu tiên, 27/12/2026. Đây là phần mở rộng [P10](../../projects/P10/README.md) có bộ sinh và quỹ riêng. Không thay số liệu của P10, [RDL-25](../../studies/retention/PROTOCOL.md) hay [RDL-29](../../pilots/retention/PROTOCOL.md). Toàn bộ giá, ngưỡng, hiệu ứng và quy mô là giả định học thuật.

**Câu hỏi chính**. Khi chi phí hai can thiệp chênh nhau ba lần, học trực tiếp hai hiệu ứng bằng phần dư rồi phân bổ chính xác có làm tăng tổng giá trị kỳ vọng sau phí so với ba hồi quy riêng rồi phân bổ chính xác? So theo cặp trên cùng hạt ở kịch bản `future`. Chỉ một đối chiếu chính R trừ T, không chọn lại sau khi xem kết quả. Điểm cao hơn tốt hơn. R là ứng viên, T là đối chứng mạnh. Kết quả âm và bất định phải báo như kết quả dương.

## Lịch và dữ liệu được phép

- Ba tập người khác nhau lấy từ bộ sinh chung, trước lọc lần lượt 32.768, 8.192 và 4.096 hồ sơ. Mỗi mã chỉ có một lượt. Chỉ xét người đồng ý, ít hơn hai tiếp cận gần nhất, hoạt động không quá 0,65 và giảm ít nhất 0,08. Chốt các kỳ ở ngày −240, −120 và 0. Từng lượt có một chỉ báo bền vững chung là còn hoạt động ở cả ngày 60 và 90 sau chốt. Kết quả ghi nhận sau 90–95 ngày. Phải có đủ thời gian theo dõi và ghi nhận trước khi dùng.
- Huấn luyện tại −120 chỉ dùng thử nghiệm kỳ −240. Tại 0 dùng kỳ −120 để chọn siêu tham số, không học lại. Khuyết điểm quen số với xác suất 8%, 15%, 24% tương ứng. Điền hằng 0,5 và kèm cờ thiếu. Không cho mô hình biết hạt, biến ẩn, nhãn tương lai, phân công tương lai hay chế độ chấm. Mã chỉ dùng cho thứ tự ổn định và chia gấp trong tập học.
- Từng kỳ ngẫu nhiên hóa độc lập có điều kiện theo độ quen số quan sát. Xác suất (không hỗ trợ, hướng dẫn số ngày 1, hẹn hỗ trợ ngày 7) là (0,35, 0,50, 0,15) nếu từ 0,5, (0,35, 0,15, 0,50) nếu dưới 0,5, (0,40, 0,30, 0,30) nếu thiếu. Lưu xác suất đã biết. Yêu cầu khớp thiết kế và không mất nhánh ở từng tầng. Tách nhật ký học và đo khỏi quỹ thực thi chính sách. Thử nghiệm giả lập có quỹ riêng, ghi chi phí phát sinh riêng.

## So sánh

- Kỳ 90 ngày, đơn vị nghìn đồng. Lãi đóng góp nếu bền vững bằng 70 cộng 0,9% chi tiêu tháng, phần cộng tối đa 200. Mỗi người nhận nhiều nhất một hành động. Phí 0, 4 hoặc 12 tùy hành động, trừ một lần dù có thành công hay không. Quỹ 0,75 nhân số hồ sơ trước lọc của kỳ, cho phép không chi hết.
- Đặc trưng là bộ P10 cộng cờ khuyết. T dự báo từng nhánh bằng logistic ridge, phạt 2, 8 hoặc 32. R ước lượng hai chênh lệch qua hồi quy ridge phần dư đồng thời, phạt 8, 32 hoặc 128, xác suất phân công đúng thiết kế, hồi quy logistic dự báo kết quả chung phạt 8 theo 5 gấp chéo trong tập học. Cộng chênh vào dự báo đối chứng logistic phạt 8 và chặn về [0,1]. Mỗi họ chọn phạt bằng AIPW giá trị chính sách trên kỳ xác nhận, ưu tiên mức nhỏ hơn khi hòa. Nuisance để chấm là bộ ba logistic phạt 8 từ kỳ học, dùng chung cho mọi phương pháp.
- Phân bổ cho T và R bằng quy hoạch động nhiều lựa chọn. Điểm dự báo là lãi đóng góp nhân hiệu xác suất trừ phí. Làm tròn từng điểm về đồng gần nhất, hòa nửa đơn vị dùng số chẵn, rồi tối đa tổng. Báo cả giá trị trước làm tròn. Các mốc phụ gồm không làm gì, ưu tiên nguy cơ từ nhánh đối chứng của T rồi hướng dẫn số, tham lam theo lãi trên phí của T. Không dùng điểm phản thực để chọn. Tính mốc lý tưởng biết xác suất ẩn bằng quy hoạch động số thực riêng, chỉ để đo khoảng mất cơ hội.
- Sau khi đóng quyết định mới chấm cả ba chế độ trên **cùng hồ sơ và quyết định**. `future` duy trì cơ chế cơ bản P10 có trôi theo thời gian. `shock` trừ 0,8 log-odds của cả hai hỗ trợ từ ngày 0. `null` đặt cả hai tác động bằng 0 từ ngày 0. Cùng phân công và biến đều cho các chế độ. Các chế độ không phải ba mẫu độc lập.

## Đo lường và khóa

Giá trị chính bằng tổng hiệu xác suất bền vững ẩn giữa hành động đã chọn và không hỗ trợ, nhân lãi đóng góp từng người rồi trừ phí. Báo riêng giá trị dự báo, một lượt kết quả mô phỏng, IPW, AIPW ngoài mẫu, chênh so với cận biết trước xác suất, mức chi, số người liên hệ theo kênh, tác động âm, không dương và không bù phí, số tăng bền vững kỳ vọng, số được và mất trong lượt mô phỏng. So Brier, sai số hiệu chỉnh năm khoảng trên nhật ký ngoài mẫu, sai số hiệu xác suất so với cơ chế ẩn, chênh theo tầng quen số và chồng lấp. Ghi rõ hạn chế của chỉ số cá nhân. Mất chồng lấp thiết kế, nhãn không đủ hạn, vi phạm quỹ, kết quả thiếu, không hữu hạn hoặc sai đẳng thức là lỗi cần dừng.

Dùng 32 hạt phát triển 8801–8832. Nếu tiếp tục xác nhận, Leader đóng băng mã, quy tắc, phụ thuộc và SHA-256 của danh sách 100 hạt mới trước khi mở. Không tạo hoặc tự tìm danh sách đó trong mã phân tích. Không trộn hai lượt. Không thay thế hạt có kết quả xấu. Sai phiên bản hay lỗi chạy phải lưu và báo, sửa mã sau khi xem mẫu thì cần cam kết mẫu mới. Mỗi hạt là một cụm độc lập. Báo trung bình, độ lệch chuẩn mẫu, khoảng t hai phía 95% cho trung bình chênh theo cặp, phân vị 10%, trung vị, cực trị và thắng/hòa/thua. Chỉ xét dấu của khoảng cho đối chiếu chính trên xác nhận, ngưỡng hòa tuyệt đối 10⁻⁸ nghìn. Mọi chênh khác chỉ mô tả. Không suy ra hiệu quả tại ngân hàng hay khả năng chuyển sang người thật.
