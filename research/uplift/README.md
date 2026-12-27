# Giữ chân khách hàng khi hai kênh có chi phí khác nhau

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Kết quả sau khi khóa mã

[Cam kết trước đánh giá](https://github.com/GauDenAQ/retail-decision-lab/issues/13) · [Mã dùng để xác nhận](https://github.com/GauDenAQ/retail-decision-lab/tree/25b7a2bc539d5a5fc98512b3cb0aeb9cdbaffad5/research/uplift) · [Bảng 1.500 dòng](confirmation.csv) · [Đối chiếu độc lập](../../quality/uplift_confirmation/README.md)

**R thua T ở 70 trong 100 danh mục mới.** Mỗi danh mục gồm 4.096 hồ sơ trước lọc, trung bình 1.325,57 hồ sơ đủ điều kiện. Trong 90 ngày, R thấp hơn T trung bình 66,85 nghìn đồng sau phí. Khoảng tin cậy 95% của R trừ T từ −94,41 đến −39,30. Điểm này dùng xác suất ẩn của mô phỏng. Nếu chỉ có nhật ký phân công ngẫu nhiên, cả hai khoảng ước lượng IPW và AIPW đều chứa 0.

| Chính sách | Sau phí | Khi tác động yếu đi | Khi không có tác động |
|---|---:|---:|---:|
| Không hỗ trợ | 0 | 0 | 0 |
| Nguy cơ cao nhất | −1.229,85 | −14.705,74 | −3.072,00 |
| Lãi dự báo trên phí | 10.536,05 | −7.236,17 | −3.072,00 |
| T · ba hồi quy riêng | 10.547,79 | −7.135,39 | −3.072,00 |
| R · hồi quy phần dư | 10.480,93 | −7.280,01 | −3.072,00 |

Đơn vị là nghìn đồng trên cả danh mục. So với không hỗ trợ, cách xếp theo nguy cơ tăng trung bình 14,50 người duy trì hoạt động nhưng không bù được chi phí. Cả ba cột chấm cùng quyết định, vì thế không thể tính là ba lần xác nhận độc lập.

```sh
python -m research.uplift check-freeze
python -m research.uplift study --phase confirmation --plan research/uplift/confirmation_seeds.json --check
python -m quality.uplift_confirmation.review --check
```

Dùng Windows Python 3.10.7 để kiểm khớp từng byte theo bản tham chiếu. Cách thứ ba kiểm lại phép tính bằng mã khác với [phạm vi ghi ở đây](../../quality/uplift_confirmation/SCOPE.md).

## Trước khi xác nhận

**Kết luận trên tập phát triển.** Xếp người có nguy cơ rời bỏ cao nhất để liên hệ làm tăng số người duy trì hoạt động, nhưng khoản tăng không bù được phí. Chọn theo lợi ích tăng thêm cho kết quả khá hơn. Trong hai cách học có cùng bộ tối ưu, ba hồi quy logistic riêng (T) giúp danh sách đạt giá trị cao hơn hồi quy phần dư (R) trung bình 104,08 nghìn đồng mỗi kỳ. Khi hiệu quả can thiệp giảm đột ngột, cả hai cách đều lỗ.

[Phương pháp và dữ liệu](METHODS.md) · [Giao thức](PROTOCOL.md) · [Bài tập](EXERCISE.md) · [Biên bản chạy](HANDOFF.md)

## Chạy tại thư mục gốc

```powershell
.venv/Scripts/python.exe -B -m research.uplift run --seed 8801
.venv/Scripts/python.exe -B -m research.uplift explain --seed 8801
.venv/Scripts/python.exe -B -m research.uplift frontier --seed 8801
.venv/Scripts/python.exe -B -m pytest -q research/uplift
.venv/Scripts/python.exe -B -m research.uplift study --phase development --check
```

Lệnh `run` tính cùng lúc ba môi trường. Có thể thêm `--out ten-moi.json` để ghi một bản đầy đủ, rồi chạy `python -m research.uplift audit ten-moi.json` bằng cùng môi trường. Lệnh `explain` cho hai khách, thử ép từng hành động và tính lại phần giá trị dự báo phải hy sinh ở cả danh sách. Lệnh `frontier` thử năm mức quỹ, giữ nguyên mô hình. Hai lệnh sau chỉ dùng cho học tập với hạt phát triển.

## Đọc bảng so sánh

Tập phát triển gồm đủ 32 hạt 8801–8832. Mỗi hạt có 4.096 hồ sơ mới, trung bình 1.328,25 người đủ điều kiện. Quỹ 3.072 nghìn đồng. Hướng dẫn số ngày 1 tốn 4 nghìn. Hẹn hỗ trợ ngày 7 tốn 12 nghìn. Một người có thể nhận một trong hai gói hoặc không nhận gói nào. Thước đo chính là **tổng giá trị kỳ vọng tăng thêm sau phí** so với không hỗ trợ, tính bằng nghìn đồng trong 90 ngày. Không dùng doanh thu giao dịch làm lợi ích.

| Chính sách | Tương lai cơ sở | Cú sốc | Hết tác động | Liên hệ ở cơ sở | Hiệu âm ở cơ sở |
|---|---:|---:|---:|---:|---:|
| Không hỗ trợ | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Nguy cơ cao, chỉ dùng kênh số | −1.250,88 | −14.613,63 | −3.072,00 | 768,00 | 382,41 |
| T tham lam theo lãi trên phí | 10.896,55 | −6.756,95 | −3.072,00 | 717,69 | 32,66 |
| T và quy hoạch động | 10.916,73 | −6.682,60 | −3.072,00 | 715,13 | 32,03 |
| R và quy hoạch động | 10.812,65 | −6.798,45 | −3.072,00 | 718,31 | 37,41 |

Các số là trung bình trên hạt. Hiệu âm đếm những lượt liên hệ làm giảm xác suất hoạt động ở cả hai mốc 60 và 90 ngày theo bộ sinh. Đây không phải số người mất hoạt động quan sát được. Chính sách xếp nguy cơ tăng ròng 14,31 người bền vững kỳ vọng nhưng lỗ sau phí. T tăng ròng 99,34 người kỳ vọng. Mốc lý tưởng biết xác suất ẩn đạt 12.367,05 nghìn ở cơ sở và 1.633,93 nghìn khi có cú sốc. Mốc này chỉ để tham chiếu.

**Tách đóng góp của mô hình và tối ưu.** Giữ quy hoạch động, R trừ T đạt −104,08 nghìn, tương đương −0,95% trung bình T, khoảng t 95% mô tả từ −161,23 đến −46,93. R thắng 7 và thua 25 hạt. Trường hợp thấp nhất là −645,25 ở hạt 8811, cao nhất +225,86 ở hạt 8822. Giữ mô hình T, tối ưu chính xác chỉ hơn tham lam 20,17 nghìn, với 20 thắng, 8 hòa, 4 thua. Nghiệm tốt nhất trên dự báo vẫn có thể thua khi chấm theo xác suất ẩn.

**Có thể gặp rủi ro ở đâu?** Với T, nhóm khuyết mức quen số chiếm trung bình 171,16 trong 715,13 lượt liên hệ nhưng có đến 30,06 trong 32,03 hiệu âm. Biết xác suất phân công không bù được thông tin thiếu của người cần hỗ trợ. Đây là phân tích mô tả sau khi xem dữ liệu. Cần thêm một thử nghiệm trước khi đặt chính sách riêng cho nhóm này.

## Dự báo, nhật ký và phản thực

Từng người trong lịch sử và nhật ký đánh giá chỉ có kết quả của đúng một nhánh ngẫu nhiên. Xác suất phân công nhỏ nhất 0,15. Trên 32 lượt đánh giá, ô nhỏ nhất trong chín ô mức quen số và nhánh có 52 người. Brier và ECE dùng dữ liệu quan sát có trọng số. RMSE hiệu ứng dùng xác suất ẩn của mô phỏng. Các công thức kỳ vọng AIPW áp dụng theo phân công ban đầu. Nếu mất một ô thì dừng, vì [chỉ giữ nhật ký đủ ô có thể làm lệch phép đo](METHODS.md).

| Mô hình tại môi trường cơ sở | Brier ↓ | ECE ↓ | RMSE hiệu ứng ↓ |
|---|---:|---:|---:|
| Xác suất hằng theo nhánh | 0,24625 | 0,02562 | 0,10416 |
| T | 0,21756 | 0,04102 | 0,05856 |
| R | 0,21758 | 0,04019 | 0,06026 |

T và R gần như hòa về Brier. Mô hình hằng có ECE thấp hơn cả hai nhưng sai số hiệu ứng lớn hơn. Độ chính xác dự báo riêng lẻ không quyết định chất lượng của danh sách.

AIPW ước lượng giá trị từ một kết quả quan sát mỗi người, với xác suất phân công đã biết và mô hình trung gian học trên kỳ trước. Ở cơ sở, chênh R trừ T ước lượng bằng AIPW trung bình −650,89 nghìn, trong khi chênh theo xác suất ẩn là −104,08 nghìn. Hai cách đo **khác dấu ở 12/32 hạt**. RMSE chênh AIPW so với bộ chấm là 1.428,16 nghìn, so với 2.209,72 nghìn nếu chỉ dùng IPW. Danh sách R và T chỉ khác hành động ở trung bình 60,38 người mỗi kỳ. Phần lớn khách hàng triệt tiêu trong phép trừ.

Ngay cả khi cả hai hiệu ứng bằng 0, hai danh sách cùng chi 3.072 nghìn nhưng AIPW cho chênh trung bình −483,07 nghìn. Kiểm bổ sung sau lượt xem sơ bộ đã liệt kê sáu khả năng phân công và kết quả trên từng dòng. Sai số đồng nhất thức kỳ vọng có điều kiện dưới $6\times 10^{-14}$ nghìn cho mọi dòng ở ba môi trường. Độ lệch chuẩn của nhiễu đo chênh trung bình trong môi trường rỗng là 239,35 nghìn. Phép kiểm xác nhận công thức. Nhiễu vẫn lớn so với mức khác biệt cần đo. Quyết định dựa trên một lần chấm có thể sai hướng.

## Tệp có thể kiểm lại

- [development.json](development.json) ghi thống kê theo môi trường, chênh theo cặp, chỉ số bảo vệ và tham số đã chọn.
- [development.csv](development.csv) có 480 dòng, mỗi bộ ba hạt, môi trường và chính sách chỉ xuất hiện một lần. Khi tính chênh, ghép cùng hạt trong một môi trường.
- [development.jsonl](development.jsonl) giữ đủ 32 bản ghi gồm dấu đầu vào, trọng số, hành động theo thứ tự mã đủ điều kiện, bảng điểm và thông tin đo. Chuỗi hành động mã hóa 0, 1, 2 tương ứng không làm, ngày 1 và ngày 7.
- [development_resources.json](development_resources.json) ghi thời gian và môi trường của bản đã sửa sau kiểm chéo. Chi phí của nhật ký ngẫu nhiên được báo riêng, không trừ vào quỹ áp dụng chính sách. [Biên bản RDL-96](HANDOFF.md) giữ dấu và kết quả trước sửa.

Ba môi trường dùng cùng quyết định. Cú sốc làm giảm 0,8 log-odds của cả hai can thiệp. Không có kênh nào tự thích nghi sau khi đã chốt. Toàn bộ số ở đây thuộc tập phát triển, không dùng để xác nhận hiệu quả ở dân số thực. Quy trình cho đợt độc lập do Leader giữ ở [HANDOFF.md](HANDOFF.md).
