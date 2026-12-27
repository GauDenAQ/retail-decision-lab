# P10 · Hỗ trợ khách giảm hoạt động có giúp họ quay lại?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ đối chứng ngẫu nhiên và thử hồi quy đơn giản được cập nhật đủ nhãn trước khi tăng độ phức tạp.** Trên 30 hạt phát triển, cách học mới tăng lãi kỳ vọng 1,61% so với P10 đã phát hành. Khi cùng dùng đủ 7.200 nhãn, hồi quy đơn giản còn tốt hơn cách mới. Với cú sốc sau ngày chốt, cách mới lỗ ở 29/30 lượt. Chưa có căn cứ để triển khai.

[Giao thức ban đầu](PROTOCOL.md) · [Thuật toán và kiểm định](METHODS.md) · [Số liệu từng lượt](development.json) · [Nguồn](sources.csv)

## Quyết định tại ngày chốt

Trong 5.000 hồ sơ giả lập, xét người đồng ý, có ít hơn hai liên hệ gần đây, mức hoạt động không quá 0,65 và giảm ít nhất 0,08. Mỗi người có thể không nhận hỗ trợ, nhận hướng dẫn số ngày 1 hoặc có hẹn hỗ trợ ngày 7. Thành công nghĩa là còn hoạt động ở cả ngày 60 và ngày 90. Tất cả mức phí và ngưỡng là giả định.

Quỹ 3.250 nghìn đồng, phí 5 nghìn mỗi lần, tối đa 650 người. Một người còn hoạt động đóng góp 70 nghìn cộng 0,9% chi tiêu tháng, phần cộng thêm bị chặn ở 200 nghìn. Gọi tổng này là $m$. Liên hệ có lãi dự báo khi mức tăng xác suất nhờ liên hệ lớn hơn $5/m$. Nếu $m=100$, tăng từ 5% lên 6% vẫn lỗ 4 nghìn. Tăng từ 50% lên 60% cho lãi 5 nghìn.

| Cách làm | Học từ lịch sử | Chọn người |
|---|---|---|
| Nguy cơ, `baseline` | Ba hồi quy logistic P10, chọn độ phạt theo tập xác nhận muộn hơn | Nguy cơ rời bỏ cao nhất trước, một nhánh chung có tỷ lệ thành công lịch sử cao nhất trong hai hỗ trợ |
| P10, `reference` | Cùng xác suất với cách trên | Chọn nhánh có lãi dự báo cao nhất cho từng người rồi lấy các lãi dương lớn nhất trong quỹ |
| DR, `candidate` | Chia năm phần, ước lượng xác suất ngoài phần, sửa sai số theo xác suất phân nhánh, chiếu về xác suất bằng hồi quy bậc hai có phạt | Cùng quy tắc giá trị với P10 |

DR dùng xác suất chỉ định đã biết trong thử nghiệm ba nhánh. [Chi tiết toán](METHODS.md) giải thích vì sao cách sửa này có kỳ vọng đúng đối với thử nghiệm lịch sử, cùng những sai số còn lại khi áp dụng ở kỳ sau.

## Kết quả phát triển

Mỗi hạt 3101–3130 chứa một quần thể và một lịch sử riêng. Đơn vị tiền ở tất cả các bảng là **nghìn đồng cho cả danh sách trong 90 ngày**. Trừ khi ghi khác, mỗi số là trung bình 30 lượt. Điểm là lãi tăng thêm so với không liên hệ theo xác suất mà chỉ bộ chấm biết. Dự báo là mức dùng khi chốt danh sách. Cột duy trì là số người còn hoạt động bền vững tăng thêm theo kỳ vọng. Cột hại đếm số người được chọn có xác suất thấp hơn nếu nhận hỗ trợ.

| Kịch bản | Cách làm | Dự báo | Điểm | Duy trì | Hại | Không bù phí |
|---|---|---:|---:|---:|---:|---:|
| Cơ sở | Nguy cơ | −3.661,80 | −3.917,92 | −5,21 | 399,13 | 507,10 |
| Cơ sở | P10 | 14.075,44 | 12.811,89 | 108,04 | 0,20 | 2,73 |
| Cơ sở | DR | 13.348,08 | 13.018,02 | 109,47 | 0,07 | 1,30 |
| Cú sốc | Nguy cơ | −3.661,80 | −13.361,55 | −84,27 | 635,87 | 644,57 |
| Cú sốc | P10 | 14.075,44 | −4.329,41 | −4,02 | 380,67 | 473,33 |
| Cú sốc | DR | 13.348,08 | −4.113,33 | −2,42 | 375,10 | 470,37 |

Trung bình có 1.614,97 người đủ điều kiện. Ba phương pháp đều dùng hết quỹ. Số liên hệ có hiệu không dương bằng số có hiệu âm trong các lượt này. Cột không bù phí đã bao gồm nhóm đó. So với kỳ vọng tăng 109,47 người ở cơ sở, trung bình thay đổi phát sinh trong mô phỏng DR là +108,17. Các phản thực từng người chỉ có trong bộ sinh dữ liệu.

Cú sốc giảm log-odds của hai hỗ trợ đi 0,8 sau ngày chốt, giữ nguyên nhánh không hỗ trợ. **Dữ liệu đầu vào và nghiệm trùng nhau giữa hai kịch bản** ở từng hạt. Chênh lệch dương khi gặp cú sốc chỉ cho biết DR lỗ ít hơn P10 trung bình. Không liên hệ có điểm 0 và vượt DR ở 29/30 lượt này.

### So sánh theo cặp

Lấy DR trừ P10 cùng hạt. Khoảng t hai phía 95% chỉ mô tả biến thiên theo bộ sinh. Hai kịch bản dùng chung hạt. Các lượt phát triển này tách khỏi mẫu xác nhận của [nghiên cứu chung](../CONTRACT.md).

| Kịch bản | Trung bình | Độ lệch chuẩn | Trung vị | Phân vị 10% | Nhỏ nhất / lớn nhất | Thắng / hòa / thua | Khoảng 95% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | 206,13 | 244,48 | 218,93 | −90,11 | −450,81 / 662,53 | 24 / 0 / 6 | 114,84 đến 297,42 |
| Cú sốc | 216,08 | 350,95 | 98,06 | −162,48 | −449,90 / 828,34 | 20 / 0 / 10 | 85,03 đến 347,13 |

### Phần tăng nằm ở đâu?

Giữ 5.000 người đích và các giới hạn như cũ. Bảng dưới cho điểm của từng biến thể. Các phép so phụ mang tính thăm dò, không dùng để thay đối chứng chính.

| Biến thể | Cơ sở | Cú sốc |
|---|---:|---:|
| P10 gốc, 5.400 người học, 1.800 người chọn hệ số phạt | 12.811,89 | −4.329,41 |
| Cùng 5.400 người, cố định phạt 8, bổ sung sau khi xem kết quả | 12.917,05 | −4.240,44 |
| Cùng đặc trưng P10, phạt 8, học đủ 7.200 người | 13.059,64 | −4.061,00 |
| Logistic bậc hai trực tiếp, đủ nhãn | 13.018,47 | −4.112,49 |
| DR bậc hai, phương án đã chọn trước | 13.018,02 | −4.113,33 |
| DR chỉ giữ đặc trưng chính | 13.071,56 | −4.044,13 |
| Giữ bước chiếu, bỏ sửa phần dư | 13.046,19 | −4.092,43 |

Phân rã **sau khi xem kết quả phát triển** theo thứ tự năm dòng đầu ở cơ sở cho +105,153 do đổi cách chọn phạt, +142,593 khi cộng nhãn mới, −41,167 khi đổi đặc trưng và độ phạt, −0,452 ở bước DR. Khoảng 95% của bước cuối từ −6,41 đến 5,50. DR kém hồi quy P10 dùng đủ 7.200 nhãn trung bình 41,62 nghìn, khoảng từ −74,43 đến −8,81. Không thể quy phần tăng 206,13 cho riêng DR. Cách chia chênh lệch phụ thuộc thứ tự, đồng thời 1.800 nhãn bổ sung đến từ một kỳ muộn hơn.

### Khi chỉ quan sát được nhánh đã chỉ định

Bộ chấm tiếp tục tạo thử nghiệm ngẫu nhiên riêng trên người mới. Mỗi người chỉ cho một nhãn quan sát. Dùng ước lượng tăng cường theo nghịch đảo xác suất chỉ định (AIPW) để so hai chính sách trên cùng phản hồi. Trung bình chỉ 126,03 trong 5.000 hồ sơ nhận hành động khác nhau giữa P10 và DR.

- Ở cơ sở, AIPW ước lượng chênh lệch trung bình **−210,85**, khoảng t 95% từ −867,01 đến 445,31. Ước lượng khác dấu với chênh lệch phản thực ở 18/30 lượt. Dữ liệu chỉ quan sát một nhánh chưa phân biệt chắc chắn hai cách.
- Ở cú sốc, chênh AIPW là −164,11, khoảng t từ −1.008,28 đến 680,07. Lỗ tuyệt đối của DR vẫn là tín hiệu quan trọng.
- Phân tích phương sai bổ sung dùng xác suất mô phỏng cho thấy căn của phương sai điều kiện trung bình ở cơ sở giảm từ 2.909,62 với IPW xuống 1.967,45 với AIPW. Nhiễu còn lớn so với mức tăng 206,13. [Cách tính](METHODS.md) tách sai số này khỏi biến động giữa các hạt.

### Hiệu chỉnh xác suất không quyết định chất lượng chính sách

Brier và ECE càng nhỏ càng tốt. Hai phương án cũ dùng cùng xác suất nên hai chỉ số trùng nhau, dù một cách lỗ và một cách có lãi ở cơ sở. RMSE của hiệu có đối chiếu với phản thực ẩn nên chỉ tính được trong mô phỏng.

| Kịch bản | Mô hình | Brier | ECE, 5 khoảng | RMSE của hiệu |
|---|---|---:|---:|---:|
| Cơ sở | P10 | 0,21644 | 0,03065 | 0,04754 |
| Cơ sở | DR | 0,21599 | 0,02744 | 0,04121 |
| Cú sốc | P10 | 0,20884 | 0,08137 | 0,17325 |
| Cú sốc | DR | 0,20907 | 0,08505 | 0,16894 |

Tại hạt 3108 ở cơ sở, Brier của DR tốt hơn 0,000606 nhưng lãi thấp hơn 198,87 nghìn. Kiểu đảo chiều này xảy ra 5/30 lượt. Ngược lại có 4/30 lượt lãi tốt hơn dù Brier xấu đi. Trong nhóm dự báo tăng từ 15 điểm phần trăm cho hỗ trợ ngày 7, DR dự báo trung bình +18,26 điểm. Hiệu phản thực là +16,60 ở cơ sở và −1,62 khi có cú sốc. Các bảng theo nhánh ở `development.json` cho phép so với AIPW chỉ dùng nhãn quan sát.

### Chi phí và phân bổ hỗ trợ

Khi đổi phí, giữ quỹ 3.250 và xếp lại từ cùng xác suất dự báo. Thay phí ảnh hưởng đồng thời tới số hồ sơ và thành phần danh sách.

| Phí | Số liên hệ DR | Chi DR | P10 cơ sở | DR cơ sở | P10 cú sốc | DR cú sốc |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1.366,57 | 2.733,13 | 19.902,55 | 20.176,51 | −11.753,51 | −11.467,91 |
| 5 | 650 | 3.250 | 12.811,89 | 13.018,02 | −4.329,41 | −4.113,33 |
| 10 | 325 | 3.250 | 6.703,64 | 6.805,90 | −2.632,91 | −2.524,01 |
| 20 | 162 | 3.240 | 2.623,93 | 2.677,43 | −2.491,36 | −2.455,28 |

Ở phí 2, liên hệ nhiều hơn làm lỗ nặng hơn khi hỗ trợ phản tác dụng. Không nên cố dùng hết quỹ. Với phí 5, gộp số đếm trên 30 hạt để xét cơ hội được hỗ trợ và tác hại. Mỗi bảng nhóm là một cách phân chia cùng 48.449 người đủ điều kiện, không cộng ngang giữa các cách chia.

| Nhóm | Đủ điều kiện | Chọn DR | Tỷ lệ được chọn | Tác động âm ở cơ sở | Tác động âm khi sốc |
|---|---:|---:|---:|---:|---:|
| Quen kênh số dưới 0,5 | 21.425 | 4.057 | 18,94% | 0 | 3.241 (79,89%) |
| Quen kênh số từ 0,5 | 27.024 | 15.443 | 57,15% | 2 | 8.012 (51,88%) |
| Phân khúc 0 | 14.711 | 3.810 | 25,90% | 0 | 1.754 (46,04%) |
| Phân khúc 1 | 22.857 | 9.267 | 40,54% | 0 | 5.347 (57,70%) |
| Phân khúc 2 | 10.881 | 6.423 | 59,03% | 2 | 4.152 (64,64%) |

Tỷ lệ tác động âm lấy mẫu số là số được chọn. Tỷ lệ chọn theo bốn vùng nằm trong khoảng 39,69–40,74%. Vùng chỉ để báo cáo. Phân khúc và độ quen số có tham gia dự báo. Chi tiêu quyết định biên lợi ích nên cách xếp theo lãi có thể tập trung hỗ trợ vào người chi nhiều. Đây là dấu hiệu cần điều tra về tiếp cận, chưa đủ để kết luận công bằng. Không có dữ liệu về nhu cầu hỗ trợ thiết yếu hoặc thuộc tính được bảo vệ.

Trước khi cân nhắc thử nghiệm riêng, cần thẩm định quyền từ chối, chi phí thật, mức chồng lấp, khả năng hỗ trợ ngoại tuyến và các giới hạn tác hại theo nhóm. Chốt trước cách theo dõi, ngưỡng dừng, nhóm đối chứng, cỡ mẫu và người có quyền tạm ngừng. Khi có dấu hiệu tác động âm, tạm ngừng đề xuất chủ động và giữ kênh hỗ trợ theo yêu cầu. Chưa kiểm chứng an toàn, hiệu quả dài hạn hay tính hợp lệ ngoài mô phỏng.

## Chạy và kiểm

Từ gốc kho, dùng môi trường của dự án. Không tải mô hình hay dữ liệu ngoài.

```powershell
.\.venv\Scripts\python.exe -B -m pytest studies/retention -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m studies.retention.development
.\.venv\Scripts\python.exe -B -c "import lab, json; from studies.retention import api; d=api.run(3101,'base'); print(d['explanation']); print(d['methods']['candidate']['score']); print(api.audit(json.loads(json.dumps(d,allow_nan=False))))"
```

[Lệnh tái lập](development.py) chạy đủ cả hai kịch bản ở 30 hạt phát triển. Mỗi lượt chính đi qua JSON, kiểm bằng [mã riêng](audit.py) rồi đối chiếu toàn bộ báo cáo với [kết quả đã lưu](development.json). Lệnh trả mã khác 0 nếu lệch. Không cần ghi lại tệp bằng chứng. Lệnh cuối chỉ xem một lượt và phải in `[]` nếu không phát hiện lỗi. [Các kiểm thử](test_retention.py) còn sửa có chủ đích hệ số, mốc nhãn, danh sách và điểm để thử khả năng phát hiện.

## Bài thực hành cho kỹ sư

Tạo một nghiên cứu mới, không sửa tệp đã khóa. Giả sử phí hướng dẫn ngày 1 là 5 và phí hẹn ngày 7 là 12. Giữ quỹ 3.250. Tìm ca mà xếp theo lãi cao nhất làm mất cơ hội chọn hai liên hệ khác. Cài quy hoạch động theo quỹ với ba lựa chọn mỗi người. Thêm giới hạn tiếp cận theo độ quen kênh số như một giả định rõ ràng, xét cả khả năng vô nghiệm. Trình bày tác động lên lãi, số hỗ trợ có ích và số người bị hại khi dịch chuyển.

| Tiêu chí | Điểm |
|---|---:|
| Bảo toàn thời điểm thông tin, phân nhánh ngẫu nhiên và tách bộ chấm | 20 |
| Mô hình quỹ, lựa chọn loại trừ nhau, phản ví dụ và chứng minh truy hồi | 25 |
| Đối chiếu vét cạn trên mẫu nhỏ, ngân sách sát biên, sửa nghiệm, dừng khi vô nghiệm | 20 |
| Chốt trước chỉ số, hạt mới, phân tích theo cặp, hiệu chỉnh và sai số ước lượng | 20 |
| Tác động theo nhóm, tác dụng ngược, giới hạn và giải thích ca thua | 15 |

Bài dùng nhãn kỳ sau để chọn người hoặc tư vấn từ kết quả mô phỏng như thể đó là dữ kiện kinh doanh thật chưa đạt.
