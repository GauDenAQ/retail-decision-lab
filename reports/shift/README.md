# Bàn giao lịch đang chạy

**[Thử đổi lịch](https://gaudenaq.github.io/retail-decision-lab/shift/) · [Đặt giá cho một hẹn bất lợi](https://gaudenaq.github.io/retail-decision-lab/appointments/) · [Word 12 trang](word/Shift_Review.docx) · [PowerPoint 16 trang](slides/Shift_Brief.pptx)**

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ở phút 125 của ca dài 360 phút, mỗi vùng có một người nghỉ sau khi làm xong việc dở. Trưởng ca chỉ có thể thay đổi những hồ sơ chưa bắt đầu. Có nên dùng lịch tính đến biến động thời lượng, thay lịch xếp theo hạn hẹn?

**Giữ lịch theo hạn để đối chiếu.** Trên 30 ca phát triển thiếu người, lịch theo thời lượng tăng điểm tiền bình quân 19.881,47 đồng mô phỏng mỗi ca. Khoảng t mô tả 95% đi từ −40,45 đến +39.803,39. Có 14 thắng, 8 hòa, 8 thua. Trong 1.959 hẹn chưa bắt đầu, số hẹn bị hủy hoặc bắt đầu muộn hơn 30 phút tăng từ 775 lên 821. Điểm tiền đã trừ chi phí hoàn tất trễ hạn nhưng giờ bắt đầu hẹn là một tiêu chí khác.

## Tìm hồ sơ làm đổi kết luận

1. Mở trang **Đổi lịch giữa ca**. Chọn hạt 19727 thiếu người, 144 hồ sơ. Giữ **Theo thời lượng** và đổi lịch đối chứng thành **Theo hạn hẹn**. Chọn HS026.
2. Theo hạn hẹn, hồ sơ được làm từ phút 200 đến 220, điểm +57.727 đồng. Theo thời lượng, đến lượt đã là phút 340. Còn 20 phút trong khi cần giữ 25 phút để tránh vượt giờ. Hồ sơ phải chờ, mất 14.000 đồng.
3. Chênh là −14.000 − 57.727 = **−71.727 đồng**. Không hồ sơ nào khác thay đổi điểm. Cộng cột `net` riêng cho mỗi `method` trong CSV để kiểm lại toàn ca.

## Điều gì làm đổi lịch?

Mở **Chi phí một hẹn bất lợi**, chọn ca 19710. Quy tắc thận trọng xét hai giả định về thời lượng. Tính lợi thế kỳ vọng của từng lịch so với lịch theo hạn trong từng giả định. Giữ giá trị thấp hơn cho mỗi lịch, rồi chọn lịch có giá trị đó cao nhất trong bốn lịch. Lịch theo hạn luôn là một lựa chọn.

| Mức trừ giả định | Lịch chọn trước khi biết kết quả |
|---:|---|
| 4.548 đồng | Theo thời lượng |
| 4.549 đồng | Theo hạn hẹn |

Mốc dự kiến khoảng 4.548,66 đồng. Khi chấm ca thật trong mô phỏng, hai lịch hơn kém 31.378 đồng và bốn hẹn, tức mốc hòa thực hiện 7.844,50 đồng. Dùng mốc thực hiện để chọn lịch ở phút 125 sẽ làm lộ kết quả tương lai.

Ở ca 19719, mức trừ 14.000 đồng, chính sách thận trọng chọn lịch theo thời lượng. Điểm tiền bằng nhau nhưng thêm ba hẹn bất lợi, dẫn đến **−42.000 đồng**. Chi phí bổ sung có thể tính trùng một phần thiệt hại cũ. [Thí nghiệm này](../../quality/appointment_cost/README.md) được thiết kế sau khi đã xem 30 ca và chỉ dùng để phân tích độ nhạy. Các mức trừ là tham số giả định của mô hình.

## Cùng một lịch, hai kiểu chậm

Hai ca **chậm đồng loạt** và **chậm theo vùng** đều có thêm 5 phút dự kiến mỗi việc chưa bắt đầu. Ở ca đầu, sai lệch quanh mốc mới độc lập theo việc. Ở ca sau, sai lệch chung theo vùng. Dùng **Giữ lịch** để đổi cách chấm. So dấu đầu vào và dấu quyết định ở cuối trang. Hai dấu này phải khớp giữa hai ca.

Tệp CSV gồm đủ bốn lịch của tình huống đang xem, trước mức trừ tự chọn. Tệp JSON chứa cả cặp khi thử hai kiểu chậm. Giữ tệp gốc để chấm lại. Máy giải có giới hạn thời gian nên bấm **Tính lại** có thể cho một lịch khả thi khác.

Từ gốc kho với Python theo [hướng dẫn cài đặt](../../README.md), chọn hạt 19727 rồi tải JSON cho ví dụ dưới đây. Thay tên tệp bằng đường dẫn thực tế khi cần.

```sh
python -B -X utf8 -m schedule_web.shift --audit P07-small-absence-19727.json
python -B -X utf8 -m schedule_web.shift --check
python -B -X utf8 -m quality.shift_review --case 19727 absence
python -B -X utf8 -m quality.appointment_cost --case 19710 absence --delay 30 --fee 4549
python -B -X utf8 -m quality.shift_claims --check
```

Lệnh đầu kiểm tra tính nhất quán của gói đã tải. Lệnh thứ hai kiểm 12 ví dụ có sẵn gồm 919 hồ sơ. Hai lệnh tiếp theo đọc dữ liệu đã lưu. Lệnh cuối đối soát Word và PowerPoint với sổ nghiên cứu.

[Thiết kế và dữ liệu](../../research/shift_assignment/README.md) · [Kiểm độc lập nội bộ](../../quality/shift_review/README.md) · [Nguồn Word](word/README.md) · [Nguồn slide](slides/README.md)

Đây là bản nghiên cứu mở rộng. Kết quả của [P07 ban đầu](../../projects/P07/README.md) vẫn được báo cáo riêng.
