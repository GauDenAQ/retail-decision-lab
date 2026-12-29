# B · Có nên nhân rộng hỗ trợ hộ kinh doanh?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Dừng ở kiểm thử giả lập.** Học tác động tăng thêm cho kết quả tốt hơn xếp theo doanh số. Một luật đơn giản đã lấy lại phần lớn chênh lệch đó. Khi tác động đảo dấu, cả hai đều gây bất lợi. Thử trước ở quy mô nhỏ có thể giúp dừng sớm nhưng bản thân đợt thử cũng gây thiệt hại. [Đổi tình huống trên trình duyệt](https://gaudenaq.github.io/retail-decision-lab/research/#pilot).

## 1. Đơn vị quyết định và phép tính

Mỗi thị trường có 250 chủ, hai tài khoản mỗi chủ. Chọn không hỗ trợ, hướng dẫn số 10.000 đồng hoặc buổi có người 50.000 đồng. Giới hạn 2 triệu đồng và 20 buổi. Các con số là quy ước mô phỏng. Tính chênh lệch với cùng chủ không nhận hỗ trợ trong 90 ngày rồi chia trên **toàn bộ 250 chủ**, kể cả người không đủ điều kiện hoặc không được chọn.

```
giá trị = tổng chênh lệch số dư cuối ngày cả hai tài khoản × 0,02 / 365
        + 0,0015 × chênh lệch tổng thu ngoài sau hoàn
        − chi phí gói
```

Chuyển từ tài khoản có kỳ hạn sang không kỳ hạn có thể làm tăng số dư không kỳ hạn mà không làm thay đổi tổng số dư. Mọi tài khoản có cùng hệ số định giá. Nếu không có thêm thu thanh toán, riêng gói 50.000 cần tăng bình quân khoảng 10.138.889 đồng số dư suốt 90 ngày mới bù chi phí ở mức 2%. Một khoản chuyển vào một lần không chứng minh được điều đó.

[Khóa B tại fc40188](https://github.com/GauDenAQ/retail-decision-lab/commit/fc401883fd18f51cf9c3aacdbb3f2c4c99a59cd0) gồm [giao thức](PROTOCOL.md), [dữ liệu phát triển](development.csv) và [hệ số](lock.json). Dùng 120 thị trường để học từ nhánh duy nhất đã phân ngẫu nhiên cho mỗi chủ. Dùng thêm 40 thị trường để **bộ chấm** chọn đối chứng theo kết quả đầy đủ của các lựa chọn. Đây là điểm khác với việc chỉ quan sát một nhánh ở cả 160 thị trường trong [đề cương B](../../atlas/VIETINBANK.md). Các kết quả tiềm năng không đến tay bộ phân bổ. Giữ riêng 300 thị trường xác nhận với cùng chủ và cú sốc ở cả ba hướng.

**Đính chính mô tả trong giao thức đã khóa.** Cả [P11](../../projects/P11/flows.py) và B đều định giá 90 ngày. Số 30 là thời lượng gói được lấy từ P11. Sự khác biệt nằm ở cách mô phỏng dòng tiền, đơn vị phí và ràng buộc phân bổ. Dùng nguyên mã đã khóa. Bổ sung đối chứng đơn giản trước xác nhận nên có ba phép so chính thay vì hai trong đề cương ban đầu.

## 2. Một quy tắc đơn giản thu hẹp bao nhiêu lợi thế?

Đơn vị đồng giả định trên mỗi chủ trong 90 ngày. Số dương là hơn không làm gì. Làm tròn riêng từng ô.

| Cách chọn | Kéo dài | Hết từ ngày 31 | Đảo dấu |
|---|---:|---:|---:|
| Không hỗ trợ | 0 | 0 | 0 |
| Xếp theo doanh số ngoài | 3.491 | −2.965 | −19.491 |
| Xếp theo xác suất còn hoạt động | −5.538 | −6.803 | −10.462 |
| Hai công thức của P11 | 7.452 | −1.419 | −23.452 |
| Theo doanh số, bỏ nhóm sử dụng số từ 0,75 | 23.758 | 5.418 | −39.758 |
| Học tác động tăng thêm và phân bổ tối ưu theo dự báo | 26.166 | 6.079 | −42.151 |

Khi hiệu ứng kéo dài, mô hình hơn luật đơn giản trung bình **2.408**, với cận dưới một phía 99,5% khoảng **2.255**. Hơn P11 **18.714** với cận **18.225**, hơn không hỗ trợ **26.166** với cận **25.694**. Dùng 20.000 lần lấy lại theo cặp thị trường, không coi 75.000 chủ là độc lập. Trong cả ba so sánh mô hình thắng 300/300 thị trường nhưng có nơi chỉ hơn luật đơn giản 3,59 đồng/chủ. Kết luận chỉ áp dụng cho quy luật sinh này.

| Hướng | Giá trị ở 2% | Định giá lại 1% | Định giá lại 0% | Chủ giảm số dư ngày 31–90 / 75.000 |
|---|---:|---:|---:|---:|
| Kéo dài | 26.166 | 23.753 | 21.341 | 28 |
| Hết từ ngày 31 | 6.079 | 5.127 | 4.175 | 0 |
| Đảo dấu | −42.151 | −39.738 | −37.325 | 32.678 |

Giữ nguyên lựa chọn khi định giá lại. Ở hướng kéo dài, toàn bộ mô hình nhận thêm bình quân 29.333 đồng thu ròng thanh toán, 4.825 đồng quy đổi số dư và chịu 7.992 đồng phí mỗi chủ. Tổng số dư tăng bình quân 978.455 đồng, ít hơn mức tăng 1.010.077 đồng riêng tài khoản không kỳ hạn. Các chủ chỉ đổi tiền giữa tài khoản không tạo lợi ích gộp.

**Nhóm dễ bị che khuất.** Nhóm dưới 20 đơn/ngày có 17.502 chủ. Ba giá trị bình quân tương ứng là 2.656, −547 và −8.488. Nhóm dưới 10 triệu số dư cũ có 7.805 chủ, lần lượt 9.580, 770 và −20.266. Các nhóm giao nhau. Khi hỗ trợ hết tác động, chỉ báo toàn mẫu vẫn dương nhưng nhóm ít đơn đã âm.

**Giới hạn do thông tin.** Tác động đảo dấu đối xứng là giả định kiểm sức chịu đựng. Dữ liệu ban đầu giống hệt nhau. Trong từng cặp chủ và hành động có phí, tổng giá trị tăng thêm ở hai dấu âm trên cả mẫu đã kiểm. Vì vậy không thể dùng cùng lựa chọn ban đầu mà vừa thắng ở hướng kéo dài vừa không âm ở hướng đảo dấu. Một phép pha hai hướng chỉ để thử độ nhạy cho thấy tỷ trọng đảo dấu hòa vốn khoảng 38,30%. Ngưỡng tối đa để giữ tỷ lệ giảm số dư bình quân ở 2% chỉ là (1.500 − 28) / (32.678 − 28) ≈ **4,51%**. Không gán các xác suất này cho thực tế. Tiêu chí gốc vẫn xét riêng từng hướng.

## 3. Có cứu được bằng cách thử trước?

Khóa [giao thức B2](PILOT_PROTOCOL.md) ở [b2b4d81](https://github.com/GauDenAQ/retail-decision-lab/commit/b2b4d81fb5eb0b257e16794a6352388ef7f4d0af) sau khi thấy thất bại trên. Dùng 256 cụm mới, mỗi cụm có năm thị trường. Tại nơi đầu, ghép hai chủ nhận cùng loại gói dự kiến có giá trị lịch sử gần nhau, rút thăm một người mỗi cặp. Có 15.320 người nhận thử. Tám chủ lẻ cuối nhóm bị bỏ. Tín hiệu chỉ đại diện nhóm đã ghép. Chờ tới hết ngày 93 để bảo đảm có đủ dữ kiện 90 ngày. Cách thận trọng mở rộng nếu hiệu trung bình sau hiệu chỉnh lịch sử lớn hơn hai sai số chuẩn mẫu. Đây là quy tắc thử. Chỉ nhãn được phân quyết định tín hiệu, không dùng ẩn số từ nơi tiếp theo.

| Hướng đầu → sau | Mở / 256 | Áp dụng ngay | Cách thận trọng | Chủ giảm số dư, gộp 5 nơi |
|---|---:|---:|---:|---:|
| Kéo dài → kéo dài | 253 | 26.301 | 23.449 | 0,035% |
| Hết ngày 31 → hết ngày 31 | 69 | 6.130 | 1.952 | 0% |
| Đảo dấu → đảo dấu | 0 | −42.274 | −4.213 | 4,348% |
| Kéo dài → đảo dấu | 253 | −28.634 | −30.846 | 34,397% |
| Đảo dấu → kéo dài | 0 | 12.661 | −4.213 | 4,348% |

Khi tác động xấu ở cả hai giai đoạn, dù dừng toàn bộ, đợt thử đã có **13.913 trong 64.000 chủ** giảm số dư. Con số này đã vượt mức 6.400 cho cả 320.000 chủ. Đợt đầu tốt rồi đảo dấu lại cho tín hiệu giống hệt trường hợp kéo dài. Việc thận trọng bỏ lỡ lợi ích ở nơi đầu và vẫn mở tới 253 cụm sau đó.

**Cận dừng.** Với đợt thử cố định, ở từng thị trường sau chỉ được dừng hoặc áp dụng trọn quy tắc đã học. Trong hướng luôn đảo dấu, ngay thị trường khả quan nhất trong 1.024 nơi cũng âm 8.209.451,59 đồng, hạt 2950702. Kể cả người biết trước mọi kết quả chỉ có thể dừng hết, đạt tối đa −4.212,67 đồng/chủ khi tính cả đợt thử. Không còn lý do chỉnh ngưỡng mở trong phạm vi này. Cận không loại trừ thay đổi chính đợt thử, loại gói, quy tắc xử lý hay thông tin về bối cảnh.

## 4. Tái tạo và kiểm sổ

[Phân bổ từng chủ](evidence/plans.csv) · [16.200 dòng theo nhóm](evidence/panels.csv) · [Kết quả B](evidence/summary.json) · [7.680 dòng thử trước](followup/batches.csv) · [Kết quả B2](followup/summary.json)

Chạy từ thư mục gốc trong môi trường đã khóa. Các lệnh tạo dữ liệu yêu cầu thư mục mới.

~~~sh
python -m improvements.uplift example --seed 2901000 --mode expire --out .cache/owner-example
python -m pytest -q improvements/uplift/check.py improvements/uplift/check_pilot.py
python -m improvements.uplift develop --out .cache/owner-dev
python -m improvements.uplift confirm --out .cache/owner-confirm
python -m improvements.uplift.audit --results improvements/uplift/evidence
python -m improvements.uplift.pilot verify
python -m improvements.uplift.audit_pilot
~~~

Ở mẫu minh họa, mở `choices.csv` để tra lựa chọn, `ledger.csv` để xem dòng tiền hai tài khoản và `value.csv` để so tổng. Nhánh −1 là lịch sử. Cột other âm là tiền ngoài vào, có thể xảy ra khi bù số dư ở ngày 31. Mốc seen gắn với ảnh chụp số dư và dòng tổng hợp. Một ảnh đã sẵn sàng có thể phản ánh ảnh hưởng ròng của bút toán trước đó báo trễ. Số ngày hoạt động không thay đổi theo can thiệp, nên phép xếp theo xác suất còn hoạt động không đo tác động giữ chân.

[Bộ kiểm B](audit.py) tính lại từng tài khoản và P11. [Bộ kiểm B2](audit_pilot.py) tính theo đơn vị 1/146.000 đồng và chốt quyết định trước khi đọc kết quả của bốn nơi sau. Trong chương trình chính, tín hiệu cùng ngưỡng 0 đã xác định quyết định trước khi chấm, cờ mở được ghi vào bảng sau đó. Kết quả kiểm lại trùng tới mức làm tròn. Mọi kiểm tra là nội bộ trên dữ liệu giả lập.
