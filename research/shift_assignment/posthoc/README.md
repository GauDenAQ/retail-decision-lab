# Khi chính sách có điểm cao hơn vẫn làm lỡ hẹn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phân tích **sau khi xem kết quả** trên cùng các lịch đã lưu. Không chọn lại lịch, không sửa tiêu chí chính, không rút thêm hạt. Ngưỡng 30 phút dưới đây là giả định thăm dò. Có hai phát hiện đáng đưa vào lần thiết kế kế tiếp.

## 1. Nghỉ đột xuất và cam kết với người đã được hẹn

Khi đặt lại lịch ở phút 125, chỉ còn 1.959 cuộc hẹn ban đầu chưa bắt đầu trên 30 ca. Giữ nguyên tập này để so cả những người cuối cùng không được phục vụ. Một cuộc hẹn bị ảnh hưởng nếu bắt đầu muộn hơn giờ hẹn **trên** 30 phút hoặc bị hủy vì không phục vụ trong ca. Dùng giờ bắt đầu hẹn gốc, không dùng hạn hoàn tất hồ sơ.

| Lịch | Trễ hẹn đã phục vụ | Hủy | Tổng bị ảnh hưởng | Trung bình tỷ lệ từng ca | p95 chờ trong số đã nhận việc, phút |
|---|---:|---:|---:|---:|---:|
| Giữ rồi vá | 151 | 736 | 887 | 45,42% | 295,37 |
| P07 gốc | 250 | 546 | 796 | 40,77% | 297,20 |
| Danh nghĩa | 237 | 538 | 775 | 39,78% | 297,69 |
| Theo kỳ vọng | 286 | 535 | 821 | 42,09% | 300,59 |

Tỷ lệ từng ca cho mỗi hạt trọng số bằng nhau, nên có thể khác tỷ lệ gộp. p95 là trung bình các phân vị tính trong từng ca. p95 trên tất cả hồ sơ đều chạm mốc 360 do nhiều việc còn chờ. Khi chỉ xem người đã được phục vụ, mỗi chính sách chọn một tập khác nhau, nên không dùng p95 có điều kiện để kết luận chất lượng cho cùng tập.

Ở 697 hẹn cả hai lịch danh nghĩa và kỳ vọng cùng gây ảnh hưởng. Lịch mới giải quyết được 78 hẹn nhưng tạo thêm 124 hẹn có vấn đề. **10 trên 14 ca thắng về điểm vẫn tăng số hẹn bị ảnh hưởng.** Xem [từng ca](appointments.csv) và [tổng hợp](summary.json).

Một cách kiểm độ nhạy là giả sử có khoản bồi hoàn riêng cho cuộc hẹn đã được phục vụ nhưng bắt đầu trễ trên 30 phút. Không tính khoản này cho hẹn hủy. Do có thêm 49 hẹn trễ như vậy, chênh tổng cả 30 ca thành 596.444 − 49c đồng, với c là khoản bổ sung mỗi hẹn. Điểm đổi dấu từ **12.173 đồng/hẹn** nếu tính nguyên đồng. Đây là ngưỡng giả định khi giữ nguyên lịch, chưa phải đơn giá đề xuất. Phải xác minh khoản đó có độc lập với chi phí trễ hạn hoàn tất đã ghi hay không.

## 2. Nhiễu chung có thể đảo thứ hạng dù không đổi thời lượng trung bình

Chỉ dùng 30 cặp chậm độc lập và chậm theo vùng. Mỗi cặp có đầu vào và lịch giống hệt nhau. So `candidate − reference` trên **cùng một đường thực hiện**.

| Giả thiết | Δ bình quân, đồng/ca | Cách tính |
|---|---:|---|
| Mỗi việc có nhiễu độc lập | +37.546,95 | Kỳ vọng chưa làm tròn từng lịch, cộng xác suất theo giờ rảnh |
| Các việc cùng vùng chịu chung nhiễu | +24.998,02 | Kỳ vọng chính xác khi liệt kê tác động đồng thời trên hai lịch |
| Một lần thực hiện theo vùng mỗi hạt | +18.508,77 | Chấm trên chính 30 lượt lưu trong sổ gốc |

Chênh lệch kỳ vọng giữa hai giả thiết không phải sai số do rút một đường. Nó đến từ việc các công việc kéo dài có thể dồn lên cùng một người. Ba ca chuyển từ lợi thế sang bất lợi theo kỳ vọng.

| Hạt | Độc lập | Nhiễu chung | Xác suất thua dưới nhiễu chung | Xác suất dùng cơ chế chung khiến kỳ vọng hòa |
|---|---:|---:|---:|---:|
| 19712 | +40.071,08 | −2.669,60 | 67,84% | 93,75% |
| 19721 | +42.552,24 | −25.734,76 | 77,05% | 62,31% |
| 19730 | +44.128,42 | −10.253,80 | 74,88% | 81,14% |

Nếu trước khi thực hiện, với xác suất q chọn cơ chế chung của cả ca, còn lại chọn cơ chế độc lập, thì Δ(q) = (1 − q)Δ_độc_lập + qΔ_chung. Cột cuối là nghiệm của Δ(q) = 0. q là xác suất chọn cơ chế trong mô hình pha trộn. Không gán q cho dữ liệu ngân hàng.

Dưới nhiễu chung, trung bình có điều kiện trên 30 trạng thái, xác suất thắng, hòa, thua là 60,37%, 13,72%, 25,91%. Bảy trạng thái có xác suất thua lớn hơn 1/2. Bốn trong số bảy vẫn có kỳ vọng dương. Tối đa kỳ vọng và ưu tiên tránh ca thua là hai mục tiêu khác nhau.

### Kiểm bằng phân số

[derive.py](derive.py) cố định trạng thái của từng ca tại phút 125 và chỉ liệt kê điều chưa biết. Từng người đang làm có phân phối giờ rảnh đã loại các khả năng phải kết thúc trước hoặc đúng thời điểm chốt. Trong mỗi vùng xét tích các giờ rảnh đó và ba giá trị nhiễu chung. Dùng cùng bộ giá trị để tính chênh của hai thứ tự. Các khoản công việc đã khóa và chi phí của việc bỏ toàn bộ phần dư triệt tiêu. Gộp các nhánh cho cùng Δ, rồi nhân chập phân phối bốn vùng độc lập. Toàn bộ tần số là số nguyên trước khi chuẩn hóa. Tổng cộng đã xét 4.761 nhánh **cấp vùng**, nhiều nhất 81 giá trị Δ toàn ca khác nhau sau gộp. Kiểm tổng xác suất bằng 1 và đường đã ghi nằm trong miền có xác suất dương. Xem [bảng phân số từng hạt](correlation.csv).

**Phản ví dụ của nhóm kiểm chéo.** Xét hai việc A, B dài 25 và 30 phút, hạn 25 và 50. Giá trị 100.000 và 105.000 đồng, mất 40% nếu muộn, bỏ các phí khác. Ca 60 phút. Khi nhiễu độc lập, thứ tự A trước có kỳ vọng 154.160 đồng, B trước đạt 153.000. Khi chung nhiễu, hiệu A trước trừ B trước là 40.000, −2.000, −45.000 tương ứng nhiễu −5, 0, +5 phút. Kỳ vọng còn −2.200 đồng. Xem [kiểm thử trực tiếp](test_diagnostic.py).

### Tái hiện

Từ gốc kho, chạy `python -B -m research.shift_assignment.posthoc.derive` để so khớp lại các bảng với 90 bản ghi nguồn và bộ kiểm độc lập. Các tệp CSV lưu nhiều phân số chính xác. Khi đọc bằng bảng tính, hãy nhập cột phân số dạng văn bản để tránh tự đổi thành ngày.

Để đếm hẹn bị ảnh hưởng ở cả hai lịch, có thể dùng đoạn sau trong Python ở gốc kho.

~~~python
import json
from collections import Counter
from zipfile import ZipFile

print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
def missed(q):
    return q["start"] is None or q["start"] > q["appointment"] + 30

pairs = Counter()
worse = 0
with ZipFile("research/shift_assignment/development/records.zip") as records:
    for seed in range(19701, 19731):
        m = json.loads(records.read(f"small-{seed}-absence.json"))["methods"]
        a, b = m["reference"], m["candidate"]
        current = Counter((missed(i), missed(j))
                          for i, j in zip(a["items"], b["items"])
                          if i["phase"] == "pending" and i["booked"] is not None)
        pairs.update(current)
        if b["score"] > a["score"] and current[False, True] > current[True, False]:
            worse += 1
print(pairs, worse)
~~~
