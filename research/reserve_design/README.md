# RDL-100 · P04 nên kiểm xác suất vượt trần trước khi so điểm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Khuyến nghị cho thí nghiệm kế tiếp.** Giữ đệm đều đã hiệu chỉnh làm đối chứng chính. Đưa phương án theo vùng vào thử nghiệm với cùng phép kiểm nhị thức trên một dải biến động chung. Cả hai phải đáp ứng trần xác suất vượt tổng **hoặc** bất kỳ vùng nào rồi mới so điểm. Nếu ưu tiên giảm số lần vượt và độ lớn ở đuôi, đệm đều vẫn là lựa chọn đáng giữ trong mô phỏng. Chưa có căn cứ nói phương án theo vùng tốt hơn trên mọi tiêu chí.

[Đọc lại P04, đối chiếu P02 và P03](REVIEW.md) · [Kế hoạch trước đo](PROTOCOL.md) · [Toán, chứng minh và nguồn sơ cấp](METHODS.md) · [Thử bổ sung hậu nghiệm](FOLLOWUP.md) · [Thiết kế độc lập đề xuất](NEXT.md)

## Đổi câu hỏi đánh giá

Ở [Adaptive](../../adaptive/REPORT.md), dự phòng theo vùng hơn đệm 5% trung bình 257,35 nghìn đồng trên ba thế giới. Khi nhu cầu tăng mạnh, vẫn có 43/100 lượt vượt tổng. P02 cho thấy lợi thế ở đáy có thể đi cùng thiệt hại bình quân. P03 cho thấy kết luận phụ thuộc đối chứng và việc kiểm lại cận. Vì vậy cần tách ba câu hỏi.

1. Danh mục có hợp lệ lúc lập kế hoạch theo vốn tổng, vốn vùng, EL, công suất và một lựa chọn mỗi hồ sơ không?
2. Nếu lặp lại cú sốc trên chính danh mục đã chốt thì xác suất thiếu vốn ở bất kỳ trần nào là bao nhiêu? Khi thiếu, mức thiếu lớn tới đâu?
3. Nếu cùng phải qua một tiêu chuẩn rủi ro, cách dùng thông tin vùng có tạo thêm giá trị so với siết đều hai loại trần không?

Chỉ dùng lại 30 hạt **phát triển** 4201–4230, mỗi hạt 3.000 hồ sơ giả. Không dùng bảng hoặc hạt xác nhận. Tiền trong mọi bảng tính bằng nghìn đồng trên một danh mục trong 12 tháng. Các mức 5%, 0,095 và 0,15 là tham số của bài mô phỏng. Không thiết kế cấp tín dụng thật.

## Hai cách tạo phương án, cùng một cách kiểm

* **Đệm đều hiệu chỉnh** giải lại ở 21 mức co cả trần tổng và vùng từ 18% xuống 8%. Đây là đối chứng mạnh hơn việc chỉ so với mức 5% cũ.
* **Theo vùng hiệu chỉnh** tính kỳ vọng vốn có điều kiện theo độ lệch chung, tích phân qua nhiễu riêng và chặn xác suất sử dụng trước khi cộng vốn. Thử 21 độ lệch, yêu cầu đạt các trần kỳ vọng dưới từng vị trí vùng tăng mạnh. Hai dãy dùng cùng mục tiêu, cùng bộ giải và cùng thao tác sửa nghiệm rời rạc.
* **Kiểm riêng sau giải** cho từng danh mục. Mỗi lần bốc chung một cú sốc và một bộ nhiễu riêng. Xét cả bốn vị trí có thể tăng mạnh trên cùng lượt, đếm tối đa một biến cố. Dùng 1.024 lượt hiệu chỉnh. Theo thứ tự chốt trước, qua nếu có nhiều nhất 37 biến cố. Dừng ngay ở ứng viên đầu tiên không qua. Trong tiền tố đạt và phương án dự phòng tính theo mức dùng tối đa, chọn giá trị dự báo lớn nhất. Không thấy trước cú sốc chấm. [Chứng minh và giới hạn](METHODS.md) giải thích vì sao có thể dùng chung nhiễu và vì sao không được nhảy qua lần trượt.

Với đúng luật mô phỏng, trên một danh mục cố định, xác suất do mẫu hiệu chỉnh khiến một trong hai dãy chứng nhận nhầm rủi ro từ 5% trở lên không quá 5%. Hai mức 5% có ý nghĩa khác nhau. Đây không phải bảo đảm đồng thời cho mọi danh mục, cũng không khẳng định luật sinh phù hợp với dữ liệu bên ngoài.

## Kết quả theo kế hoạch ban đầu

Mỗi danh mục có thêm 2.048 nhiễu chẩn đoán độc lập với hiệu chỉnh. Cột “Một vùng” chọn ngẫu nhiên một vị trí tăng mạnh. Cột “Hợp” xét trường hợp có ít nhất một vị trí gây vượt với cùng nhiễu. Hai cột dùng độ lệch chuẩn chung 0,095. Cột cuối giữ nguyên phương án, tăng độ lệch chuẩn chung lên 0,15. ES95 là trung bình phần thiếu ở 5% lượt xấu nhất của từng danh mục theo phép hợp, sau đó lấy trung bình theo danh mục.

| Phương án | Vốn chừa | Một vùng | Hợp | Thiếu TB | ES95 | Hợp khi tăng độ lệch |
|---|---:|---:|---:|---:|---:|---:|
| Không đệm | 0,01% | 98,88% | 99,31% | 13.636,19 | 24.624,50 | 94,89% |
| Đệm 5% | 5,01% | 79,57% | 85,75% | 5.356,83 | 15.134,72 | 76,45% |
| Đệm 10% | 10,01% | 20,69% | 29,89% | 629,86 | 5.631,04 | 36,10% |
| Kịch bản RDL-21 | 4,58% | 82,90% | 88,28% | 5.969,11 | 15.924,23 | 79,00% |
| Vùng RDL-39 | 7,32% | 51,61% | 54,57% | 2.338,79 | 10.683,89 | 52,82% |
| Đệm đều hiệu chỉnh | 13,21% | 1,90% | **2,57%** | **34,38** | **687,63** | 9,87% |
| Theo vùng hiệu chỉnh | 12,52% | 2,66% | **3,22%** | **47,79** | **955,85** | 11,62% |

Tỷ lệ hợp cao nhất ước lượng trong một danh mục là 4,10% với đệm đều và 4,44% với cách theo vùng. Khoảng chênh trung bình theo vùng trừ đều là +0,65 điểm phần trăm, khoảng t mô tả theo 30 danh mục [0,26 đến 1,04]. Khi sai mô hình, 27/30 và 30/30 danh mục tương ứng có ước lượng trên 5%. Với danh mục phân bổ gần hết trần, biến động mạnh hơn cũng có thể tăng số lần nhu cầu hạ đủ thấp để thoát vượt. Không suy ra độ lệch lớn hơn luôn làm tỷ lệ vượt lớn hơn.

### Hiệu quả kinh tế

Giữ đúng [điểm cũ](../../pilots/reserves/PROTOCOL.md), S = G − 0,02H − E. G là thu ròng đã trừ EL, H là phần vốn chừa, E là số lớn hơn giữa phần vượt tổng và tổng phần vượt vùng. Bảng sau dùng **một hiện thực gốc mỗi hạt** chấm ba thế giới như RDL-39. Cột cuối đếm vượt tổng hoặc vùng với đúng vị trí nóng đã bốc của shift. Giá trị rủi ro ở bảng trên dùng các lượt nhiễu bổ sung, vì vậy hai bảng có mẫu số khác nhau. Các chỉ tiêu chi tiết có trong [development.json](development.json).

| Phương án | Base | Shift | Reversal | Bình quân đều | Phí chừa | Lượt vượt ở shift gốc |
|---|---:|---:|---:|---:|---:|---:|
| Không đệm | 33.663,89 | 34.633,67 | 22.661,50 | 30.319,69 | 0,25 | 29/30 |
| Đệm 5% | 34.682,90 | 40.700,36 | 21.823,08 | 32.402,12 | 165,22 | 23/30 |
| Đệm 10% | 33.434,90 | 43.017,00 | 20.984,45 | 32.478,78 | 330,26 | 8/30 |
| Kịch bản RDL-21 | 34.649,85 | 40.246,19 | 21.901,29 | 32.265,78 | 151,25 | 24/30 |
| Vùng RDL-39 | 34.257,89 | 42.287,37 | 21.450,81 | 32.665,36 | 241,42 | 14/30 |
| Đệm đều hiệu chỉnh | 32.512,18 | 42.587,16 | 20.469,48 | 31.856,27 | 435,86 | 0/30 |
| Theo vùng hiệu chỉnh | 32.702,63 | 42.809,61 | 20.583,47 | 32.031,90 | 413,30 | 2/30 |

* Theo vùng hơn đệm đều đã hiệu chỉnh **175,63** điểm, khoảng t mô tả 95% [61,84 đến 289,42], thắng 20 và thua 10. Trung vị chỉ +42,74. Năm hiệu lớn nhất đóng góp 69,27% tổng hiệu ròng. Không có lần lùi về phương án bão hòa. Không thấy vượt EL sau biến động ở ba thế giới gốc. Cả hai đều dùng 60 lượt rà soát.
* So với RDL-39, theo vùng hiệu chỉnh giảm 633,46 điểm bình quân, thua 22/30. So với đệm 10%, giảm 446,88 điểm và thua 25/30. Phần giá trị phải trả để hạ xác suất vượt là đáng kể. Không dùng điểm thắng đệm đều hiệu chỉnh để nói thắng mọi đối chứng.
* Hạt 4227 là phản ví dụ. Phương án theo vùng có 72/2.048 lần vượt so với 73 của đệm đều nhưng thua ở cả ba thế giới, bình quân −193,05. Ở hạt 4216, theo vùng hơn 962,21 điểm, đồng thời vượt 74 lần so với 31 lần. Một phần chênh lợi ích có thể đến từ việc tiêu nhiều ngân sách rủi ro hơn.

## Phép thử sau khi biết kết quả

[Bổ sung](FOLLOWUP.md) thay nhiễu hiệu chỉnh bằng giá trị lớn hơn giữa 0,095Z và 0,15Z trên cùng Z chuẩn. Đây là cách bao phủ cả đoạn độ lệch chuẩn theo từng đường nhiễu. Dùng đúng hai dãy và cùng mẫu chẩn đoán. Bảng [followup.json](followup.json) lưu riêng.

| Phương án | Vốn chừa | Hợp tại 0,095 | Hợp tại 0,15 | Hợp trên đoạn | Điểm bình quân cũ | Thay đổi điểm |
|---|---:|---:|---:|---:|---:|---:|
| Đệm đều | 14,99% | 0,18% | 2,73% | 2,73% | 31.333,33 | −522,94 |
| Theo vùng | 14,47% | 0,24% | 3,35% | 3,35% | 31.487,87 | −544,03 |

Ở mẫu này các biến cố trên đoạn trùng các biến cố tại 0,15. Chứng minh dùng giá trị bao, không dựa vào quan sát trùng đó. Theo vùng hơn đệm đều 154,54 điểm, khoảng mô tả [58,05 đến 251,03], thắng 23 và thua 7. Tỷ lệ vượt hợp ở 0,15 vẫn cao hơn 0,62 điểm phần trăm. Không có lần lùi. Hai phương án đều mất điểm trên khung chấm cũ khi mở rộng bảo vệ. Phép này được chọn sau khi thấy lỗi mô hình, **chưa phải xác nhận độc lập**.

## Tái lập

Từ thư mục gốc, dùng đúng môi trường dự án và chạy tuần tự. Lệnh cuối chạy lại cả hai phép đo, kiểm từng hàng của lượt đầu trước khi đối chiếu toàn bộ tệp bổ sung. Chỉ cần chạy lệnh giữa nếu muốn đối chiếu riêng cả cây tổng hợp ban đầu.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -X utf8 -m pytest -p no:cacheprovider -q research/reserve_design
& $py -B -X utf8 -m research.reserve_design.study
& $py -B -X utf8 -m research.reserve_design.followup
```

Các lệnh trên chỉ đọc. Khi dựng một bản sao trống, thêm `--save` lần lượt cho hai lệnh đo để tạo mới tệp, từ chối ghi đè. So sánh JSON chính xác dành cho môi trường ban đầu. Trên nền tảng khác cần phân biệt sai số số thực với thay đổi lựa chọn, số đếm hoặc điều kiện cứng.

[Tạo phương án](design.py) · [Đo thử](study.py) · [Phép bổ sung](followup.py) · [Kiểm thử](test_reserve_design.py). Đã chạy trên Windows Python 3.10.7, một luồng. Tám kiểm thử gồm ngưỡng nhị thức bằng số nguyên, vét cạn phản ví dụ dừng sai, tích phân số, đối chiếu sổ thu nhỏ trên mọi vị trí nóng, trường hợp chỉ vượt vùng, đuôi có khối tại 0, lựa chọn lùi, giới hạn mẫu và kiểm tra số liệu lưu. Khi chạy bổ sung đã tái lập đúng từng hàng gốc. Điểm được đối chiếu với [sổ dựng riêng](../../pilots/reserves/verify.py) trên cả ba thế giới. Chưa có reviewer độc lập ký nghiệm thu hoặc kiểm đa nền tảng.
