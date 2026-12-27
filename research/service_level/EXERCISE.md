# P13 · Bài tự kiểm cho kỹ sư

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Tổng 10 điểm. Đơn vị tiền là nghìn đồng. Lời giải ở cuối. Có thể đối chiếu với [mã thử trước khóa](test_service.py).

## Đề

**Câu 1 · 2 điểm.** Một máy còn 3 bó, sức chứa 4. Ngày 0 hẹn đích 2, cầu 1. Ngày 1 hẹn đích 3, cầu 4. Mọi ngày sau không hẹn, cầu 0. Sàn tồn cuối kỳ 2. Tính từng khoản chi cho lịch cố định. Người lập lịch nhìn thấy gì vào cuối ngày 1 nếu cầu thật hôm đó đổi từ 4 thành 3?

**Câu 2 · 2 điểm.** Hai máy có cầu 98 và 2, phục vụ 98 và 0. Có bao nhiêu phần trăm số bó được phục vụ? Bao nhiêu phần trăm số máy có cầu phục vụ được dưới 90%? Nếu máy thứ hai còn 0 bó từ trước ngày bắt đầu và không được nạp, có suy ra cầu thật của máy từ lượng rút bằng 0 không?

**Câu 3 · 2 điểm.** Cho một ngày cuối, tồn trước ghé 0, cầu 0, sàn cuối 3. So việc hẹn đích 3 với bỏ qua khi chỉ xem chi trực tiếp rồi khi tính cả hụt sàn. Tìm giá phạt mỗi bó hụt sàn làm hai phương án hòa. Giải thích vì sao tăng giá một bó thiếu cầu lên 72 không được làm thay đổi phép tính này.

**Câu 4 · 2 điểm.** Một lịch hụt ngưỡng trong 5/150 kỳ. Tỷ lệ đạt mẫu có lớn hơn 90% không? Lịch này có đủ chứng cứ theo [giao thức](PROTOCOL.md) không? Nếu tỷ lệ phục vụ thấp thứ năm đúng bằng 98% thì mức phục vụ yêu cầu 98% có được chấp nhận không?

**Câu 5 · 2 điểm.** Tại gốc kho, trong .venv chạy `python -B -m research.service_level.compare --scenario shift --pct 98`. Tìm lịch rẻ nhất đạt điều kiện. Chạy lại với ngưỡng 99,9% bằng đối số `--pct 99.9`, sau đó với `--scenario reversal --pct 98`. Khi không lịch nào đủ chứng cứ, có thể kết luận không có cách sắp lịch nào đáp ứng không? Tìm hai cận của bộ chấm trong [bảng xuất](evaluation_prefix.csv).

## Lời giải

1. Chuyến đầu rỗng vẫn mất 25. Ngày 0 còn 2, ngày 1 nạp 1 phục vụ 3 và còn 0. Phí chuyến 50, giữ tồn 2, mất cầu 12, chi chính 64, hụt cuối 24 và tổng có phạt cuối 88. Lịch cố định không mất phí sửa. Cả hai trường hợp ngày 1 cùng cho A = S = 3. Chấm 1 điểm cho cân sổ, 1 điểm cho phần bị che.
2. Tỷ lệ toàn mạng 98%, tỷ lệ máy có cầu dưới ngưỡng là 50%. Bất kỳ cầu không âm nào cũng có thể cho quan sát 0 nếu sẵn có 0. Chấm 1 điểm cho hai tỷ lệ, 1 điểm cho giải thích.
3. Bỏ qua trả 0 trực tiếp, nạp đầy trả 25 + 3 = 28. Nếu giá hụt sàn là 12, bỏ qua trả 36 còn nạp đủ trả 28. Hòa ở 28/3 mỗi bó. Không có thiếu cầu trong cả hai lịch, nên thay giá thiếu cầu không được làm đổi chi phí. Chấm 1 điểm cho phản ví dụ, 1 điểm cho ngưỡng và lý do.
4. Có 145/150 ≈ 96,67% kỳ đạt. Theo quy tắc đã khóa, ngưỡng tối đa để có đủ chứng cứ là bốn kỳ hụt. Với năm kỳ hụt, xác suất đuôi tại biên là 0,00191903, cao hơn 0,05/27. Nếu quan sát thấp thứ năm đúng bằng 98%, có tối đa bốn kỳ thấp hơn 98%. Chấp nhận dấu bằng. Chấm 1 điểm cho phân biệt tỷ lệ và chứng cứ, 1 điểm cho dấu bằng.
5. Ở mốc 98% khi cầu giảm, `premium` đủ điều kiện với C thấp nhất, 39.133,01 nghìn. Ở mốc 99,9% khi cầu giảm, hoặc 98% khi đảo pha, không có lịch nào đủ bằng chứng. Xem [các mốc thay đổi](README.md). Cần phân biệt việc loại chín lịch đã thử với việc chứng minh không tồn tại lịch thỏa. Gọi N là cột `demand`. Mức tối đa khi biết trước ngay từ ngày 0 là 1 − `min_lost_free`/N. Nếu bắt buộc giữ bốn ngày mở đầu, dùng 1 − `min_lost_fixed4`/N. Chỉ khi ngay cả cận cũng thiếu mới có chứng cứ bất khả thi cho kỳ và ràng buộc đang xét. Chấm 1 điểm cho chạy lại các ngưỡng, 1 điểm cho diễn giải cận.

