# P02 · Có đáng trả phí để chờ bằng chứng mới?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Quyền chờ chỉ có giá trị dưới một số giả định.** Trên 12 hạt giữ riêng khi học, thử trước giúp tăng trung bình **2.451,34 nghìn đồng** so với quyết định ngay theo cùng phân phối. Phần tăng đến từ việc tránh mở biểu lỗ trong tình huống bất lợi. Hai tình huống còn lại đều mất lãi. Khi 15% phản hồi bị đảo nhãn mà mô hình không biết, chênh lệch chuyển thành **−5.538,58 nghìn đồng**.

Đây là nghiên cứu phát triển RDL-52. Cả 30 hạt đã xuất hiện trong [nghiên cứu danh mục P02](../../pilots/pricing/README.md). Không có xác nhận trên bộ mới. Các giả định dòng tiền, độ trễ, xác suất tình huống và hành vi đều do bộ sinh đặt ra. Kết quả chưa đủ căn cứ thay biểu phí thật.

## Hai quyền khác nhau

Trong P02, khách có thể giữ dịch vụ cũ, dùng lẻ hoặc ngừng dùng. Quyền thứ tư đang xét thuộc **bên mở gói**. Bên này được giữ nguyên hiện trạng cả năm với lãi tăng thêm bằng 0, mở ngay một biểu chung, hoặc trả tiền để chờ phản hồi rồi mới quyết định. Nếu đã trả tiền thử, từ bỏ vẫn mất phí. [Đánh giá trước đây](../../quality/menu/README.md) cho thấy điều gì xảy ra khi cho phép hoãn miễn phí, chưa có phép đo hay hao hụt vì chờ.

- Mỗi thị trường có 1.000 hồ sơ. Đơn vị mọi bảng tiền là **nghìn đồng trong 12 tháng trên cả thị trường**, đã trừ chi phí vận hành. Không có giao dịch thật hoặc doanh thu từ phép thử.
- Học từ hạt 4601–4618, chấm trên 4619–4630. Một hạt gồm ba tình huống cùng thông tin ban đầu. Mỗi tình huống có trọng số 1/3 theo giả định. Trung bình ba chênh lệch trong từng hạt trước khi thống kê.
- Mỗi lượt hỏi mô phỏng một lựa chọn có hoàn lại về **cùng biểu cố định**. Chỉ đếm lượt chọn gói **có trả phí sau miễn**. Bảng hành động cho mọi số đếm K được khóa trước. Chi phí giữ quyền 250, thiết kế 150, mỗi lượt 5. Thử làm chậm một tháng. Nếu mở, còn 11/12 lãi năm.
- [Giao thức chốt trước](PROTOCOL.md) và [công thức, thuật toán, bài tập](METHODS.md) nêu đủ giả định. [Phụ lục sau khi đã xem điểm](APPENDIX.md) được đánh dấu riêng.

## Kết quả ngoài mẫu học

| Quyết định | Cơ sở | Bất lợi | Đảo chiều | Trung bình đều |
|---|---:|---:|---:|---:|
| Không mở | 0 | 0 | 0 | 0 |
| Bắt buộc mở biểu tối ưu danh nghĩa P02 | 27.493,69 | −17.198,48 | 78.704,53 | 29.666,58 |
| **Quyết định ngay theo phân phối học** | **28.432,62** | **−23.312,73** | **92.416,84** | **32.512,24** |
| Thử 16 rồi chọn hoặc bỏ | 24.594,96 | −13.409,78 | 80.530,38 | 30.571,85 |
| Thử 48 rồi chọn hoặc bỏ | 23.194,85 | −5.833,60 | 81.762,76 | 33.041,34 |
| **Tự chọn có thử hay không và cỡ thử** | **24.484,47** | **−3.055,67** | **83.461,95** | **34.963,58** |
| Biết trước toàn bộ, chỉ làm cận | 29.845,15 | 0 | 92.986,31 | 40.943,82 |

Cả 12 hạt đều chọn thử 144 lượt, mức cao nhất trong lưới. Chưa biết điều gì xảy ra nếu cho phép cỡ lớn hơn. Ở tình huống bất lợi, mọi biểu bắt buộc mở đều lỗ trên 12 hạt này. Chính sách vẫn mở với xác suất 22,08%, còn lại mất phí thử dù hủy. So với không mở ngay từ đầu, nó **vẫn lỗ 3.055,67** trong tình huống đó.

| Tự chọn trừ quyết định ngay | Trung bình | Khoảng t 95% mô tả | Thắng / hòa / thua |
|---|---:|---:|---:|
| Cơ sở | −3.948,15 | [−5.075,42, −2.820,89] | 1 / 0 / 11 |
| Bất lợi | +20.257,06 | [+17.056,12, +23.458,01] | 12 / 0 / 0 |
| Đảo chiều | −8.954,89 | [−9.957,20, −7.952,58] | 0 / 0 / 12 |
| Trung bình đều | **+2.451,34** | **[+740,37, +4.162,31]** | **10 / 0 / 2** |

Trung vị +2.241,13, độ lệch chuẩn 2.692,87, thấp nhất −1.275,26 tại hạt 4625. Kiểm phụ giữ ngoài luân phiên 5 khối, mỗi khối 6 hạt, cho +2.323,85 với 23 thắng và 7 thua. Các vòng dùng chung dữ liệu học. Không cộng thêm 30 hạt vào mẫu chính. Xem [kết quả tổng hợp](summary.json) và [từng lượt chấm](scores.csv).

**Giảm xác suất mở biểu lỗ chưa đồng nghĩa giảm xác suất lỗ ròng.** Trung bình đều, xác suất mở biểu có lãi năm âm giảm từ 33,33% còn 7,36%. Xác suất lỗ sau phí lại tăng từ 33,33% lên 35,26% vì hủy vẫn mất tiền. Xác suất bỏ khi có biểu dương là 1,90%. Khoảng cách tới cận biết trước còn 5.980,24.


## Thông tin đáng bao nhiêu khi lập kế hoạch?

Bảng sau là **dự báo trước khi thử**. Giá trị thông tin hoàn hảo (EVPI) trung bình 8.370,12. Giá trị thông tin mẫu (EVSI) đo mức cải thiện kỳ vọng nhờ biết K, trước hao hụt và chi phí. Hai đại lượng dùng phân phối học, khác điểm trên các thị trường giữ ngoài.

| Lượt | EVSI | Hao hụt do chờ | Phí đã gồm giữ quyền | Lợi ích ròng dự báo | Phí giữ quyền hòa vốn so với quyết định ngay |
|---:|---:|---:|---:|---:|---:|
| 16 | 1.335,01 | 2.848,10 | 480 | −1.993,09 | −1.743,09 |
| 48 | 4.209,78 | 3.087,67 | 640 | +482,12 | 732,12 |
| 144 | 6.744,39 | 3.298,88 | 1.120 | +2.325,51 | 2.575,51 |

Mức hòa vốn âm ở 16 lượt nghĩa là bỏ toàn bộ phí giữ quyền vẫn chưa bù chi phí khác và thời gian chờ. Ở 144 lượt, phí giữ quyền hòa vốn dự báo theo từng hạt từ 1.701,41 đến 4.034,01. Đây là ngưỡng theo giả định của mô hình. [Bảng dự báo theo hạt](planning.csv) cho phép tính lại.

**Tác dụng của việc được từ bỏ.** Chấm cùng 48 lượt, cùng phí và độ trễ. Nếu bỏ qua phản hồi và giữ nguyên biểu ban đầu, lãi là 29.162,89. Nếu chỉ được giữ hoặc bỏ biểu ban đầu, lãi đạt 32.603,96, cao hơn 3.441,07. Cho phép đổi sang biểu khác nâng thêm 437,38, lên 33.041,34. Phần lớn lợi ích quan sát được ở cỡ này đến từ quyền không mở sau khi biết K.

## Khi nào kết luận đảo dấu?

| Thay một giả định | Hạt thử / 12 | Chênh lệch với quyết định ngay | Khoảng t 95% mô tả |
|---|---:|---:|---:|
| Không phí, không chờ | 12 | +6.851,67 | [+5.731,79, +7.971,54] |
| Miễn riêng phí giữ quyền | 12 | +2.701,34 | [+990,37, +4.412,31] |
| Phí giữ quyền 1.000 | 12 | +1.701,34 | [−9,63, +3.412,31] |
| Không chờ | 12 | +5.731,67 | [+4.611,79, +6.851,54] |
| Chờ hai tháng | 1 | −250,17 | [−800,80, +300,46] |
| Chi phí mỗi lượt 15 | 12 | +1.011,34 | [−699,63, +2.722,31] |
| Biết trước 15% hoặc 50% nhãn sai | 0 | 0 | Trùng đối chứng |
| Không biết 15% nhãn sai | 12 | −5.538,58 | [−5.997,50, −5.079,67] |
| Không biết 50% nhãn sai | 12 | −6.058,90 | [−6.482,95, −5.634,84] |
| Đảo hai thị trường đối nghịch sau thử | 12 | −27.538,57 | [−30.752,90, −24.324,24] |

Khi biết phép đo kém, mô hình chọn quyết định ngay trên cả 12 hạt. Khi không biết, chính sách vẫn đọc số dương tăng do ghi sai thành tín hiệu nhu cầu. Với xác suất mua có trả phí chỉ khoảng 2,72% ở tình huống bất lợi, nhãn đảo ngẫu nhiên 15% làm tỷ lệ dương ghi nhận lên khoảng 16,90%. Đối chiếu [từng tình huống](sensitivity.csv).

## Kiểm tra bổ sung sau lần chạy đầu

[Phân tích này](APPENDIX.md) không sửa chính sách. [Số liệu riêng](diagnostics.json) được tái tạo bằng `explain.py`.

- Giữ hai chính sách cố định. Nếu tình huống bất lợi có tỷ trọng q, phần còn lại chia đều cho hai tình huống kia, chênh lệch trung bình là −6.451,52 + 26.708,59q. Đổi dấu ở **q ≈ 24,16%**. Ở 10%, chờ mất 3.780,66. Đây là phép thay trọng số, chưa có ước lượng tần suất thị trường thật.
- Trong nhóm theo dõi giả lập có thu nhập dưới 9.000 nghìn/tháng, tỷ lệ chọn gói phải trả phí vượt 0,5% thu nhập giảm từ 9,18% xuống 8,79% khi lấy trung bình đều. Riêng tình huống cơ sở lại **tăng từ 8,92% lên 9,03%**. Tỷ lệ chọn gói của cả nhóm giảm từ 13,30% xuống 12,49%. Giảm phí cao có thể đi cùng giảm tiếp cận. Chưa đủ bằng chứng kết luận công bằng.
- Hạt 4625 có chênh lệch thấp nhất. Bảng bên dưới giải thích lựa chọn **tại thời điểm đã trả phí thử**, khi chỉ biết K. Xác suất lỗ trong bảng tính trước phí thử cho biểu tốt nhất nếu bắt buộc mở theo mô hình.

| K trên 144 | Lãi tăng thêm dự báo nếu mở so với hủy | Xác suất biểu lỗ | Hành động | Kết quả ròng kỳ vọng sau phí |
|---:|---:|---:|---|---:|
| 5 | −3.018,95 | 79,04% | Hủy | −1.120,00 |
| 6 | +1.249,88 | 62,83% | Biểu 962 | +129,88 |
| 7 | +6.325,75 | 43,82% | Biểu 962 | +5.205,75 |

Mô hình tối đa hóa kỳ vọng nên vẫn mở ở K = 6 dù xác suất lỗ vượt một nửa. Trong đường thử riêng ở tình huống bất lợi, K = 7 thật sự xuất hiện. Biểu này có **lãi kỳ vọng theo thị trường ẩn −4.242,71**, ngược với dự báo dương. Một số đếm đơn lẻ không chứng minh hiệu quả kinh doanh.

## Tái lập từ thư mục gốc

Dùng môi trường `.venv` của dự án. Các lệnh chỉ dùng dữ liệu phát triển và một luồng tính toán.

```powershell
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$py = '.venv/Scripts/python.exe'
& $py -B -m pytest -q -p no:cacheprovider research/menu_option
& $py -B -m research.menu_option.experiment --check
& $py -B -m research.menu_option.explain --check
& $py -B -m research.menu_option.explain --seed 4625 --count 7
```

`--check` tính lại và so tệp. Dùng `--write` thay cho `--check` nếu muốn tạo lại bảng chính rồi đến bảng bổ sung. Lệnh giải thích chỉ nhận hạt 4619–4630 và số đếm hợp lệ. Không đọc tệp kết quả hoặc nhãn tương lai của hạt đang giải thích. [Bàn giao và giới hạn kiểm thử](HANDOFF.md) ghi môi trường cùng phạm vi kiểm.
