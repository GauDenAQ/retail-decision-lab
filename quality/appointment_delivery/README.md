# P07 · Đối chiếu bộ bảng giữ hẹn sau khi đổi lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận trong mô hình.** Ở 1.024 ca thiếu người, R30 tăng bình quân **12.710,41 đồng mô phỏng/ca** sau quy đổi và giảm **0,21582 hẹn bất lợi/ca** so với lịch theo hạn `reference`. Hai cận một phía cùng đạt điều kiện [đã đăng ký](../../research/appointment_trial/PROTOCOL.md). Vẫn có **155 ca tăng số hẹn bất lợi**. Đây là kiểm định trên hạt mới của cùng mô hình giả lập, chưa đủ căn cứ áp dụng cho khách hàng thật.

## Kiểm nhanh tại gốc kho

Chỉ cần thư viện chuẩn Python 3.10 trở lên. Lệnh đọc sáu tệp văn bản và danh mục nguồn cục bộ, không gọi mạng, không giải lại lịch và không cần ZIP.

```sh
python -B -S -X utf8 -m quality.appointment_delivery --check
python -B -S -X utf8 -m unittest quality.appointment_delivery.test_delivery
```

Mã 0 nghĩa là bảng khớp. Đọc `primary.promising` để xem kết luận theo giao thức. Mã 1 báo lỗi trên stderr, mã 2 báo sai cú pháp. Kiểm thử dùng bản sao trong thư mục tạm riêng, có cả trường hợp sửa số ở hai báo cáo rồi cập nhật dấu thành viên.

## Diễn giải bốn cặp

Tại phút 125, đếm những việc có lịch hẹn cũ và chưa bắt đầu. Một hẹn bất lợi nếu bị hủy hoặc được phục vụ nhưng bắt đầu **sau** giờ hẹn cộng h phút. Bắt đầu đúng ngưỡng vẫn đạt. Không dùng hạn hoàn tất công việc để đếm trễ hẹn.

Mọi hiệu đều lấy phương án đang xét trừ `reference` trên cùng ca, cùng ngưỡng h và trọng số c. Điểm U = S − cN với S là điểm thực hiện, N là số hẹn bất lợi. Đơn vị của ΔS và ΔU là đồng mô phỏng/ca, của ΔN là hẹn/ca. Với U, tăng là thắng. Với N, giảm là thắng. Giữ đủ 1.024 cặp ở mỗi dòng, kể cả ca hòa.

| Lịch | h (phút) | c (đồng/hẹn) | ΔS | ΔU | ΔN | Thắng / hòa / thua theo U |
|---|---:|---:|---:|---:|---:|---:|
| **R30** | 30 | 14.000 | +9.688,92 | **+12.710,41** | **−0,21582** | 313 / 546 / 165 |
| candidate | 30 | 14.000 | +19.711,62 | +4.071,00 | +1,11719 | 454 / 37 / 533 |
| R0 | 30 | 0 | +18.465,12 | +18.465,12 | +1,06934 | 425 / 296 / 303 |
| R60 | 60 | 14.000 | +7.973,93 | +8.425,11 | −0,03223 | 269 / 581 / 174 |

Chỉ R30 là phép kiểm chính. R chọn giữa bốn lịch theo mức tăng kỳ vọng thấp nhất dưới hai giả thuyết thời lượng, trước khi biết kết quả ca. `candidate` luôn dùng lịch theo thời lượng. R0 bỏ trọng số bổ sung khi chọn lại, R60 nới ngưỡng khi chọn lại. So sánh trực tiếp ΔU giữa ba cách định giá có thể dẫn đến chọn sai mục tiêu.

### Vì sao R30 qua hai điều kiện

- Tổng điểm S tăng 9.921.458. Trên 66.070 hẹn đang chờ, số hẹn bất lợi từ 26.442 xuống 26.221, gồm ít hơn 68 hẹn bị hủy và 153 hẹn bắt đầu trễ. Tổng ΔU = 9.921.458 + 14.000 × 221 = 13.015.458. Khoản 14.000 là trọng số giả định có thể trùng một phần chi phí trong S. Không diễn giải ΔU thành lợi nhuận.
- Độ lệch chuẩn mẫu của ΔU và ΔN lần lượt là 47.770,57511 và 1,3789734. Dùng t = 1,6463444953385555 với 1.023 bậc tự do, trừ t × s / 32 cho lợi ích và cộng t × s / 32 cho số hẹn. **Cận dưới ΔU là +10.252,69497 > 0. Cận trên ΔN là −0,144875 ≤ 0.** Hai cận t một phía 95% có ý nghĩa xấp xỉ theo ca. Không suy ra độ bao phủ đồng thời 95%.
- Tỷ lệ bất lợi gộp từ 40,0212% xuống 39,6867%. Nếu cho mỗi ca có hẹn cùng trọng số thì từ 40,1594% xuống 39,8149%. Cả hai tỷ lệ đều khác đại lượng kiểm định ΔN.
- R30 chọn `reference` 521 lần, `candidate` 443 lần và `p07` 60 lần. Trong 546 ca hòa U, có 25 ca chọn lịch khác mà điểm vẫn bằng nhau. Số 44 trong `multiple_best` là hòa **lúc dự báo**, chỉ đối chiếu được giữa hai báo cáo.

### Rủi ro cần giữ khi trình bày

Trong 155 ca có thêm hẹn bất lợi, 54 ca vẫn tăng U và 101 ca giảm U. Chẳng hạn [CSV](../../reports/appointment/trial/observations.csv) tại `index=47`, hạt 1115395148, có 70 hẹn. Số hẹn bất lợi tăng từ 25 lên 28. Điểm S tăng 50.607, nên ΔU = 50.607 − 3 × 14.000 = **+8.607**. Ngược lại, tại `index=600` số hẹn bất lợi cũng tăng 3 nhưng ΔU là **−177.870**. Đây là các ví dụ hậu kiểm. Muốn bảo vệ từng ca phải đặt thêm ràng buộc riêng và kiểm lại trên mẫu mới.

## Đường kiểm chứng và giới hạn

[check.py](check.py) dùng các mốc cục bộ sau cho [đăng ký số 32](https://github.com/GauDenAQ/retail-decision-lab/issues/32). Lệnh ngoại tuyến không xác minh độc lập nội dung hoặc thời gian đăng trên mạng.

| Dấu | SHA-256 |
|---|---|
| H · kế hoạch mới | `18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5` |
| C · danh mục mã | `8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0` |
| B · cam kết quyết định | `538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2` |
| H · danh sách bị loại | `a6db2d7df2b83af560deab0921b21e8c2178ab330326171d2da3f2cc15555a4e` |

1. Xác minh [kế hoạch mới](../../reports/appointment/trial/plan.json) và [danh sách bị loại](../../reports/appointment/incident/PLAN.json) đều có 1.024 hạt khác nhau đúng miền, giao rỗng. Không dùng dữ liệu ca nào của lô cũ. Văn bản được đưa về LF trước khi băm để tương thích với bản sao CRLF. Hai tệp kế hoạch bàn giao vốn là LF. Việc đối chiếu không chứng minh cách rút hạt.
2. Kiểm C trên danh mục và nội dung 45 tệp nguồn, kiểm [manifest](../../reports/appointment/trial/manifest.json) cùng dấu của ba thành viên văn bản. Đối chiếu H, C, B trên manifest, [summary](../../reports/appointment/trial/summary.json) và [independent](../../reports/appointment/trial/independent.json). Mã giữ thêm hai dấu LF của bản manifest và bản kiểm độc lập đã bàn giao. Đo lại thời gian rồi thay bản kiểm độc lập sẽ làm đổi dấu.
3. [paired.py](paired.py) kiểm 4.096 dòng, từng hiệu, mẫu số, hủy, trễ, phí, sự nhất quán của cùng một lịch ở các ngưỡng khác nhau và thứ tự hạt. Tính lại mọi trường thống kê theo cặp có thể suy ra từ CSV, kể cả cực trị đầu tiên, tỷ lệ, số lần chọn và số ca tăng điểm kèm tăng bất lợi. So với cả hai báo cáo. Kiểm phân vị t bằng tích phân sau đổi biến x = √ν tan θ. So dấu và bình phương bằng phân số trước khi làm tròn.
4. Một ca chạm giới hạn tại `index=528`, vùng 0, 160 nút. Bốn dòng có cờ giới hạn cùng thuộc ca đó. [Bộ kiểm ZIP](../appointment_review/README.md) ghi một vùng có mã 4 và nghiệm được giữ. Đây không phải chứng cứ tối ưu hay chẩn đoán nguyên nhân lô đã dừng.
5. Bộ bảng không chứa cam kết và sổ chi tiết từng ca. **B chỉ được so khớp**, không tái tính từ CSV. Muốn kiểm lại B, 589.824 dòng hồ sơ theo lịch, tính khả thi, tính đúng giờ và lựa chọn trước khi chấm, cần dùng bộ kiểm ZIP với ba dấu độc lập. Phần thời gian và số lần hòa dự báo chỉ có thể đối chiếu tính nhất quán và dấu bản lưu.
