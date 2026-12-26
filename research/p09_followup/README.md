# P09. Đổi ca hay đổi thứ tự nhận hồ sơ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Nếu lịch đến chưa ổn định, hãy thử ưu tiên hạn gần nhất trên lịch ca hiện có trước.** Trong hai tình huống đã xét, thay quy tắc đến trước xử lý trước bằng ưu tiên hạn gần nhất trên lịch cũ đều tăng số hồ sơ đúng hạn ở cả 20 lượt. Đổi ca đem lại phần lớn mức tăng trong ngày thông thường nhưng gây thiệt hại lớn khi khách tới sớm. Cả hai thay đổi cần được kiểm tra thêm về thời gian chờ.

Đây là phân tích bổ sung sau khi đã thấy [kết quả khóa](../../reports/evaluation.json) của P09. Trên năm lượt ban đầu, cùng dùng lịch tính từ nhu cầu lịch sử, quy tắc ít thời gian dư đạt trung bình 688,2 hồ sơ đúng hạn so với 703,6 của quy tắc hạn gần nhất. Chênh lệch −15,4 hồ sơ mỗi ngày, thua 5/5. Không thay thế số này, không chọn lại thuật toán chính và không cộng các lượt dưới đây vào bảng đánh giá đã phát hành.

## Tách hai quyết định

Lịch cố định chia 34 người ca sớm và 34 người ca muộn. Lịch theo dự báo dùng đúng 68 người đó nhưng bố trí 17 sớm và 51 muộn. Cả hai ca dài 360 phút, bắt đầu lần lượt ở phút 0 và phút 240. Lịch theo dự báo tối đa hóa số phút nhu cầu lịch sử có thể đáp ứng, chưa trực tiếp tối ưu số hồ sơ đúng hạn. Mỗi lịch kết hợp đủ ba quy tắc dưới đây.

- FIFO nhận hồ sơ đã sẵn sàng lâu nhất.
- EDF nhận hồ sơ có hạn gần nhất.
- Slack nhận hồ sơ có hạn trừ thời gian xử lý nhỏ nhất. Tại cùng thời điểm, cách này ưu tiên việc dài hơn khi hai hạn giống nhau.

Mỗi ngày có 750 hồ sơ giả lập, khả năng phát sinh yêu cầu làm lại là 16%. Mỗi hồ sơ cần đúng kỹ năng và đủ thời gian liên tục trong ca. Khi phải làm lại, chỉ sau khi hoàn tất lượt đầu mới biết cần lượt sau. Cả sáu cách dùng cùng khách, thời điểm, hạn, nhân sự và biến ngẫu nhiên quyết định làm lại. Mỗi ngày có hồ sơ đúng hạn, hoàn tất muộn và tồn, tổng đúng 750.

## Hai mươi ngày mô phỏng ở mỗi tình huống

Dùng hạt mới 2201–2220, cỡ `standard`. Mỗi ô là trung bình theo ngày. Cột chờ là trung bình của phân vị 95% tính riêng từng ngày, đơn vị phút. Hồ sơ chưa được nhận vẫn tích lũy thời gian chờ đến cuối ngày. [Số từng lượt](days.csv) và [tổng hợp có khoảng tin cậy](summary.json) được tạo trực tiếp từ mã.

| Lịch | Quy tắc | Đúng hạn, bình thường | Tồn | Chờ | Đúng hạn, đến sớm | Tồn | Chờ |
|---|---|---:|---:|---:|---:|---:|---:|
| Cố định | FIFO | 515,85 | 169,65 | 113,57 | 667,90 | 0,30 | 73,05 |
| Cố định | EDF | 545,75 | 169,30 | 136,73 | 734,10 | 0,25 | 109,01 |
| Cố định | Slack | 519,30 | 178,50 | 138,45 | 731,45 | 0,05 | 115,01 |
| Dự báo | FIFO | 665,95 | 50,80 | 51,37 | 391,55 | 0,55 | 156,46 |
| Dự báo | EDF | 692,70 | 52,35 | 72,26 | 454,15 | 0,50 | 156,56 |
| Dự báo | Slack | 671,05 | 71,85 | 94,85 | 416,90 | 0,25 | 165,28 |

Ở tình huống đến sớm, đặt `peak_shift=-2`. Giờ đến lùi hai giờ, chặn ở giờ 0 và giữ phút lẻ. Hạn được tính lại theo giờ đến, vẫn chặn ở cuối ngày. Cấu hình này dồn nhiều việc vào đầu ngày và giảm số việc sát giờ đóng cửa. Dự báo cũ giữ nguyên. Đó là một cú sốc giả định cụ thể, chưa đại diện cho mọi ngày bất thường.

**Chỉ đổi thứ tự.** Giữ ca cố định, EDF hơn FIFO 29,90 hồ sơ mỗi ngày bình thường, khoảng tin cậy 95% từ 25,23 đến 34,57. Khi đến sớm, chênh lệch là +66,20. Đổi lại, số hồ sơ chờ trên 120 phút tăng từ 26,80 lên 58,95 ở ngày thường và từ 1,05 lên 21,65 khi đến sớm. Cần giới hạn chờ khi thử nghiệm.

**Chỉ đổi ca.** Giữ EDF, lịch dự báo hơn lịch cố định 146,95 hồ sơ ở ngày thường, khoảng 95% từ 138,36 đến 155,54. Khi đến sớm, lịch dự báo kém 279,95 hồ sơ, khoảng từ −308,16 đến −251,74. Cả 20 lượt đảo dấu. Không thể suy từ kết quả ngày thường rằng luôn nên dồn người về ca muộn.

**Cùng thay hai yếu tố.** Từ lịch cố định với FIFO sang lịch dự báo với EDF, số đúng hạn ngày thường tăng 176,85. Đổi ca trước cho +150,10 rồi đổi quy tắc cho +26,75. Đổi quy tắc trước cho +29,90 rồi đổi ca cho +146,95. Trung bình hai thứ tự, đóng góp quy ước của lịch là 148,525 và của quy tắc là 28,325. Tương tác bằng 146,95 − 150,10 = −3,15, khoảng 95% từ −9,43 đến 3,13. Đây là cách chia phần chênh trong mô phỏng, không phải ước lượng tác động thực địa.


## Vì sao Slack thua EDF dù cùng lịch?

Giữ lịch dự báo và ngày bình thường. So với EDF, Slack kém 21,65 hồ sơ đúng hạn mỗi ngày ở 20/20 lượt. Độ lệch chuẩn mẫu 7,28, chênh lệch từng ngày từ −32 đến −11, khoảng tin cậy 95% của trung bình từ −25,06 đến −18,24. Tồn tăng 19,50 hồ sơ và số đã xong nhưng muộn tăng 2,15. Cộng hai khoản này khớp 21,65 hồ sơ. Phân vị chờ tăng từ 72,26 lên 94,85 phút.

[Đối chiếu cùng mã hồ sơ](effects.csv) cho thấy hai quy tắc ưu tiên các nhóm khác nhau. Trong 15.000 hồ sơ qua 20 ngày thường, đếm riêng những hồ sơ chỉ đúng hạn khi dùng một trong hai quy tắc. Phân nhóm theo thời lượng ban đầu, không cộng lượt làm lại.

| Thời lượng gốc | Chỉ EDF đúng hạn | Chỉ Slack đúng hạn |
|---|---:|---:|
| Đến 20 phút | 659 | 0 |
| 21–30 phút | 112 | 143 |
| Trên 30 phút | 7 | 202 |
| Tổng | 778 | 345 |

Slack giúp một số việc dài nhưng số việc ngắn mất hạn nhiều hơn. Chênh 778 − 345 = 433, đúng bằng 21,65 × 20. Bảng này mô tả ai đổi kết quả, chưa chứng minh một quyết định cụ thể gây ra mọi khác biệt sau đó.

**Phản ví dụ.** Một người rảnh tại phút 0, không phải làm lại. Hai việc A và B cùng tới, lần lượt cần 10 và 30 phút, hạn 60 và 70. C tới phút 20 cần 10 phút, hạn 40. EDF làm A rồi B, khiến C xong ở phút 50 và trễ. Slack làm B trước, tới phút 30 nhận C rồi A và cả ba đều đúng hạn. Ngược lại, nếu ba việc cùng tới phút 0 có cặp thời lượng và hạn là (10, 12), (10, 22), (40, 40), EDF giúp hai việc đầu đúng hạn, Slack chỉ kịp việc dài. [Bộ kiểm](test_followup.py) chạy cả hai ví dụ. Với lịch cố định trong tình huống đến sớm, Slack còn vượt EDF ở 7/20 lượt.

## Cách ra quyết định khi chưa biết tần suất ngày bất thường

Gọi $p$ là tỷ lệ giả định ngày đến sớm trong một hỗn hợp chỉ gồm hai tình huống trên. Khi cả hai cùng dùng EDF, mức tăng theo lịch dự báo là $146{,}95(1-p)-279{,}95p$. Đường này cắt 0 ở khoảng 34,42%. Nếu $p=25\%$, tăng trung bình 40,225 hồ sơ, vẫn có một cặp hạt cho kết quả âm. Nếu $p=50\%$, giảm 66,5 hồ sơ và cả 20 cặp đều âm. Đây là minh họa độ nhạy theo giả định. Chưa biết xác suất thật và không nên dùng 34,42% làm ngưỡng vận hành.

Trước khi thử, kiểm tra phân bố giờ đến theo ngày trong tuần, thời lượng thực, tỷ lệ làm lại và khả năng đổi ca. Giữ riêng kỳ kiểm tra chưa dùng để chọn quy tắc. Thống nhất trần thời gian chờ và mức tồn trước khi mở kết quả. Nếu dữ liệu giờ đến sai lệch, chỉ đánh giá thứ tự nhận việc trên ca hiện có. Khi thời gian chờ không đạt, giữ quy trình đã duyệt và trả quyền điều phối cho trưởng ca.

## Tái lập độc lập với báo cáo chính

Từ thư mục gốc, chạy trong môi trường dự án.

```powershell
.\.venv\Scripts\python.exe -B -m pytest research/p09_followup -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m research.p09_followup.run
```

[Lệnh chạy](run.py) kiểm dấu vân tay mã P09 với bản đánh giá gốc. Mỗi lần thực thi tính lại đúng 240 lịch xử lý gồm 20 hạt × 2 tình huống × 6 cách và so lại ba tệp kết quả. Cờ `--record` chỉ dùng lần đầu khi cả ba tệp chưa có. Tệp `days.csv` giữ dấu vân tay đầu vào và nhật ký để đối chiếu mà không cần lưu toàn bộ các bước. [Bộ kiểm phút](trace.py) lập lịch lại theo từng phút bằng danh sách chờ riêng, đối chiếu thứ tự, giờ xử lý, thời điểm quay lại, danh sách tồn và số đúng hạn. Sau đó bộ kiểm P09 gốc đối soát ràng buộc và phân tách hồ sơ.

Mỗi khoảng tin cậy dùng phân phối t cho chênh lệch ghép theo 20 hạt. Hai tình huống tái sử dụng cùng hạt để so điều kiện, không có 40 ngày độc lập. Không hiệu chỉnh nhiều so sánh. Các khoảng chỉ mô tả biến thiên theo bộ sinh và không tính sai số giả định.

Lượt ghi và lượt tái lập đều trả mã 0. Lượt ghi mất 5,039 giây tính toán trong tiến trình, 4,938 giây CPU và bộ nhớ đỉnh 84,39 MiB. Lượt tái lập mất 5,463 giây, CPU 5,406 giây và bộ nhớ đỉnh 84,09 MiB. Máy Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Thời gian đo bao gồm tạo kịch bản, giải, kiểm và tổng hợp, chưa tính khởi động Python hay đọc lại ba tệp cuối. Các con số chỉ mô tả lần đo này.
