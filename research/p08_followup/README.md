# P08. Tăng số kịch bản có đổi thứ hạng phân bổ vốn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tăng từ 220 lên 800 kịch bản giúp phương án phạt CVaR tăng điểm trong 18/20 lượt. Chia đều vốn vẫn đứng đầu theo điểm trung bình.** Dùng 800 kịch bản giúp thu hẹp khoảng cách với chia đều từ 5,71 xuống 1,41 triệu đồng quy đổi mỗi năm. Chưa có căn cứ chọn một cỡ mẫu tối thiểu hoặc thay thế chính sách chia đều.

Đây là thí nghiệm thăm dò sau khi xem [đánh giá đã khóa](../../reports/evaluation.json). Trong năm lượt gốc, phương án phạt CVaR thua chia đều trung bình 0,77 điểm và chỉ thắng một lượt. Hai mươi hạt mới 2401–2420 tách riêng khỏi bảng đó. [Thiết kế](PROTOCOL.md) ghi trước tiêu chí chính và cách lấy mẫu.

## Kết quả ngoài mẫu

Đơn vị tiền và điểm là triệu đồng hoặc triệu đồng quy đổi mỗi năm. Các cột tiền và điểm lấy trung bình theo hạt. Cột cuối đếm số lần tỷ lệ lỗ vượt 11,5% trong tổng cộng 24.000 kịch bản chấm cho từng dòng.

| Phương án | Cỡ lịch sử | Phí | Lợi nhuận sau phí | CVaR 95% | Điểm phạt | Điểm cuối | Lượt vượt trần |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chia đều | Cả hai | 0,00 | 428,37 | 506,55 | 227,95 | 200,43 | 3 |
| Tối ưu có phạt | 220 | 10,26 | 447,44 | 561,61 | 252,73 | 194,71 | 6 |
| Tối ưu có phạt | 800 | 6,61 | 453,28 | 565,03 | 254,26 | 199,02 | 4 |
| Tối đa lợi nhuận | 220 | 10,39 | 464,97 | 601,20 | 270,54 | 194,43 | 10 |
| Tối đa lợi nhuận | 800 | 10,39 | 465,25 | 604,35 | 271,96 | 193,29 | 10 |

Mọi phương án cùng chịu điểm phạt bằng 0,45 lần CVaR khi chấm. Lợi nhuận đã trừ lỗ trung bình và phí chuyển vốn. Điểm phạt biểu thị mức ngại rủi ro, không phát sinh thêm dòng tiền. Các cột được làm tròn riêng.

- **Cỡ mẫu.** Điểm của tối ưu có phạt tăng trung bình 4,31 khi dùng 800 kịch bản. Khoảng t ghép cặp 95% từ 2,59 đến 6,02. Lợi nhuận tăng 5,84, trong đó phí giảm 3,64. Điểm phạt tăng 1,54. CVaR của các danh mục đã chọn tăng trung bình 3,41 với khoảng từ −13,59 đến 20,42. Chưa thể kết luận lỗ đuôi giảm.
- **So với chia đều.** Tối ưu có phạt thắng 1/20 lượt ở cỡ 220 và 6/20 ở cỡ 800. Các hạt 2402, 2404, 2406, 2414 và 2415 đảo từ thua thành thắng. Không hạt nào đảo theo chiều ngược lại. Với 800 kịch bản, chênh lệch trung bình −1,41 có khoảng từ −2,77 đến −0,05, sát mốc 0.
- **So với tối đa lợi nhuận.** Tối ưu có phạt tăng từ 9/20 lên 20/20 lượt thắng. Chênh lệch trung bình tăng từ 0,28 lên 5,73. Ở cỡ 220, khoảng từ −1,61 đến 2,18 còn bao gồm 0. Thứ hạng theo trung bình ở cả hai cỡ đều là chia đều, tối ưu có phạt, tối đa lợi nhuận.

## Bao nhiêu quan sát thực sự nằm ở đuôi?

CVaR 95% trung bình hóa 5% khoản lỗ cao nhất. Với 220 kịch bản chỉ có 11 quan sát đuôi. Với 800, con số này là 40. Để đo sai số ước lượng mà không đổi danh mục, giữ 24 tỷ trọng bằng nhau. Sau khi chấm, mỗi hạt sinh thêm 10 khối gồm 1.200 hàng theo cùng phân phối huấn luyện. Tính CVaR tham chiếu từ 600 khoản lỗ cao nhất của cả 12.000 hàng gộp lại.

Sai số tuyệt đối trung bình so với tham chiếu giảm từ **33,56 xuống 14,66**. Mức giảm 18,89 có khoảng t 95% từ 7,00 đến 30,78 và cải thiện ở 16/20 hạt. Tham chiếu vẫn có sai số mô phỏng. Đo chính xác hơn rủi ro của một danh mục cố định chưa bảo đảm tìm được danh mục tốt hơn, nhất là khi tỷ trọng cú sốc chung đổi từ 0,38 trong huấn luyện sang 0,60 khi chấm.

**Phản ví dụ.** Hạt 2403 cho mức thay đổi điểm bất lợi nhất. Sai số ước lượng của chia đều giảm từ 52,83 xuống 32,62. Với danh mục tối ưu có phạt, lợi nhuận tăng 1,49 nhưng điểm phạt tăng 2,06, kéo điểm cuối từ 180,56 xuống 179,99. Hạt 2412 cũng giảm khoảng 0,005 điểm, gần như hòa về quy mô.

## Thiết kế và cách kiểm tra

Mỗi hạt tạo một lịch sử 800 hàng bằng [mô hình P08 gốc](../../projects/P08/model.py), lấy 220 hàng đầu cho mẫu nhỏ. Gọi lại bộ sinh trực tiếp với 220 hàng có thể thay đổi cách ghép các cú sốc. Việc cắt cùng ma trận giữ nguyên từng hàng chung. Sáu quyết định đều được lập và kiểm tra trước khi lấy 1.200 kịch bản ngoài mẫu từ luồng ngẫu nhiên riêng. Mỗi hạt có đúng một mã nhận diện ma trận chấm. Không dùng dữ liệu tham chiếu hoặc chấm điểm để chọn tham số.

[Bộ kiểm độc lập](../../projects/P08/audit.py) đọc lại dữ liệu và quyết định sau khi chuyển qua JSON. Cả 120 quyết định đều đạt các giới hạn khi lập phương án. Trần lỗ huấn luyện không bảo đảm trần ngoài mẫu. Ở hạt 2412, phương án tối đa lợi nhuận chạm trần trong mẫu 800. Hai thứ tự cộng cho 0,11500000000000002 và 0,11499999999999999. Bộ kiểm dùng dung sai gốc 10⁻⁸ khi xác định tính khả thi. Ngoài mẫu vẫn đếm mọi tỷ lệ lớn hơn 0,115.

[Mã thí nghiệm](run.py) tính lại phí từ phần vốn tăng thêm, CVaR bằng sắp xếp giảm dần có trọng số lẻ và đối chiếu với P08. [Kiểm thử](test_followup.py) chạy lại cả 20 hạt, đối chiếu số liệu đã lưu, kiểm tra dữ liệu mất cặp, tỷ trọng sai và điểm rủi ro bị thay đổi. Từ thư mục gốc sau khi cài môi trường theo hướng dẫn chung, chạy trong PowerShell

```powershell
.venv/Scripts/python.exe -m pytest research/p08_followup -q
$out = Join-Path "research/p08_followup" ("rerun-" + [Guid]::NewGuid().ToString("N"))
.venv/Scripts/python.exe -m research.p08_followup.run --out $out
```

[Số liệu gốc từng lượt](evidence/results.csv) gồm cỡ lịch sử, phương án, điểm trong mẫu, kết quả ngoài mẫu, mã ma trận chấm và CVaR tham chiếu cho chia đều. [Bảng tổng hợp](evidence/summary.json) lưu cài đặt, phiên bản mã P08, trung bình, khoảng t, hạt đảo chiều và hạt bất lợi nhất. Trong `changes`, số `wins` chỉ đếm chênh lệch dương. Với phí hoặc lỗ, chênh lệch dương là bất lợi. Chỉ tiêu `error_reduction` lấy sai số mẫu nhỏ trừ sai số mẫu lớn.

Khoảng t dùng 20 hiệu theo hạt, không coi 24.000 hàng là 24.000 lần giải độc lập. Các khoảng phụ không được hiệu chỉnh cho việc so sánh nhiều chỉ tiêu. Chỉ thử hai cỡ mẫu với cùng bộ sinh giả lập và một mức thay đổi cú sốc chung. Đánh giá sau này cần tách riêng ảnh hưởng của ước lượng trung bình, ước lượng đuôi và ràng buộc lỗ vì cả ba cùng thay đổi khi thêm hàng.
