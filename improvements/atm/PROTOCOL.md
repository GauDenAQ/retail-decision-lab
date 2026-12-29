# RDL-286 • Quy tắc kiểm lịch tiếp quỹ P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Vòng mới dùng 32 hồ sơ cũ để chọn tham số. Mẫu kiểm tra riêng gồm 32 hạt sinh từ 15 chữ số thập lục phân đầu của SHA-256 cho chuỗi UTF-8 `RDL286/v1/holdout/i`, i chạy từ 1 tới 32, không đệm số 0. Chặn trùng với 32 hạt cũ. Công thức công khai nên đây là phép thử tách mẫu trong cùng dự án, chưa phải thẩm định độc lập hay nghiên cứu có đăng ký bên ngoài.

## Chọn một đối chứng và ba lịch thử

Đối chứng là `p360-w50-c1-s1` đứng đầu [lưới 23 lịch](../../research/contingent_refill/README.md). Giữ đủ bốn lịch trên mọi kỳ. Cả bốn chốt ngày 0–3, 4–6, 7–9, 10–13 dựa trên lịch sử và lượng khả dụng, đã phục vụ đến hết ngày trước mốc. Lượt ghé dù nạp bằng 0 cũng tính trong 604 lượt. Chỉ hệ thống chấm biết đường cầu, hạt và lượng hụt.

- `rebalanced` là lịch chính. Giá tìm 360, giới hạn mở đầu 148, trọng số hai hướng khi mở đầu bằng nhau, độ co 55, tham số phân tán 12. Từ ngày 4 và 7, gặp tuần đầu thấp thì dự trù bật tăng. Đầu ngày 10, tín hiệu thấp kéo dài thì theo hướng thấp.
- `guarded` chỉ đổi khi tín hiệu đầu ngày 10 báo thấp kéo dài. Vẫn dành trọng số thiết kế 10% cho tăng muộn. Mức thử dựa trên khảo sát phát triển với hạn mức mở đầu tự chọn và trọng số bật tăng 60%, sau đó chuyển sang cùng điều kiện mở đầu như lịch chính. Không gán trọng số này cho xác suất thực tế.
- `pooled` bỏ cập nhật riêng từng máy của lịch chính để đo thay đổi khi giữ nguyên các thành phần khác.

Tất cả thông số được chọn trước lượt chạy tách mẫu. Lịch chính lấy từ các biến thể phát triển theo số kỳ đạt thấp hơn giữa gốc và bật tăng, khi hòa xét trung bình tỷ lệ phục vụ của hai hướng. Không chọn lại theo từng hướng. Mẫu mới là phép thử duy nhất của những lựa chọn trên. Nếu chưa qua, phải giữ kết luận dừng và dùng mẫu tách khác cho vòng phát triển sau.

## Cổng và chi phí

Giữ [quy tắc P13](../../research/contingent_refill/PILOT.md). Mỗi hướng gốc, bật tăng và giảm kéo dài cần ít nhất 29/32 kỳ chạm mức 98% số bó giao toàn mạng, không có vi phạm. Hai thử thách bổ sung đo cùng ngưỡng, báo riêng. Lịch nào trượt một hướng thì chưa đề nghị thử vận hành. Chi phí chính mỗi kỳ bằng 25 × lượt ghé + tổng bó tồn cuối các ngày + 12 × bó thiếu + 300 cho ba lần sửa. Chi phí mở rộng cộng 12 × hụt sàn tồn cuối kỳ. Đơn vị nghìn đồng cho 180 máy trong 14 ngày. Không thay chi phí thực chấm theo giá tìm.

## Thử sai lệch mô hình

- `base`, `reversal`, `shift` giữ bộ sinh cũ. Đường thứ hai và thứ ba có cùng cầu bằng 40% mức gốc trong mô hình ở ngày 0–6. Sau đó mức sinh chuyển sang 160% hoặc giữ 40%.
- `late` nối mười ngày đầu của `shift` với ngày 10–13 của `reversal`. Hai lịch ở `late` và `shift` phải trùng hoàn toàn trong từng phương pháp.
- `transfer` chuyển phần nguyên của một phần ba số bó từng ngày từ máy i sang máy i+36 với i từ 0 tới 35 trên đường gốc. Tổng cầu từng ngày bất biến. Đây là cú sốc giả định, chưa hiệu chỉnh theo địa lý.

Từng hạt tạo một cặp so sánh cho mỗi hướng. Báo số kỳ cứu, số kỳ mất, kiểm nhị thức hai phía trên các cặp khác trạng thái, khoảng t ghép cặp 95% thăm dò cho tỷ lệ phục vụ, chi phí chính và số máy dưới 90%. Không gộp hướng làm tăng cỡ mẫu. Không hiệu chỉnh đa kiểm định nên không dùng ngưỡng p đơn lẻ để tuyên bố thắng. Báo cả chi phí báo động nhầm và tỷ lệ của nhóm 10% máy yếu nhất.
