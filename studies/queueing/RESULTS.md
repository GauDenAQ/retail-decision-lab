# RDL-22 · Kết quả phát triển và điều kiện nên giữ lịch cũ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận MIXED.** Trên ngày thường, ưu tiên hạn gần nhất (EDF) cùng lịch P09 đạt nhiều hồ sơ đúng hạn hơn phương án mới, p95 chờ thấp hơn và số chờ quá lâu trung bình bằng nhau. Khi hồ sơ tới sớm, lợi ích chủ yếu đến từ chuyển người sang ca sớm hơn. Dự báo nhiều kịch bản chỉ hơn một ngưỡng đơn có cùng quyền và cùng cách chọn việc đúng **một hồ sơ trên cả 30 ngày đến sớm**. Chưa đủ bằng chứng để ưu tiên bộ dự báo phức tạp.

## Các đối chứng

Trung bình theo 30 ngày phát triển 3401–3430 trong mỗi tình huống. Mỗi ngày gồm 750 hồ sơ. Cột chờ là trung bình p95 của từng ngày tính bằng phút. Chờ lâu đếm hồ sơ có tổng thời gian đợi trên 120 phút. Tồn là số chưa hoàn tất tại phút 600, bao gồm lượt sửa bắt buộc. Xem [số từng ngày](days.csv), [toàn bộ chỉ số và tương phản](summary.json), [giao thức](PROTOCOL.md).

| Chính sách | Đúng hạn thường | Tồn | Chờ | Chờ lâu | Đúng hạn sớm | Tồn | Chờ | Chờ lâu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fifo · cố định, đến trước | 514,33 | 168,20 | 114,01 | 27,33 | 661,03 | 0,20 | 73,65 | 2,03 |
| baseline · cố định, EDF | 544,03 | 167,80 | 136,70 | 57,53 | 734,33 | 0,40 | 111,94 | 22,47 |
| p09 · lịch P09, ít thời gian dư | 672,80 | 69,80 | 94,38 | 14,07 | 398,30 | 0,50 | 168,18 | 193,87 |
| reference · lịch P09, EDF | **694,83** | 49,63 | 72,95 | 0,77 | 437,43 | 0,63 | 160,30 | 182,13 |
| static_guard · lịch P09, bảo vệ 90 | 691,93 | 52,03 | 85,08 | 0,77 | 444,80 | 0,70 | 141,07 | 109,20 |
| trigger · chuyển 20 theo ngưỡng, EDF | 694,83 | 49,63 | 72,95 | 0,77 | 738,57 | 0,03 | 105,02 | 8,93 |
| adaptive_edf · lịch thích nghi, EDF | 694,83 | 49,63 | 72,95 | 0,77 | 741,87 | 0,17 | 94,88 | 3,70 |
| unguarded · lịch thích nghi, bỏ bảo vệ | 693,30 | 51,20 | 84,70 | 6,13 | **742,10** | 0,13 | 94,99 | 6,30 |
| **candidate · lịch thích nghi, bảo vệ 90** | **691,93** | **52,03** | **85,08** | **0,77** | **740,20** | **0,10** | **89,27** | **0,03** |

Ngày thường, candidate đạt 92,26% đúng hạn, trung bình 6,03 hồ sơ hoàn tất muộn. Ngày tới sớm đạt 98,69% và có 9,70 hồ sơ hoàn tất muộn. Dịch giờ đến ảnh hưởng cả hạn chặn cuối ngày. Không so trực tiếp hai tỷ lệ này để quy phần chênh cho thuật toán.

### Độ bất định của chênh lệch

Hiệu bằng candidate trừ đối chứng, đơn vị hồ sơ đúng hạn mỗi ngày. Dùng khoảng t hai phía 95% trên 30 hiệu ghép cặp, độ lệch chuẩn mẫu chia căn 30, bậc tự do 29. Dãy hạt được dùng lại giữa hai tình huống. Các khoảng chỉ mô tả độ biến động của bộ sinh, chưa hiệu chỉnh nhiều phép so sánh.

| Tình huống | Đối chứng | Hiệu | Độ lệch chuẩn | Khoảng 95% | Nhỏ nhất đến lớn nhất | Thắng / hòa / thua |
|---|---|---:|---:|---|---|---|
| Thường | baseline | +147,90 | 20,50 | [140,24 đến 155,56] | +103 đến +186 | 30 / 0 / 0 |
| Thường | reference | −2,90 | 3,94 | [−4,37 đến −1,43] | −11 đến +5 | 5 / 7 / 18 |
| Sớm | baseline | +5,87 | 6,88 | [3,30 đến 8,44] | −4 đến +25 | 24 / 2 / 4 |
| Sớm | reference | +302,77 | 62,70 | [279,35 đến 326,18] | +181 đến +427 | 30 / 0 / 0 |
| Sớm | trigger | +1,63 | 7,21 | [−1,06 đến 4,33] | −27 đến +14 | 20 / 1 / 9 |
| Sớm | adaptive_edf | −1,67 | 3,71 | [−3,05 đến −0,28] | −17 đến +3 | 10 / 2 / 18 |

### Đổi ca có giá trị đến đâu?

Giữ EDF trên ngày đến sớm, chuyển từ lịch P09 sang lịch thích nghi cho thêm 304,43 đúng hạn. Giữ lịch thích nghi rồi đổi từ EDF sang quy tắc mới mất 1,67. Hai hiệu cộng lại thành +302,77 trước làm tròn. Nếu không được đổi ca, riêng quy tắc mới trên lịch P09 chỉ cải thiện 7,37 hồ sơ trên ngày đến sớm và giảm 2,90 vào ngày thường.

Số đến trước phút 30 nằm trong khoảng 3–18 ngày thường và 42–70 ngày đến sớm. Hai khoảng tách hẳn. Mô hình không chuyển người ngày thường và chuyển 24 người ở 29/30 ngày đến sớm. Ngày 3402 có 42 lượt đến trước mốc, mô hình chuyển 20 người. Cùng bảo vệ 90 phút, ngưỡng 23 chuyển 24 người đạt 740,17 trên ngày đến sớm so với 740,20 của candidate. Hiệu +0,033 có khoảng 95% từ −0,035 đến +0,102. Cùng EDF, quy tắc ngưỡng 24 người đạt 741,83, lịch thích nghi đạt 741,87.

Ở cấu hình cố định này, duyệt mọi số quan sát nguyên từ 0 đến 750 cho quy tắc tương đương dưới đây. Đây là cách kiểm quyết định từ số đã thấy, không dùng bảng này trong bộ giải.

| Số đã thấy | 0–19 | 20 | 21–23 | 24–41 | 42 | 43–750 |
|---|---:|---:|---:|---:|---:|---:|
| Người chuyển ca | 0 | 4 | 12 | 16 | 20 | 24 |

### Giá của bảo vệ chờ

Giữ lịch thích nghi và thứ tự ưu tiên việc còn kịp hạn. Chỉ thay ngưỡng đưa hồ sơ đã chờ lâu lên đầu. Mốc 90 được chọn trước khi tổng hợp.

| Bảo vệ từ phút | Đúng hạn thường | Chờ lâu | p95 thường | Đúng hạn sớm | Chờ lâu | p95 sớm |
|---|---:|---:|---:|---:|---:|---:|
| 60 | 690,87 | 0,00 | 62,14 | 732,67 | 0,03 | 64,62 |
| 90 | 691,93 | 0,77 | 85,08 | 740,20 | 0,03 | 89,27 |
| 120 | 693,17 | 4,07 | 85,11 | 741,90 | 4,43 | 95,62 |
| Tắt | 693,30 | 6,13 | 84,70 | 742,10 | 6,30 | 94,99 |

Trên ngày đến sớm, so với tắt bảo vệ, mốc 90 mất 1,90 đúng hạn và giảm 6,27 ca chờ lâu mỗi ngày. So với EDF trên cùng lịch, mất 1,67 đúng hạn nhưng giảm 3,67 chờ lâu. Nếu trừ $\lambda$ điểm mỗi hồ sơ chờ lâu, mốc 90 vượt EDF trên cùng lịch ở ngày đến sớm khi $\lambda>50/110\approx0{,}455$. Với trọng số 0,5, hai giá trị là 740,18 và 740,02. Đây là quy đổi sở thích giả định. Ngày thường, chờ lâu trung bình bằng EDF và p95 cao hơn 12,13 phút ở mốc 90. Không có mức phạt chờ lâu nào làm đảo dấu chênh trung bình này.

**Phân bổ theo độ dài.** Trong số việc dài hơn 30 phút, ngày thường candidate đạt 84,98% đúng hạn, thấp hơn EDF trên cùng lịch 88,31%. Ngày đến sớm lần lượt là 96,43% và 96,73%. Đây là trung bình tỷ lệ từng ngày. Cần theo dõi nhóm này ngoài p95 tổng thể, vì ưu tiên ngắn khi cùng hạn có thể làm việc dài thiệt hơn.

### Nguồn lực

Mỗi chính sách có 408 giờ công danh nghĩa. Tỷ lệ sử dụng chỉ tính phút đang xử lý. Ca chuyển sớm cũng rời sớm. Chưa tính phụ cấp trực hoặc gián đoạn đời sống của nhân viên.

| Chính sách | Sử dụng thường | Đúng hạn / 100 giờ | Sử dụng sớm | Đúng hạn / 100 giờ | Số người đổi ca ngày đến sớm |
|---|---:|---:|---:|---:|---:|
| baseline | 69,19% | 133,34 | 89,86% | 179,98 | 0 |
| reference | 83,68% | 170,30 | 89,84% | 107,21 | 0 |
| adaptive_edf | 83,68% | 170,30 | 89,88% | 181,83 | 23,87 |
| candidate | 82,55% | 169,59 | 89,88% | 181,42 | 23,87 |

So với baseline ngày đến sớm, chỉ riêng chi phí quy đổi $5{,}87/23{,}87\approx0{,}246$ hồ sơ đúng hạn mỗi người chuyển đã đủ xóa phần tăng về số đúng hạn. Chưa gán tiền hay gộp tác động chờ lâu. Tỷ lệ sử dụng gần bằng nhau vẫn có thể đi cùng chất lượng khác xa do công suất không rơi vào cùng thời điểm.

## Kiểm tra thất bại và câu hỏi bảo vệ

- **Ngày thường 3426.** Cùng lịch, candidate đạt 687, muộn 8, tồn 55. EDF đạt 698, muộn 6, tồn 46. Mất 11 đúng hạn, trong đó 9 do tăng tồn và 2 do tăng hoàn tất muộn. Số chờ lâu giảm từ 1 về 0. Không được chỉ báo tỷ lệ chờ.
- **Ngày đến sớm 3421.** 62 hồ sơ trước phút 30 dẫn đến chuyển 24 người. Đến phút 480, candidate có 650 đúng hạn, 2 hoàn tất muộn và 98 chưa đóng, EDF cùng lịch có 648, 3 và 99. Kết ngày candidate chỉ còn 716 đúng hạn so với 733 của EDF, song p95 chờ giảm từ 111,55 xuống 94 phút và số chờ lâu giảm từ 27 xuống 1. Hồ sơ chờ lâu nhất vẫn tới 137 phút. Đối chứng chuyển 20 người + EDF đạt 743. Hiệu số cuối kỳ không thể được suy ra từ thứ hạng giữa ngày.
- **Báo động nhầm.** Dựng tay 55 việc một phút đến lúc mở cửa, sau đó 51 việc dài 60 phút đến lúc 540. Lịch P09 đủ 51 người cuối ngày nên hoàn tất đúng hạn cả 106. Chuyển 24 người làm số đúng hạn còn 82. Bỏ toàn bộ đợt muộn vẫn có cùng quyết định tại phút 30, vì dữ kiện được phép giống hệt nhau. Nếu không có khả năng phân biệt hai nguồn tải, cần thỏa thuận giới hạn điều động hoặc cập nhật ở nhiều mốc.
- **Tại sao có người rảnh nhưng hồ sơ vẫn chờ?** Người đó có thể không đủ kỹ năng hoặc không còn đủ phút liên tục. Giao người đa kỹ năng trước cho việc mà nhân viên chuyên môn cũng nhận được có thể chặn một việc chỉ còn người đa kỹ năng làm được.
- **Bộ giải có tối ưu toàn cục?** Không. Với một người, ba việc cùng tới, thời lượng và hạn lần lượt (30,35), (10,36), (10,37), các thứ tự ABC, ACB, BAC, BCA, CAB, CBA cho 1, 1, 1, 2, 1, 2 đúng hạn. Chính sách chọn A trước nên chỉ được 1. [Kiểm thử](test_queueing.py) vét cạn sáu thứ tự.

## Phạm vi kiểm chứng

[Phép đo](measurement.json) dùng một luồng, Windows, Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Trong lượt ghi sau khi bổ sung kiểm thử, xử lý 60 tổ hợp ngày và tình huống với 13 phương pháp gồm 9 trong API và 4 phân tích phụ. Đủ 780 nhật ký đã lưu, đọc lại và kiểm từng sự kiện, không phát hiện vi phạm. Có 240 nhật ký gốc được so cả chuỗi hành động với P09. Tổng thời gian thu thập và tổng hợp 27,97 giây, CPU 27,44 giây, bộ nhớ đỉnh của tiến trình 93,66 MiB. API trung bình 0,148 giây, tối đa 0,209 giây. Kiểm toán API trung bình 0,147 giây và tối đa 0,192 giây. Bản JSON API gọn nhất theo cách ghi không thêm khoảng trắng có kích thước tối đa 119.892 byte kể cả xuống dòng. Không tính khởi động trình thông dịch và nạp thư viện vào thời gian API.

Khi chạy lại sau khóa, các dấu vân tay mã nguồn, giao thức, bảng ngày và tệp tổng hợp khớp. Mức kiểm định hiện tại là SELF_CHECKED. Chưa có xác nhận trên dãy mới, kiểm định bên ngoài hay dữ liệu thực tế.
