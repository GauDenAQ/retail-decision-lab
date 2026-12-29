# P08 · Chuyển 8% vốn có đáng đổi lấy rủi ro cao hơn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Dừng tinh chỉnh tỷ trọng trong trường hợp chính.** Quy tắc mới vượt cả 14 đối chứng theo điểm trung bình khi hệ số cú sốc chung tăng từ 0,38 lên 0,60. Mức hơn đối chứng mạnh nhất chỉ là **0,073 điểm**, khoảng đồng thời 95% từ **0,026 đến 0,121**. Ngay cả đầu trên cũng thấp hơn ngưỡng thực hành giả định 0,25 điểm đã đăng ký. Khi lỗ kỳ hạn dài tăng thêm 20%, quy tắc thua chia đều cả 512 lượt. Không khuyến nghị áp dụng vào danh mục thật.

## Chuyển thế nào và so với ai?

Trong 24 ô chia đều, quy tắc **fill** rút 4,167% tổng vốn từ dòng 0, kỳ ngắn, vùng 3 và 3,833% từ dòng 0, kỳ ngắn, vùng 2. Cả hai phần chuyển sang dòng 2 kỳ dài. Tăng vùng 0 tới trần 10% của một ô rồi đưa phần còn lại vào vùng 1. Đối chứng mạnh nhất **paired** giữ nguyên hai khoản rút, chuyển lần lượt từng khoản nguyên vẹn sang hai vùng đích. Hai cách khác nhau ở cách chia 8% vốn tại nơi nhận. Việc chọn nhóm phụ thuộc thứ tự giả lập trong P08.

[Thiết kế](PROTOCOL.md) và [dải hạt](design.json) đã khóa tại [4e1934e](https://github.com/GauDenAQ/retail-decision-lab/commit/4e1934eb15f8fa68ddb40a3ec1ebfbe5323cee0b) sau khi thăm dò [64 lịch sử](development/summary.json). Xác nhận trên [512 lịch sử độc lập](confirmation/summary.json), 800 hàng mỗi lịch sử. Mỗi phương án được lập trước khi sinh 1.200 hàng chấm chung mỗi tình huống. Không có lượt bị loại. Chỉ hạt 289000129 phải co bước fill xuống 1,232% vì trần lỗ lịch sử. Các chỉ tiêu tiền và điểm theo triệu đồng hoặc triệu đồng quy đổi mỗi năm.

| Phương án ở 0,60 | Phí | Lợi nhuận sau phí | CVaR 95% | Điểm | Lượt vượt 11,5% |
|---|---:|---:|---:|---:|---:|
| Chia đều | 0 | 429,56 | 500,97 | 204,12 | 30 |
| Tối đa lợi nhuận | 10,39 | 466,60 | 597,44 | 197,75 | 161 |
| LP có phạt gốc | 6,56 | 451,82 | 553,59 | 202,70 | 81 |
| Chỉ đi 10% bước LP gốc | 0,66 | 431,79 | 506,03 | 204,07 | 36 |
| Chỉ đổi kỳ hạn | 3,04 | 432,12 | 509,30 | 202,94 | 38 |
| Làm trơn theo nhóm | 3,71 | 449,69 | 542,32 | 205,65 | 64 |
| Chia theo hai khoản rút (paired) | 3,03 | 447,64 | 537,20 | 205,90 | 57 |
| Tăng ô nhận đầu tiên tới trần (fill) | 3,03 | 447,59 | 536,92 | 205,97 | 57 |

Mỗi hàng có 614.400 kịch bản chấm. Cột vượt trần đếm từng kịch bản. Chẳng hạn ở 0,60, fill vượt 57 lần trong 55/512 lịch sử. Ở 0,90, có 438 lần vượt trong 295/512 lịch sử. Cùng một lịch sử có thể có nhiều lần vượt. Khoảng t hai phía dùng 512 hiệu theo hạt, điều chỉnh Bonferroni cho 14 đối chứng ở 0,60. Trong [bảng đầy đủ](confirmation/summary.json), đọc trường `groups.change.<đối chứng>.fill_minus_method` cho các khoảng này. Các khoảng còn lại chỉ mô tả.

- So với chia đều, fill hơn **1,852** điểm [1,666 đến 2,038], thắng 459/512 lượt. Lợi nhuận tăng 18,028 nhưng CVaR tăng 35,947. Hạt kém nhất 289000283 thua 2,386 điểm. Cả CVaR và số lần vượt trần đều tăng, nên điều kiện giữ rủi ro thất bại.
- So với paired, fill thắng 296/512 lượt, giảm lợi nhuận 0,052 và giảm CVaR 0,278. Lợi thế nhỏ đến từ giảm điểm phạt. Hạt kém nhất 289000109 thua 0,811 điểm.
- So với LP gốc, fill hơn **3,270** điểm [3,010 đến 3,529], thắng 498/512 lượt.

## Vì phí hay vì ước lượng?

**Cả hai đều quan trọng.** Giữ nguyên tỷ trọng của LP gốc, khoảng cách điểm với chia đều thay đổi như sau.

| Thành phần | Thay đổi | Lũy kế |
|---|---:|---:|
| Lợi thế sau phí trong 800 hàng huấn luyện | +5,690 | +5,690 |
| Chấm lại độc lập ở 0,38, phần tổn thất trung bình | −0,881 | +4,809 |
| Chấm lại độc lập ở 0,38, phần phạt CVaR | −5,313 | −0,504 |
| Đổi hệ số cú sốc chung sang 0,60 | −0,914 | −1,418 |

Ngay khi phân phối giữ nguyên, lợi thế trong mẫu đã mất. Phần lớn chênh lệch xuất hiện ở điểm phạt đuôi, vốn chỉ dựa trên 40 hàng xấu nhất khi lập danh mục. Bảng tách các thành phần điểm, không đo riêng tác động nhân quả của từng sai số ước lượng.

Ở 0,60, nếu miễn phí khi chấm và giữ nguyên tỷ trọng, LP gốc hơn chia đều 5,139 điểm. Khoản phí bình quân 6,557 kéo chênh lệch xuống −1,418. Phí hòa vốn của LP gốc là **0,298%** trên phần chuyển, thấp hơn mức giả định 0,38%. Nếu giải lại với phí bằng 0, lượng chuyển tăng từ 17,26% lên 47,31%. Cách này hơn 5,907 điểm khi miễn phí và thua 12,070 điểm khi chấm lại với phí 0,38%.

## Khi quan hệ thay đổi

| Tình huống | Điểm fill trừ chia đều | Thắng / 512 | Vượt trần fill / chia đều | Phí hòa vốn fill |
|---|---:|---:|---:|---:|
| 0,38 | +2,674 | 492 | 6 / 2 | 0,715% |
| 0,60 | +1,852 | 459 | 57 / 30 | 0,612% |
| 0,90 | +0,612 | 371 | 438 / 278 | 0,457% |
| 0,60 và tổn thất kỳ dài tăng 20% | −7,756 | 0 | 182 / 88 | Không có mức phí không âm |

Ở 0,90, quy tắc **middle** chỉ chuyển tới khi ô đầu đầy, thay nguồn rút thứ hai bằng dòng 1 vùng 3. Điểm tăng 0,669 so với chia đều, nhỉnh hơn fill. Trong cú sốc kỳ dài, ngay cả khi miễn phí, fill vẫn thua chia đều 4,721 điểm. Đây là phản ví dụ ngoài họ sinh ban đầu, không ước lượng xác suất xảy ra cú sốc.

## Còn bao nhiêu điểm có thể cải thiện?

[Kiểm tra tách biệt](diagnostic/summary.json) dùng 4.096 khối mới mỗi mức. Để chặn trên lợi ích của mọi tỷ trọng cố định khác, lấy đúng 60 hàng xấu nhất của fill mỗi khối. Một danh mục khác có thể có 60 hàng tệ hơn, nên dùng 60 hàng đã chọn chỉ có thể đánh giá thấp rủi ro của nó. Từ đó có bài toán tuyến tính cho cận trên như [công thức đã khóa](PROTOCOL.md).

| Hệ số chung | Cận trên cho bảng hữu hạn | Cận trên xấp xỉ có tính bất định |
|---|---:|---:|
| 0,38 | 0,273 | 0,485 |
| 0,60 | 0,000 | 0,190 |
| 0,90 | 0,102 | 0,233 |

Ở 0,60, cận hữu hạn bằng 0 trong sai số số học. Có thể kiểm trực tiếp, không cần tin vào trạng thái bộ giải. Gọi g là hệ số trung bình đã trừ hằng số chung, đánh số ô từ 0. Lấy u = g₂ + 0,0019 và v = g₂₁ − 0,0019 − u ≈ 0,001273 dương. Trừ u khỏi mọi hệ số và trừ thêm v ở các ô dài. Vì tổng vốn cố định và fill đã dùng hết hạn mức dài, chênh lệch tính bằng các hệ số mới là cận trên cho chênh lệch ban đầu. Hai ô 2 và 21 đúng bằng −0,0019 và +0,0019. Ô 3 dưới −0,0019 đã rút hết, ô 20 trên +0,0019 đã đầy. Hai mươi ô còn lại có trị tuyệt đối tối đa 0,001715, dưới hệ số phạt độ lệch 0,0019. Thay đổi bất kỳ ô nào cũng không tăng cận sau phí. [Kiểm chứng số](check.py) còn giải lại theo biến mua và bán riêng.

**Giới hạn của điểm dừng.** Cận so với fill đủ 8% trước khi co, cho một danh mục cố định dùng chung trên bảng chấm, đã bỏ trần lỗ lịch sử để mở rộng tập so sánh. Nó không bảo đảm từng lượt, danh mục đã co hoặc phân phối khác. Cột xấp xỉ dùng 75 khoảng t Bonferroni, không phải chứng minh chính xác cho tổng thể. Ở 0,38, cận còn cao hơn ngưỡng 0,25 nên chưa thể suy rộng kết luận dừng.

## Kiểm tra và tái lập

[Khóa nguồn](lock.json) · [Tỷ trọng đã lưu](confirmation/decisions.json.gz) · [30.720 điểm](confirmation/scores.csv.gz) · [Thời gian xác nhận](confirmation/runtime.json). Bộ kiểm đọc lại mọi quyết định, tái tạo kịch bản, tính điểm từ 60 tổn thất cao nhất bằng sắp xếp và kiểm các giới hạn. Không cần giải lại để đối chiếu điểm. Đây là kiểm tra nội bộ.

Chạy từ thư mục gốc trong môi trường của dự án. Lệnh tạo lại yêu cầu thư mục đích mới.

~~~sh
python -m pytest -q improvements/allocation/check.py
python -m improvements.allocation.check improvements/allocation/development
python -m improvements.allocation.check improvements/allocation/confirmation
python -m improvements.allocation.check improvements/allocation/diagnostic
python -m improvements.allocation development --out .cache/allocation-dev
python -m improvements.allocation confirmation --out .cache/allocation-holdout
python -m improvements.allocation diagnostic --out .cache/allocation-bound
~~~
