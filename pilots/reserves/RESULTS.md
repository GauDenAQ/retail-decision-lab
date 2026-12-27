# Cái giá của việc hạn chế thiếu vốn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Thiết kế cấp bài](PROTOCOL.md) · [Quy ước chương trình](../CONTRACT.md) · [Bằng chứng từng hạt](development.json) · [Cách chạy lại](README.md)

**Đệm theo vùng làm giảm thiếu vốn, nhưng chi phí lớn hơn phần phạt tránh được ở kịch bản gốc.** Mẫu phát triển là 30 danh mục, mỗi danh mục 3.000 hồ sơ. Đơn vị tiền là nghìn đồng cho 12 tháng, số trình bày làm tròn sau khi tính. Mỗi hạt tạo một bộ quyết định cho từng phương pháp. Dùng lại bộ quyết định ấy để chấm cả ba tình huống. Tất cả 90 bản ghi API đã qua đối chiếu độc lập, không lỗi cứng lúc chốt. Năm chính sách đều trả `FEASIBLE`.

## So với đệm 5%

| Tình huống | Δ thu ròng | Δ phí giữ chỗ | Thiếu vốn tránh được | Δ điểm | Khoảng t 95% của Δ điểm | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---|---|
| Gốc | −575,41 | +76,20 | 226,60 | **−425,01** | [−666,41 đến −183,60] | 3 / 0 / 27 |
| Tăng mạnh | −813,61 | +76,20 | 2.476,82 | **+1.587,01** | [942,95 đến 2.231,07] | 21 / 0 / 9 |
| Đảo chiều | −296,07 | +76,20 | 0 | **−372,27** | [−452,54 đến −292,00] | 1 / 0 / 29 |
| Tăng đều 10%, phụ | −679,95 | +76,20 | 1.068,96 | +312,80 | [−289,66 đến 915,27] | 9 / 0 / 21 |

Δ điểm bằng Δ thu ròng trừ Δ phí cộng phần thiếu vốn tránh được. Khi tăng mạnh, số danh mục vượt tổng giảm từ 23 còn 14 và số danh mục có ít nhất một vùng vượt giảm từ 7 còn 0. Trung bình ba mức thiếu lớn nhất giảm từ 14.336,39 xuống 9.878,89. Đệm 10% chỉ còn 8 lần vượt tổng, thiếu ở đuôi 4.624,52 và đạt điểm trung bình cao hơn phương án mới 729,63 trong tình huống này. Đổi lại đệm 10% thua phương án mới ở mọi hạt khi chấm gốc hoặc đảo chiều.

**Hai cấp so sánh.** Phép chính của giai đoạn phát triển là gốc, kết quả âm. Chỉ tiêu chính khi xác nhận theo [hợp đồng](../CONTRACT.md) là trung bình ba hiệu điểm trong từng hạt. Mỗi hạt có trọng số bằng nhau. Dưới đây chỉ báo cáo dãy phát triển. Kết quả là +263,24 [31,69 đến 494,80], thắng 18 và thua 12. Tình huống tăng mạnh quyết định dấu của kết quả này. Với trọng số hai trạng thái còn lại bằng nhau, ngưỡng hòa mô tả từ mẫu là khoảng 20,1% cho trạng thái tăng mạnh, giải phương trình 1.587,01p − (425,01 + 372,27)(1−p)/2 = 0. Đây là phép đọc độ nhạy sau khi xem dữ liệu, không ước lượng xác suất. Chênh lệch hai điểm thấp nhất của mỗi hạt lại là −372,27 bình quân, vì từng phương pháp đạt đáy ở đảo chiều trên mẫu này.

## Đọc ca thua và giới hạn của bảo vệ

- Hạt 4203 ở gốc, hai danh mục đều đủ vốn. Phương án mới nhận 33.604,9 và trả phí 247,5. Đệm 5% nhận 34.673,0 và trả phí 165,5. Chênh điểm −1.150,09 là đáy của phép so sánh chính.
- Hạt 4209 ngay cả khi tăng mạnh, đệm 5% cũng đã đủ. Chi phí thận trọng thêm khiến điểm giảm 994,73. Ngược lại ở 4225, dù phương án mới vẫn thiếu 9.810,7, điểm hơn đệm 5% tới 3.597,18.
- Hạt 4228 khi tăng mạnh, điểm phương án mới 40.597,1 và đệm 10% đạt 44.621,8. Đệm nhiều hơn có lợi trong ca đuôi này. Trên cả mẫu, phương án mới thắng đệm 10% ở 17 hạt khi tăng mạnh nhưng vẫn thua về trung bình.
- Hạt 4229 ở đệm 5% khi tăng mạnh có vượt tổng 1.778,61 và tổng vượt vùng 2.119,84. Phần phạt là 2.119,84. Chỉ kiểm tra trần tổng sẽ bỏ sót 341,23.
- Với phương án mới, 16/30 danh mục tăng mạnh rời tập bảo vệ. Chỉ 14 trong số đó vượt trần, hai ngoại lệ là 4206 và 4227. Khoảng cách tới tập trung bình 2.820,72 trên cả 30 hạt, chặn trên phần thiếu trung bình 2.701,10. Trong gốc và đảo chiều, mọi danh mục mới đều thuộc tập. Các mẫu này chưa làm vượt EL khi chấm ở bất kỳ phương pháp nào. Không suy rộng thành bảo đảm cho EL.

## Đường đánh đổi

Mọi biến thể phụ giữ nguyên cơ chế ra quyết định và dữ liệu. `s` là biên chung, `Γ` là số vùng được thêm một biên. Điểm mỗi tình huống dùng cùng hệ số phạt. Mỗi cột vượt đếm danh mục trên 30. Đuôi là trung bình ba giá trị E lớn nhất, lấy riêng cho từng phương pháp ở trạng thái tăng mạnh.

| s | Γ | Giữ lại trung bình | Điểm gốc | Điểm tăng mạnh | Điểm đảo chiều | Vượt tổng khi tăng | Vượt vùng khi tăng | Đuôi khi tăng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8% | 1 | 3,82% | 34.648,53 | 39.482,19 | 22.028,95 | 25 | 7 | 16.661,45 |
| 16% | 0 | 5,85% | 34.597,36 | 41.429,85 | 21.694,26 | 20 | 7 | 12.642,31 |
| **16%** | **1** | **7,32%** | **34.257,89** | **42.287,37** | **21.450,81** | **14** | **0** | **9.878,89** |
| 24% | 1 | 10,35% | 33.389,64 | 43.086,16 | 20.961,42 | 8 | 0 | 4.040,47 |
| 16% | 4 | 11,00% | 33.153,25 | 43.041,55 | 20.856,64 | 6 | 0 | 2.900,10 |

Ở cùng biên 16%, thêm bảo vệ một vùng làm giảm điểm gốc 339,47 và tăng điểm khi dịch chuyển 857,52 so với chỉ bảo vệ cú sốc chung. Bảo vệ cả bốn vùng giảm phần thiếu ở đuôi nhiều hơn nữa nhưng làm giảm tiếp điểm gốc. Giữ nguyên cấu hình chính đã chốt. Các biến thể cũng được so với cùng tập 16%, Γ = 1 trong hai chỉ số `distance_k` và `worst_shortfall_k` để đọc chung mức phơi nhiễm.

## Bảng kiểm toàn bộ đối chứng

Bảng đầu ghi trung bình toàn mẫu, kể cả giá trị 0. T và V là mức vượt tổng và tổng mức vượt vùng. Cột lượt lần lượt đếm danh mục vượt tổng, danh mục vượt vùng và tổng số vùng vượt trên 120 cặp danh mục–vùng. Cột EL là số danh mục vượt và mức vượt trung bình. E là phần thiếu bị phạt. Các thứ hạng đuôi có thể đến từ các hạt khác nhau.

| Tình huống | Chính sách | Thu | Phí | Điểm | T | V | E | Đuôi E | Lượt T / V / vùng | EL |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| base | baseline | 36.349,25 | 0,25 | 33.663,89 | 2.685,11 | 285,85 | 2.685,11 | 10.978,95 | 12 / 5 / 5 | 0 / 0,00 |
| base | reference | 35.074,73 | 165,22 | 34.682,90 | 226,60 | 0,00 | 226,60 | 2.163,51 | 4 / 0 / 0 | 0 / 0,00 |
| base | candidate | 34.499,32 | 241,42 | 34.257,89 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| base | scenario_v2 | 35.182,92 | 151,25 | 34.649,85 | 381,82 | 10,44 | 381,82 | 3.003,33 | 6 / 1 / 1 | 0 / 0,00 |
| base | fixed_10 | 33.765,16 | 330,26 | 33.434,90 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| shift | baseline | 47.852,00 | 0,25 | 34.633,67 | 13.218,08 | 1.746,41 | 13.218,08 | 23.881,06 | 29 / 16 / 19 | 0 / 0,00 |
| shift | reference | 46.043,51 | 165,22 | 40.700,36 | 5.166,55 | 448,21 | 5.177,93 | 14.336,39 | 23 / 7 / 8 | 0 / 0,00 |
| shift | candidate | 45.229,90 | 241,42 | 42.287,37 | 2.701,10 | 0,00 | 2.701,10 | 9.878,89 | 14 / 0 / 0 | 0 / 0,00 |
| shift | scenario_v2 | 46.192,77 | 151,25 | 40.246,19 | 5.772,11 | 566,69 | 5.795,34 | 15.313,33 | 24 / 9 / 10 | 0 / 0,00 |
| shift | fixed_10 | 44.184,79 | 330,26 | 43.017,00 | 837,52 | 0,00 | 837,52 | 4.624,52 | 8 / 0 / 0 | 0 / 0,00 |
| reversal | baseline | 22.661,75 | 0,25 | 22.661,50 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| reversal | reference | 21.988,31 | 165,22 | 21.823,08 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| reversal | candidate | 21.692,24 | 241,42 | 21.450,81 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| reversal | scenario_v2 | 22.052,54 | 151,25 | 21.901,29 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| reversal | fixed_10 | 21.314,71 | 330,26 | 20.984,45 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |
| uniform10 | baseline | 41.137,07 | 0,25 | 35.065,96 | 6.070,87 | 743,72 | 6.070,87 | 16.634,97 | 24 / 8 / 9 | 0 / 0,00 |
| uniform10 | reference | 39.634,81 | 165,22 | 37.933,14 | 1.536,45 | 121,81 | 1.536,45 | 7.503,11 | 10 / 4 / 4 | 0 / 0,00 |
| uniform10 | candidate | 38.954,86 | 241,42 | 38.245,94 | 467,49 | 0,00 | 467,49 | 3.262,92 | 6 / 0 / 0 | 0 / 0,00 |
| uniform10 | scenario_v2 | 39.762,13 | 151,25 | 37.771,14 | 1.839,74 | 180,59 | 1.839,74 | 8.371,39 | 11 / 4 / 4 | 0 / 0,00 |
| uniform10 | fixed_10 | 38.098,65 | 330,26 | 37.768,39 | 0,00 | 0,00 | 0,00 | 0,00 | 0 / 0 / 0 | 0 / 0,00 |

Bảng tiếp theo lấy điểm phương án mới trừ điểm từng đối chứng. Khoảng t hai phía 95% dùng độ lệch chuẩn mẫu (SD) của 30 hiệu chia căn 30 và 29 bậc tự do. P10 nội suy tuyến tính. Ngưỡng hòa là 10⁻⁸. Kết quả phát triển mang tính mô tả, chưa hiệu chỉnh nhiều phép so sánh. Hai nhóm hàng cuối dùng trung bình và cực tiểu riêng của mỗi phương pháp trong ba tình huống, loại phép thử phụ tăng đều 10%.

| Tình huống | Đối chứng | Δ bình quân | SD | Khoảng t 95% | P10 | Trung vị | Nhỏ nhất | Lớn nhất | Thắng / hòa / thua |
|---|---|---:|---:|---|---:|---:|---:|---:|---|
| base | baseline | 594,00 | 3.674,41 | -778,05 đến 1.966,05 | -1.990,99 | -1.647,25 | -2.601,91 | 8.915,98 | 11 / 0 / 19 |
| base | reference | -425,01 | 646,49 | -666,41 đến -183,60 | -848,39 | -555,89 | -1.150,09 | 1.953,26 | 3 / 0 / 27 |
| base | scenario_v2 | -391,95 | 850,56 | -709,56 đến -74,35 | -931,20 | -620,13 | -1.300,98 | 2.655,36 | 4 / 0 / 26 |
| base | fixed_10 | 823,00 | 223,64 | 739,49 đến 906,51 | 509,68 | 797,49 | 479,13 | 1.342,20 | 30 / 0 / 0 |
| shift | baseline | 7.653,70 | 3.498,97 | 6.347,16 đến 8.960,24 | 3.115,24 | 8.549,96 | -2.418,50 | 10.817,95 | 28 / 0 / 2 |
| shift | reference | 1.587,01 | 1.724,82 | 942,95 đến 2.231,07 | -725,89 | 1.546,74 | -994,73 | 3.597,18 | 21 / 0 / 9 |
| shift | scenario_v2 | 2.041,19 | 1.968,58 | 1.306,11 đến 2.776,27 | -878,23 | 2.121,33 | -1.177,31 | 4.286,58 | 23 / 0 / 7 |
| shift | fixed_10 | -729,63 | 2.178,20 | -1.542,98 đến 83,72 | -3.765,65 | 787,41 | -4.024,71 | 1.616,79 | 17 / 0 / 13 |
| reversal | baseline | -1.210,69 | 374,01 | -1.350,34 đến -1.071,03 | -1.766,82 | -1.072,21 | -2.004,34 | -549,25 | 0 / 0 / 30 |
| reversal | reference | -372,27 | 214,98 | -452,54 đến -292,00 | -641,09 | -341,44 | -848,59 | 22,49 | 1 / 0 / 29 |
| reversal | scenario_v2 | -450,48 | 248,57 | -543,30 đến -357,66 | -753,51 | -421,10 | -976,63 | 12,14 | 1 / 0 / 29 |
| reversal | fixed_10 | 466,36 | 233,56 | 379,15 đến 553,57 | 179,51 | 446,68 | 153,06 | 1.173,25 | 30 / 0 / 0 |
| uniform10 | baseline | 3.179,98 | 4.859,72 | 1.365,33 đến 4.994,63 | -2.092,03 | 880,76 | -2.350,54 | 10.708,28 | 20 / 0 / 10 |
| uniform10 | reference | 312,80 | 1.613,44 | -289,66 đến 915,27 | -799,01 | -536,82 | -1.276,76 | 3.564,10 | 9 / 0 / 21 |
| uniform10 | scenario_v2 | 474,80 | 1.930,80 | -246,17 đến 1.195,77 | -933,26 | -578,18 | -1.413,15 | 4.235,28 | 10 / 0 / 20 |
| uniform10 | fixed_10 | 477,55 | 979,04 | 111,97 đến 843,13 | -705,33 | 813,35 | -2.919,58 | 1.496,91 | 25 / 0 / 5 |
| mean_three | baseline | 2.345,67 | 2.003,45 | 1.597,57 đến 3.093,77 | 106,66 | 1.956,85 | -1.780,36 | 5.836,40 | 27 / 0 / 3 |
| mean_three | reference | 263,24 | 620,11 | 31,69 đến 494,80 | -498,56 | 289,29 | -802,63 | 1.452,54 | 18 / 0 / 12 |
| mean_three | scenario_v2 | 399,58 | 734,19 | 125,43 đến 673,74 | -556,06 | 465,19 | -737,84 | 1.850,03 | 19 / 0 / 11 |
| mean_three | fixed_10 | 186,58 | 682,22 | -68,17 đến 441,32 | -698,71 | 506,59 | -1.089,21 | 1.218,30 | 19 / 0 / 11 |
| worst_of_three | baseline | -1.210,69 | 374,01 | -1.350,34 đến -1.071,03 | -1.766,82 | -1.072,21 | -2.004,34 | -549,25 | 0 / 0 / 30 |
| worst_of_three | reference | -372,27 | 214,98 | -452,54 đến -292,00 | -641,09 | -341,44 | -848,59 | 22,49 | 1 / 0 / 29 |
| worst_of_three | scenario_v2 | -450,48 | 248,57 | -543,30 đến -357,66 | -753,51 | -421,10 | -976,63 | 12,14 | 1 / 0 / 29 |
| worst_of_three | fixed_10 | 466,36 | 233,56 | 379,15 đến 553,57 | 179,51 | 446,68 | 153,06 | 1.173,25 | 30 / 0 / 0 |

## Độ sát cận và tài nguyên

- Với mục tiêu lúc chốt, cận trên trừ giá trị nghiệm mới từ 1,73 tới 10,16, bình quân 6,19. Tỷ lệ trên trị tuyệt đối của cận trung bình 0,0179%, lớn nhất 0,0297%. Giá trị tăng so với chỉ giữ biến LP gần 1 từ 0 tới 362,23, trung bình 93,30 sau sửa và chọn phương án tốt nhất. Mỗi lần liệt kê cục bộ từ 2.304 tới 4.096 tổ hợp. Đây là sai số tối đa theo mục tiêu danh nghĩa của mô hình bảo vệ, không chặn sai số dự báo thu khi nhu cầu thay đổi.
- Chạy tuần tự trên Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Lượt lưu sau [RDL-46](REVIEW46.md) tốn 40,56 giây cho toàn bộ thực nghiệm gồm cả các phương án phụ. Trung bình / lớn nhất lần lượt là 270,70 / 325,44 ms cho API, 42,00 / 71,58 ms cho kiểm tra và 62,77 / 82,43 ms cho đo riêng chính sách mới, gồm dựng ma trận và giải. Bản ghi UTF-8 nén khoảng trắng trung bình 12.573 byte, lớn nhất 13.204 byte. Đỉnh bộ nhớ tiến trình Windows 114,06 MiB. Thời gian phụ thuộc máy.
- Lượt chạy lại với `--verify` tốn 37,27 giây, khớp toàn bộ phần ngoài `runtime`. [Kiểm thử thống kê](test_reserves.py) còn tính lại riêng chênh lệch, khoảng t, trung vị, phân vị, đuôi và số lần vượt từ bảng theo từng hạt. Các hàng lưu làm tròn tám chữ số thập phân, thống kê gốc tính trước làm tròn.

