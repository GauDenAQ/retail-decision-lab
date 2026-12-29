# Thử nghiệm P09 về phân ca và ưu tiên hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi trước xác nhận

Khi tín hiệu cao điểm có thể mất sau nửa giờ, liệu xác nhận bằng khoảng mới nhất và đổi cách xếp việc có tăng điểm so với từng phương án khả thi? Chọn quy tắc bằng 30 hạt phát triển 4301–4330. Khóa nguồn trước khi mở 80 hạt 287000001–287000080. Tách biệt với các vòng xác nhận trước. Mọi phí là hệ số giả định.

Giữ bộ sinh, thông tin, nhân lực và [quy tắc RDL-40](../../pilots/shifts/PROTOCOL.md). Mỗi hạt có ba luồng base, shift, reversal với cùng 750 hồ sơ, hạn chặn tại phút 600, 68 người, ca 360 phút, nghỉ 15 phút. Xếp chuyên môn hẹp trước rồi mới đa kỹ năng, ca bắt đầu sớm rồi mã người. Công việc phải vừa khoảng làm việc liên tục. Phải nhận việc hợp lệ nếu có. Chỉ biết cần sửa sau khi xong lượt đầu. Thời gian chờ cộng dồn hai lượt và tính cả tồn đến 600, loại thời gian phục vụ và 12 phút chuẩn bị sửa.

Điểm mỗi ngày là số hoàn tất đúng hạn trừ 0,50 mỗi hồ sơ chờ trên 120 phút, 0,25 mỗi hồ sơ tồn, 0,01 mỗi phút sửa đã làm, 0,50 mỗi hồ sơ cần sửa đã biết còn tồn, 2,40 nếu giữ quyền và phí 0,50 hoặc 0,30 mỗi người điều động ở lần đầu hoặc sau. Trễ và tồn đều tính vào mẫu số 750.

## Phương án và đối chứng

Giữ quyền cho 24 người. Lúc 30 chưa chuyển. Lúc 90 chuyển đủ 24 vào phút 120 khi có ít nhất 23 hồ sơ mới trong [0,30) và 20 trong [60,90), còn lại giữ lịch. Xếp theo khóa nhỏ nhất. Gọi t là phút hiện tại, m thời lượng, d hạn, w tổng chờ của hồ sơ.

1. Hạn chờ quy đổi là 3 × (120 − w). Nếu việc đã chắc chắn trễ, chỉ dùng hạn chờ này.
2. Khi còn kịp, lấy giá trị nhỏ hơn giữa hạn chờ và d − t − m/4. Nếu d bằng giờ đóng cửa, thay d − t − m/4 bằng 600 − t.
3. Khóa phụ là 5m − w nếu hạn bằng 600 và còn kịp, còn lại bằng 0. Hòa thì chọn phút sẵn sàng rồi mã hồ sơ. Đây là ưu tiên mềm, không bảo đảm trần chờ.

So với đủ bảy phương án RDL-40, cả delayed tốt nhất về trung bình phát triển. Thêm bốn đối chứng mạnh. Blend dùng điều động delayed và bảo vệ chờ 90 phút của RDL-22. Guard90, guard110, guard115 dùng chính điều động mới và bảo vệ tương ứng 90, 110, 115 phút, ưu tiên việc còn kịp hạn và ngắn hơn khi trùng hạn. Guard110 tốt nhất trong bốn phương án này trên dữ liệu phát triển. Không dùng lịch biết trước tương lai.

## Chấm và điều kiện kết luận

- Mỗi hiệu ứng là đề xuất trừ đối chứng. Trong mỗi hạt lấy trung bình cộng ba hiệu điểm. Dùng 80 giá trị ghép cặp, khoảng t hai phía, hệ số Bonferroni cho 11 đối chứng để có độ bao phủ đồng thời danh nghĩa 95%. Chỉ kết luận vượt tất cả khi mọi cận dưới dương. Từng luồng và các phép đo khác chỉ mô tả. Trọng số đều không ước tính tần suất vận hành thực.
- Với delayed và guard110, kiểm tra thêm trung bình chung số đúng hạn, tồn, chờ trên 120 phút, phân vị 95 của chờ, số đúng hạn trong nhóm dài hơn 30 phút và số sửa còn tồn. Chỉ gọi là cải thiện đồng thời chất lượng phục vụ nếu không chỉ số nào xấu hơn trên cả hai đối chứng và vượt điểm theo tiêu chí trên. Báo cả số ngày bất lợi, hồ sơ được và mất đúng hạn, ngày kém nhất. Không thay thế thước đo sau xác nhận.
- Kiểm độ bền riêng bằng cách giữ nguyên 20 hạt xác nhận đầu, tăng xác suất cần sửa từ 16% lên 28% trên cùng số ngẫu nhiên, giữ dự báo ban đầu. So với delayed, guard90, guard110 và guard115. Đây là thử tải tương quan, không cộng vào kích thước xác nhận.
- Kiểm mọi lịch và điểm bằng bộ kiểm độc lập theo nhân viên và hồ sơ, thêm đồng hồ từng phút dựng lại thứ tự của đề xuất. Sai khác làm dừng lượt chạy. Đo thời gian riêng từng lần chạy mô phỏng và ra quyết định, loại khâu sinh dữ liệu, kiểm tra và ghi đĩa. Đổi thứ tự phương pháp theo hạt. Báo trung vị, phân vị 95 thời gian thực và trung bình thời gian CPU. Không coi đây là cam kết độ trễ thương mại.
- Khi chênh lệch chưa đủ rõ, giữ cả đối chứng và đề xuất cho nghiên cứu. Mọi lần tinh chỉnh tiếp theo cần dãy xác nhận mới.
