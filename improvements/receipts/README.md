# Khi nào cần để trống một cặp đối soát?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Quyết định nghiên cứu.** Dùng cách ghép bắt buộc cho lần kiểm chứng giả lập tiếp theo khi biết chắc phạm vi khoản thu. Giữ chế độ chỉ dùng tham chiếu khi thiếu xác minh. Loại cách ghép theo giờ gần nhất. Chưa có lý do để dùng bộ ước lượng rủi ro phức tạp hơn cho bài này.

[Thử ghép và thay mức phí](https://gaudenaq.github.io/retail-decision-lab/settlement/) · [Giao thức](PROTOCOL.md) · [Nhật ký theo tuần](evidence/weeks.csv) · [Số liệu đầy đủ](evidence/summary.json) · [Kiểm xác suất sau chọn](evidence/calibration.csv)

## Tại sao cặp cuối là chắc chắn?

Ba đơn A, B, C cùng giá lần lượt xuất hiện lúc 10h09, 10h11 và 10h14. Ba khoản thu đến lúc 10h12, 10h12 và 10h22. Mỗi đơn nhận đúng một khoản trong 15 phút. Hai khoản đầu đều có thể thuộc A hoặc B, nên chưa thể chỉ ra khoản đầu thuộc đơn nào. Chúng đã dùng hết A và B. Vì vậy khoản cuối phải thuộc C dù có đến ba đơn cùng thỏa khoảng giờ của nó. Cách chỉ chọn khi có một khả năng riêng lẻ bỏ qua cả ba cặp.

## 1.800 tuần mới, 2.520.000 đơn

Số phút công trên 1.000 đơn, **càng nhỏ càng tốt**. Mỗi chế độ có 600 tuần độc lập. Mỗi gợi ý tốn 0,25 phút kiểm, mỗi lỗi tốn thêm 20 phút sửa. Tính cả công xử lý thủ công và hoàn trả. Lấy mẫu lại theo tuần, dùng cùng dữ liệu cho cả năm cách.

| Cách xử lý | Bình thường | Đông khách | Kênh chậm |
|---|---:|---:|---:|
| Chỉ khớp tham chiếu, đối chứng đã khóa | 480,36 | 813,91 | 479,93 |
| Gần nhất ở cả hai phía | 398,25 | 428,44 | 398,43 |
| Ghép theo chi phí ước lượng | 397,79 | 406,79 | 397,52 |
| Duy nhất ở cả hai phía | 397,82 | 408,11 | 397,56 |
| Bắt buộc trong mọi cách ghép | **397,68** | **403,34** | **397,38** |
| Mức giảm so với đối chứng | 17,21% | 50,44% | 17,20% |
| Cận dưới một phía 99,5% | 17,04% | 50,28% | 17,00% |

**Điểm cần thận trọng.** Chênh lệch với luật duy nhất ở hai phía chỉ còn 0,14, 4,78 và 0,19 phút trên 1.000 đơn, tương ứng khoảng 0,03%, 1,17% và 0,05%. Quy tắc đơn giản giải quyết phần lớn khối lượng. Mức giảm 50,44% không thể dùng làm ước lượng giá trị của việc nâng cấp một hệ thống đã có luật này. Khoảng cận chỉ dành cho so sánh chính.

**Sai sót và chờ.** Luật gần nhất sai lần lượt 25, 1.097 và 45 cặp, rơi vào 24, 496 và 43 tuần. Tăng phí chữa sai từ 5 lên 60 phút làm luật này càng tốn công. Các cách còn lại không ghi nhận gợi ý sai, không đổi công khi thay phí. Trong mỗi chế độ, 0/600 tuần sai vẫn cho cận trên một phía 99,5% xấp xỉ 0,879% về xác suất một tuần có sai trong mô hình. Không có việc trễ hơn 24 giờ. Khi đông, thời gian tối đa từ phát sinh đến hoàn tất giảm từ 1.094 xuống 122,25 phút, công tồn bình quân cuối ngày 7 từ 0,144 phút về 0. Không có đơn nào bị loại khỏi mẫu để hạ công.

**Mô hình chi phí không thắng.** Khi đông khách, trong 199.632 đơn mất mã, bộ ước lượng gợi ý 195.417. Dải dưới 1% có 194.782 gợi ý với tổng số lỗi dự báo 168,35. Dải từ 6% có 635 gợi ý với dự báo 42,72. Không có lỗi quan sát trong cả hai dải. Sai lệch này cho thấy không nên đọc điểm rủi ro đã làm trơn như một xác suất đã được kiểm chứng sau chọn. Dải giữa không có dữ liệu. Ghép bắt buộc đưa ra thêm 1.657 gợi ý ở cùng chế độ, không cần học tham số.

## Thử phá giả định trả đủ

Đây là phép thử cơ chế bổ sung, tách khỏi kết quả theo tuần. Sinh 30.000 nhóm, mỗi nhóm 2–18 đơn cùng giá. Mỗi đơn trả độc lập với xác suất 80%. So luật chỉ nhận nhóm cân bằng với ba cách cho phép còn đơn nợ. Bảng ghi số cặp được gợi ý, tất cả đúng trong bộ thử. Điều kiện bắt buộc là mọi khoản thu đều thuộc nhóm và mỗi đơn nhận tối đa một khoản.

| Khoảng sinh đơn | Khoản thu | Chỉ nhóm cân bằng | Một lượt tìm đơn duy nhất | Lặp đến khi dừng | Hai lượt theo thời gian |
|---|---:|---:|---:|---:|---:|
| 15 phút | 80.004 | 974 | 1.773 | 2.066 | 2.155 |
| 45 phút | 80.037 | 2.906 | 5.871 | 7.060 | 7.901 |
| 180 phút | 80.549 | 6.795 | 31.364 | 36.726 | 38.420 |

**Cách tính.** Trong [unpaid.py](unpaid.py), đi xuôi chọn đơn sớm nhất còn hợp lệ cho từng khoản, đi ngược chọn đơn muộn nhất. Đổi hai cặp chéo về thứ tự thời gian luôn giữ được tính hợp lệ do các đơn có cùng thời hạn. Bằng quy nạp, ở mỗi vị trí, chỉ số đơn của một ghép có thứ tự bất kỳ nằm giữa hai dãy tham lam. Nếu hai chỉ số khác nhau, đã có hai cách ghép. Nếu trùng, vẫn phải kiểm ghép chéo. Muốn đổi qua vết cắt bên trái, khoản trước phải nhận được đơn cố định và đơn liền trước muộn nhất phải nhận được khoản hiện tại. Đây là điều kiện đủ vì có thể đổi hai cặp trong dãy đi ngược. Tương tự bên phải với dãy đi xuôi. Nếu một ghép khác làm thay đổi vị trí cố định, nó phải có cặp chéo qua ít nhất một trong hai vết cắt đó. Với các đơn đã chọn trong ghép ấy, lập luận đổi hai vị trí kề nhau trong [chứng minh gốc](PROTOCOL.md) cho điều kiện cần. Sau khi sắp xếp, chi phí tỷ lệ với tổng độ dài hai dãy.

**Giới hạn thông tin.** Một đơn và một khoản cùng số tiền có thể là một giao dịch, hoặc một đơn chưa trả và một khoản ngoài sổ. Hai thế giới này cho cùng đầu vào. Bất kỳ thuật toán nào quyết định chỉ từ dữ liệu này đều có thể sai ở một thế giới. Mặc định tắt ghép suy diễn cho đến khi có căn cứ về phạm vi. Số dòng cân nhau không phải căn cứ. Khi dòng tiền có thể tách hoặc gộp không có dấu hiệu quan sát được, cần một mô hình khác. [Kết quả và phản ví dụ](unpaid.json)

## Kiểm lại trên máy

Chạy trong thư mục gốc với các phiên bản ở [requirements.lock](../../requirements.lock). Chọn thư mục đầu ra chưa có. Ba tệp mẫu gồm tuần đầu của từng chế độ, đã nén để có thể kiểm bằng Python chuẩn.

~~~sh
python improvements/receipts/replay.py improvements/receipts/evidence/samples improvements/receipts/evidence/weeks.csv --samples
python -m pytest -q improvements/receipts/check.py
python -m improvements.receipts.unpaid
python -m improvements.receipts.site --out .cache/Settlement.html
python -m improvements.receipts develop --out .cache/dev-A
python -m improvements.receipts confirm --out .cache/run-A --workers 2
python improvements/receipts/replay.py .cache/run-A/traces improvements/receipts/evidence/weeks.csv
~~~

[Khóa trước khi chấm](https://github.com/GauDenAQ/retail-decision-lab/commit/5e070cb329749cc06d7a4d96350a4efe13bd707b). Lần chạy song song ban đầu trên Windows dừng trước tuần đầu tiên. [Đổi điểm khởi chạy](https://github.com/GauDenAQ/retail-decision-lab/commit/a7977c62c2297cfaf748d0d38d0de0214e39bb54) giữ nguyên từng byte của bộ chạy. Lần sau đủ 1.800 tuần. [Bộ kiểm riêng](replay.py) đọc lại tất cả nhật ký, so mã, thời gian, thứ tự ưu tiên, công từng ngày, tổng tiền, lỗi và điểm với 9.000 dòng CSV. SHA-256 tính trên JSON chưa nén. Tệp đầy đủ được sinh lại bằng lệnh trên. Đây là kiểm tra độc lập về cách tính trong cùng dự án, chưa phải thẩm định bên ngoài.

Trong nhật ký, events theo thứ tự mã, loại, cửa hàng, đồng tiền, số tiền, phút phát sinh, phút nhận, kênh và tham chiếu. labels chỉ dành cho chấm. decisions ghi mã việc, mã khoản hoặc 0, lý do, xác suất sai phần triệu hoặc −1 khi không áp dụng, phút gợi ý và cờ trùng giá trong nhóm. clocks chứa mã việc, lúc bắt đầu và lúc xong tính bằng bước 15 giây. Số 20 thay cả lịch ở mức phí khác khi lịch trùng hoàn toàn. Các cột ticks, backlog và max_wait trong CSV dùng cùng bước 15 giây.
