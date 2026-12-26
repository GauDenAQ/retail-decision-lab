# P13 · Khi nào thêm hai bó dự trữ làm tăng chi phí?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Trong [năm lượt gốc](../../reports/extended/README.md), lịch thêm hai bó tốt hơn lịch tối ưu theo dự báo trong mọi lượt. Nhóm thử lại trên 20 bộ dữ liệu khác ở mỗi mức cầu. Kết quả đảo chiều khi nhu cầu thấp. Lúc đó phần giảm chi phí thiếu quỹ không bù nổi chi phí giữ tồn.

## Một phép đối chiếu có thể tính tay

Lịch dự phòng giữ nguyên ngày và số lượt tiếp quỹ của lịch tối ưu theo dự báo. Tại mỗi lượt, tăng mức tồn mục tiêu thêm hai bó trong giới hạn sức chứa. Phí vận chuyển không đổi. Tính lợi ích dự phòng bằng **12 × (số bó thiếu tránh được + phần hụt cuối kỳ tránh được) − chi phí giữ tồn tăng thêm**. Tiền tính theo nghìn đồng. Hệ số phạt mỗi bó là 12 cho cả hai loại thiếu hụt. Chi phí giữ mỗi bó mỗi ngày là 1.

Với seed 2516 ở mức cầu gốc, dự phòng tránh thiếu 174 bó và giảm hụt cuối kỳ 48 bó, song tăng 3.239 nghìn đồng tiền giữ tồn. Chênh lệch là 12 × (174 + 48) − 3.239 = −575 nghìn đồng. Đây là lần duy nhất dự phòng thua ở mức cầu gốc trên 20 seed mới.

## Kết quả theo mức cầu

Mỗi lượt có 180 máy hư cấu trong 14 ngày. Sử dụng 20 seed từ 2501 đến 2520, lặp cùng các seed ở ba mức cường độ cầu. Mỗi seed giữ nguyên lịch, đầu vào và toàn bộ quyết định khi chỉ đổi cường độ cầu để chấm. Các mức cầu không phải ba bộ mẫu độc lập. Chênh lệch dương nghĩa là thêm dự trữ có lợi.

| Cường độ cầu | Tăng chi giữ tồn TB | Bó thiếu và hụt cuối kỳ tránh được TB | Lợi ích TB | Độ lệch chuẩn | Dự phòng thắng | Phạt hòa vốn mỗi bó |
|---:|---:|---:|---:|---:|---:|---:|
| 60% | 3.420,00 | 34,35 | −3.007,80 | 246,50 | 0/20 | 99,56 |
| 100% | 3.073,05 | 391,65 | 1.626,75 | 1.006,98 | 19/20 | 7,85 |
| 160% | 2.068,70 | 921,05 | 8.983,90 | 614,60 | 20/20 | 2,25 |

Phạt hòa vốn là tổng chi giữ tồn tăng thêm chia tổng số bó thiếu và hụt cuối kỳ tránh được trên 20 lượt. Phép tính giữ nguyên hai lịch, chỉ thay trọng số lúc chấm. Nếu dùng trọng số mới để lập lại lịch, điểm hòa vốn có thể thay đổi. Mô phỏng chưa đánh giá tuyến đường, công suất từng ngày hoặc nhu cầu ngoài mô hình. Kết quả chỉ nhằm học cách ra quyết định dưới bất định.

Chạy `python research/p13_followup/study.py` từ gốc trên bản sao riêng. Mã chạy đủ 60 lượt, lưu lại các tệp quyết định dưới `runs`, kiểm tra lịch, mức tồn và từng thành phần chi phí trước khi cập nhật [bảng ghép cặp](pairs.csv) và [bảng tổng hợp](summary.json). Đây là phép thử bổ sung sau khi xem kết quả cũ.
