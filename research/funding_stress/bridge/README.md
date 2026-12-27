# Nếu phải trả phụ phí cho nguồn bù ngắn hạn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận có điều kiện.** Giữ nguyên cả bốn lịch đã chốt ở cơ sở. Khi cả hai được chọn ba mức thưởng, lợi thế trung bình của lịch theo ngày biến mất tại phụ phí **237,14 điểm cơ bản năm** trên phần vốn còn thiếu sau đệm. Giá trị này phát sinh từ cân bằng số học của mẫu giả lập. Không có báo giá, tư vấn huy động hay tham số thị trường trong phép tính.

Đây là [phân tích hậu nghiệm](SCOPE.md) trên 30 hạt phát triển. Chỉ xét phụ phí nằm ngoài phần giá mà mô hình đã hạch toán. Nếu biên đã bao gồm mọi chi phí bù đắp, dùng mức 0. Không cộng phí lần hai.

## Kiểm đơn vị trước khi so

Gọi Uₜ là số gốc còn thiếu cuối ngày sau khi bù tiền các kỳ và trừ đệm 2% P. Đỉnh thiếu là max Uₜ, đơn vị nghìn đồng. Tích lũy S = Σₜ Uₜ có đơn vị nghìn đồng × ngày. Hai lịch có cùng đỉnh 100 và ba ngày thiếu có thể cần 100 + 5 + 5 = 110 hoặc 100 + 100 + 100 = 300 vốn-ngày. Lấy đỉnh nhân số ngày cho cùng đáp số 300 ở cả hai trường hợp và đánh giá sai lịch đầu.

Giả sử nguồn bù đủ lớn để thay đổi số dư từng ngày và chỉ tính phụ phí b điểm cơ bản năm trên phần sử dụng. So với không mời, điểm tăng thêm của lịch i là

```text
Vᵢ(b) = Vᵢ(0) + b × (S_giữ nguyên − Sᵢ) / 3.650.000.
```

Mỗi ngày được tính một lần. Đây là chi phí trên **số dư sử dụng**, không cộng lại toàn bộ khoản rút vào ngày vay tiếp theo. So hai lịch thì cùng một mốc giữ nguyên triệt tiêu. Tính hiệu trung bình ghép cặp, ký hiệu Δ là theo ngày trừ gộp.

| Miền lựa chọn | S gộp, tỷ đồng × ngày | S theo ngày, tỷ đồng × ngày | ΔV(0), nghìn đồng | Thay đổi bình quân mỗi điểm cơ bản, nghìn đồng |
|---|---:|---:|---:|---:|
| Chỉ thưởng 20 | 126,201 | 132,696 | 2.416,15 | −1,7797 |
| Thưởng 10, 20 hoặc 30 | 109,445 | 151,304 | 2.719,65 | −11,4683 |

Ở miền đủ ba mức, chênh vốn-ngày sau đệm là +41.859.348,55 nghìn đồng × ngày. Có 26/30 danh mục tăng. Đường chênh lệch trung bình theo nghìn đồng là

```text
ΔV(b) ≈ 2.719,64774 − 11,468315 × b.
```

Lấy 2.719,64774 chia 11,468315 được xấp xỉ 237,14. Phải dùng tỷ số của hai bình quân khi hỏi về hiệu bình quân. Bình quân các tỷ số riêng lẻ sẽ trả lời câu hỏi khác và có thể không xác định tại danh mục không đổi vốn-ngày.

## Độ nhạy

Chỉ thay phụ phí trên các lịch đã có, không chọn lại đề xuất sau khi biết phí. Đơn vị điểm trong bảng là nghìn đồng. Khoảng t 95% theo 30 danh mục chỉ để mô tả.

| Phụ phí giả lập, điểm cơ bản năm | Hiệu ở mức 20 | Hiệu khi mở ba mức | Khoảng t của hiệu ba mức | Ba mức thắng / hòa / thua |
|---|---:|---:|---:|---:|
| 0 | +2.416,15 | +2.719,65 | [1.783,10 đến 3.656,19] | 26 / 0 / 4 |
| 25 | +2.371,66 | +2.432,94 | [1.527,50 đến 3.338,38] | 26 / 0 / 4 |
| 100 | +2.238,18 | +1.572,82 | [700,56 đến 2.445,07] | 25 / 0 / 5 |
| 250 | +1.971,23 | −147,43 | [−1.220,26 đến 925,40] | 14 / 0 / 16 |
| 500 | +1.526,32 | −3.014,51 | [−4.832,95 đến −1.196,07] | 9 / 0 / 21 |

Tại 250 điểm, hiệu bình quân âm nhưng khoảng chứa 0. Bỏ lần lượt từng danh mục, ngưỡng đổi dấu của lưới ba mức nằm trong 219,75–254,04. Đây là khoảng kiểm độ nhạy khi bỏ một quan sát. Không gán xác suất bao phủ 95% cho khoảng này.

Chỉ thưởng 20 thì đỉnh bình quân giảm 96,73 triệu đồng nhưng S bình quân **tăng** 6,50 tỷ đồng × ngày. Khoảng t cho hiệu S là [−4,82 đến 17,81] tỷ đồng × ngày. Đường thẳng có nghiệm 1.357,64 điểm, nằm ngoài dải đã lập bảng và dao động 975,31–2.293,86 khi bỏ một quan sát. Không nên coi giá trị ngoại suy này là ngưỡng đáng tin.

## Tự kiểm

Từ gốc dự án với biến `$py` và cấu hình một luồng như [hướng dẫn](../README.md), chạy

```powershell
& $py -B -m research.funding_stress.bridge.cost check
& $py -B -m pytest -p no:cacheprovider -q research/funding_stress/bridge
```

[cost.py](cost.py) đọc lịch đã chọn, kiểm dấu vân tay và dựng kết quả theo từng hạt bằng hai cách. Cách thứ nhất dùng các sự kiện cộng và trừ gốc, so ngưỡng sau biến đổi phân phối chuẩn. Cách thứ hai dùng ma trận khách × ngày và so trực tiếp biến chuẩn với phân vị. Mỗi lịch phải khớp đỉnh, số ngày và tỷ lệ vượt đệm đã lưu. Tệp [development.json](development.json) có số theo hạt, đường nhạy cảm và khoảng mô tả. [test_cost.py](test_cost.py) gồm ví dụ phân biệt tỷ số của bình quân và bình quân tỷ số, ca hệ số góc bằng 0 và sổ giả mạo.

Mô hình vẫn giả định nguồn bù luôn có sẵn với phụ phí tuyến tính, không trần, không tài sản bảo đảm hay giới hạn theo giờ. Khi nguồn bù hữu hạn, phải mô hình hóa dòng rút và trả cùng điều kiện khả thi trước khi định giá. Kết quả trên chỉ so lại các lịch cố định ở kịch bản cơ sở.

