# Kết quả phát triển · RDL-21

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đệm động thắng về điểm bình quân so với P04 gốc trong cả hai tình huống. So với đệm 5%, lợi thế ở tình huống gốc còn bất định và đảo chiều khi mức sử dụng tăng.** Không chọn lại chính sách từ bảng này.

[Quy ước](PROTOCOL.md) · [Bằng chứng máy đọc được](development.json) · [Cận bổ sung](checks/bounds.json) · [Lệnh và từ điển](README.md)

Dùng đúng 30 seed 3301–3330, mỗi seed 3.000 hồ sơ. Hai kịch bản ghép cặp trên cùng seed và cùng quyết định. Kiểm độc lập trong mã trên 60 JSON, mỗi JSON có 4 phương pháp, tổng cộng 240 lượt chấm, **0 vi phạm lúc lập kế hoạch**. Có 30 đơn vị quan sát theo seed, không nhân đôi cỡ mẫu. Tất cả nghiệm chính có trạng thái FEASIBLE. Đơn vị tiền và điểm là nghìn đồng cho kỳ 12 tháng.

## So sánh ghép cặp

Mỗi hàng là điểm động trừ đối chứng. Khoảng t hai phía 95% dùng độ lệch chuẩn mẫu của 30 chênh lệch với 29 bậc tự do. Chúng mô tả biến thiên trong mô phỏng và nhạy với các đuôi lệch. Chưa thực hiện xác nhận trên mẫu mới. Không báo kiểm định nhiều giả thuyết.

| Kịch bản | Đối chứng | TB | Độ lệch chuẩn | Khoảng t 95% | Trung vị | P10 | Nhỏ nhất | Lớn nhất | Thắng / hòa / thua |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| Gốc | **Đệm 5%** | **66,02** | 244,70 | [−25,35, 157,39] | 122,96 | −347,32 | −549,03 | 350,76 | 24 / 0 / 6 |
| Gốc | P04.solve | 1.129,41 | 2.639,12 | [143,95, 2.114,88] | 588,12 | −1.171,06 | −1.574,79 | 6.459,53 | 16 / 0 / 14 |
| Gốc | Bảng PD | 10.380,21 | 3.460,58 | [9.088,00, 11.672,41] | 10.182,17 | 6.346,66 | 5.554,15 | 17.728,31 | 30 / 0 / 0 |
| +10% | **Đệm 5%** | **−151,74** | 356,23 | [−284,76, −18,73] | 3,59 | −598,78 | −751,51 | 336,00 | 15 / 0 / 15 |
| +10% | P04.solve | 3.349,04 | 3.553,65 | [2.022,09, 4.675,99] | 5.890,66 | −1.290,51 | −1.813,17 | 6.636,40 | 20 / 0 / 10 |
| +10% | Bảng PD | 12.848,55 | 4.121,77 | [11.309,45, 14.387,64] | 14.819,38 | 7.410,64 | 5.930,71 | 17.900,03 | 30 / 0 / 0 |

Dùng ngưỡng hòa 1e−8 theo [quy ước chung](../CONTRACT.md). Kết quả đếm cũng trùng ở ngưỡng 1e−7 ban đầu. Tệp JSON lưu hai cách đếm, cùng từng điểm, thu, phí, phần vượt tổng, vùng và dự phòng để kiểm lại bảng.

## Đường đánh đổi thu và vượt vốn

Mỗi ô là trung bình trên 30 lượt, trừ cột số lượt. G là thu trước phí giữ chỗ và phạt, đã trừ tổn thất kỳ vọng. E là phần thiếu vốn được phạt một lần. Đệm cố định là tỷ lệ siết trước, vốn thực chừa có thể lớn hơn một chút vì quyết định rời rạc. Đệm động trung bình 4,56%, dao động 4,294–4,653%.

| Phương án | Phí | G gốc | E gốc | Điểm gốc | Vượt tổng gốc | G +10% | E +10% | Điểm +10% | Vượt tổng +10% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P04 0% | 0,24 | 36.884,28 | 3.008,71 | 33.875,33 | 18 | 41.649,67 | 6.685,54 | 34.963,89 | 21 |
| 2,5% | 82,76 | 36.234,53 | 1.116,77 | 35.035,00 | 7 | 40.887,08 | 3.844,67 | 36.959,65 | 18 |
| Động | 150,36 | 35.706,20 | 551,10 | 35.004,74 | 4 | 40.261,35 | 1.798,05 | 38.312,94 | 15 |
| 5% | 165,38 | 35.575,95 | 471,85 | 34.938,72 | 4 | 40.111,06 | 1.481,00 | 38.464,68 | 10 |
| 7,5% | 247,76 | 34.912,43 | 90,47 | 34.574,20 | 1 | 39.335,98 | 572,42 | 38.515,80 | 4 |
| 10% | 330,34 | 34.270,58 | 0,00 | 33.940,24 | 0 | 38.580,05 | 114,19 | 38.135,51 | 2 |
| Bảng PD | 1,94 | 27.523,46 | 2.896,99 | 24.624,53 | 16 | 31.891,84 | 6.425,51 | 25.464,39 | 22 |

- Mức 2,5% hơn động **30,27** điểm ở base. Mức 7,5% hơn động **202,86** điểm ở shift. Mức 10% vẫn vượt tổng 2 lần ở shift. Đó là so sánh phụ trên lưới đặt trước, không chứng minh mức nào tối ưu.
- So với P04 gốc, động mất 1.178,08 và 1.388,32 thu ròng trung bình. Chi phí này đã có trong G. Không cộng thêm một khoản trừ mang tên chi phí cơ hội.
- Vượt vốn tổng lớn nhất của động là 7.957,93 và 13.007,28. Với đệm 5% là 7.345,99 và 12.376,19. Động vượt ít nhất một trần vùng trong 0 và 2 lượt, đệm 5% trong 0 và 1 lượt, P04 gốc trong 3 và 7 lượt. Trên mẫu này, không lần nào tổng vượt vùng lớn hơn vượt tổng. [Ca tay](test_api.py) buộc nhánh còn lại xảy ra.
- Vượt EL sau biến động chỉ thấy ở bảng PD với 2 và 3 lượt trong bốn phương pháp chính. Mọi phương pháp dùng đủ 60 lượt xem xét. Động thực hiện trung bình 257,27 lượt tăng so với 256,80 của đệm 5% và 271,97 của P04 gốc.

### Tại sao mất điểm?

Trên seed 3304 ở base, động hơn 33,18 thu ròng và tiết kiệm 13,99 phí nhưng bị phạt thêm 596,21. Chênh lệch từ số chưa làm tròn là −549,03. Trên seed 3317 ở shift, động thu thêm 90,72, tiết kiệm 19,31 và bị phạt thêm 861,54 nên thua 751,51. Phần thua đủ lớn để trung bình shift âm dù số lượt thắng và thua bằng nhau.

## Độ nhạy giá phạt và lưới kịch bản

Giữ nguyên nghiệm rồi thay đơn giá phạt λ. Chênh điểm bình quân động trừ 5% là 145,267 − 79,246λ ở base và 165,305 − 317,050λ ở shift. Hai điểm hòa lần lượt khoảng 1,833 và 0,521. Đây là giá hòa của hai tập quyết định đã chốt, không phải giá hòa sau khi tối ưu lại.

| λ | So với 5%, gốc | So với 5%, +10% | So với P04, gốc | So với P04, +10% |
|---:|---:|---:|---:|---:|
| 0 | 145,27 | 165,31 | −1.328,20 | −1.538,44 |
| 0,5 | 105,64 | 6,78 | −99,40 | 905,30 |
| 1 | 66,02 | −151,74 | 1.129,41 | 3.349,04 |
| 2 | −13,23 | −468,80 | 3.587,02 | 8.236,52 |

Với các biến thể dưới đây, giải lại bằng cùng dữ liệu quan sát trước chốt. Cột đổi là số chỉ số đề xuất thuộc đúng một trong hai nghiệm so với lưới chính, trung bình theo seed. Một lần đổi bậc cùng người có thể góp hai chỉ số.

| Mô hình | Đệm TB | Đổi | Điểm gốc | Vượt tổng gốc | Điểm +10% | Vượt tổng +10% |
|---|---:|---:|---:|---:|---:|---:|
| 3 trạng thái | 1,39% | 11,33 | 34.738,42 | 13 | 36.115,05 | 19 |
| 5 trạng thái | 4,56% | 0 | 35.004,74 | 4 | 38.312,94 | 15 |
| 9 trạng thái | 4,57% | 0,30 | 35.010,49 | 4 | 38.324,61 | 15 |
| Bỏ nhiễu riêng | 5,11% | 4,40 | 34.974,90 | 3 | 38.536,15 | 10 |
| Hệ số chung luôn 1,04 | 1,35% | 11,80 | 34.731,59 | 13 | 36.090,69 | 19 |

Ba lưới có cùng kỳ vọng 1,04 và phương sai 0,0096 nhưng khối xác suất gần chỗ bắt đầu chịu phạt khác nhau. Từ 5 lên 9 trạng thái, điểm trùng trong 26/30 cặp mỗi tình huống và thay đổi trung bình nhỏ. Lưới 3 trạng thái bỏ qua phần lớn rủi ro gần ngưỡng. Bỏ nhiễu riêng làm giảm hiệu ứng chặn xác suất ở 1, tăng dự phòng và cải thiện điểm shift 223,22. Điều này cho thấy sự phụ thuộc vào cách mô tả đuôi.

## Kiểm định xấp xỉ và chi phí tính

Cận LP trừ mục tiêu kế hoạch đạt bình quân 13,85, tối đa 67,70, tương ứng bình quân 0,039% và tối đa 0,1754% khi chia cho giá trị nghiệm. Bước sửa từ nghiệm làm tròn xuống tăng mục tiêu bình quân 45,05. Cơ chế chọn lại đối chứng không cải thiện thêm đáng kể ở lưới chính, chênh dưới 1e−8. [Kiểm tra Jensen bổ sung](MATH.md) tính cả nhiễu riêng bị thay bởi trung bình. Cận ghép tối đa 1,344% trong mô hình đó. Không có cận tương tự cho điểm chấm ngoài mô hình.

Đo tuần tự trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Lần gọi API đầu sau khi nhập thư viện mất 0,175 s. Trung bình 60 lượt là 0,160 s và lớn nhất 0,191 s. Kiểm lại JSON mất trung bình 0,0205 s, tuần tự hóa và đọc lại 0,00038 s. JSON nén khoảng trắng lớn nhất 10.087 byte. Toàn bộ phép đo phát triển và phân tích phụ trong [experiment.py](experiment.py) mất 23,01 s thực, 22,66 s CPU, đỉnh tiến trình 114,70 MiB. Chưa tính kiểm tra Jensen bổ sung. Không suy ra cam kết tốc độ trên máy khác.

| Hồ sơ | Đề xuất | Biến LP | Sinh dữ liệu (ms) | Ba đối chứng (ms) | Giải động (ms) | Chấm động (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 1.090 | 1.115 | 5,72 | 30,57 | 16,09 | 0,56 |
| 2.000 | 2.299 | 2.324 | 18,77 | 58,49 | 26,81 | 0,92 |
| 3.000 | 3.542 | 3.567 | 10,19 | 96,65 | 42,51 | 1,86 |

Ba dòng đo riêng một lần sau khi chạy mẫu trên seed 3301. Thời gian giải động là phần tăng thêm sau khi đã có đối chứng. Đỉnh RAM là đỉnh tích lũy cả tiến trình. Không diễn giải thời gian sinh 2.000 hồ sơ cao hơn 3.000 thành quy luật.
