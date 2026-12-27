# Ba quyết định bán lẻ khi giả định thay đổi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chỉ P13 có mẫu đánh giá riêng sau khóa, vẫn trong cùng mô hình giả lập.** P02 và P03 dùng lại các hạt phát triển. Cả ba chưa có xác nhận thực địa. Các khoảng t 95% dưới đây mô tả hiệu ghép cặp theo hạt. Mỗi hàng có đơn vị và mục tiêu riêng, không cộng thành một con số lợi ích chung.

| Phép so sánh chính | Hiệu bình quân và khoảng t 95%, nghìn đồng | Cách hiểu |
|---|---:|---|
| [P02 · Gói dịch vụ](../../research/menu_stress/README.md) | +971,49 [813,71 đến 1.129,27] | Giảm mức bỏ lỡ lớn nhất của `robust` so với `option`, trên 1.000 hồ sơ trong 12 tháng |
| [P03 · Tái tục](../../research/funding_stress/README.md) | +2.416,15 [1.362,09 đến 3.470,21] | Lãi tăng thêm của lịch theo ngày so với lịch gộp, mỗi danh mục cả kỳ, cơ sở và cùng mức thưởng 20 điểm |
| [P13 · Mức phục vụ](../../research/service_level/README.md) | +1.320,67 [1.266,45 đến 1.374,90] | **Chi thêm** cho `premium` so với `simple`, mỗi 180 máy trong 14 ngày khi cầu còn 40% |

## Phản ví dụ và điều kiện dừng

**P02.** Học trên 18 hạt và chấm trên 12 hạt đã dùng ở nghiên cứu trước. Ở mỗi độ phủ, lấy trung bình mức bỏ lỡ qua ba tình huống rồi lấy cực đại riêng cho từng hạt và phương pháp. `robust` giảm mức bỏ lỡ cả 12 lần so với `option`. So với một bảng tất định `pure`, hiệu chỉ +3,45 và khoảng chứa 0. Khi chỉ 25% cân nhắc gói, `robust` vẫn lỗ 5.417,56. [Hậu kiểm hạt 4620](../../quality/menu_review/README.md) giữ độ phủ 70% và tỷ lệ trả phí từng phân khúc nhưng đổi thành phần ngoài mẫu. Lãi của `option` từ +4.793,99 thành −322,09. Mức −803,46 của [ví dụ gốc](../../research/menu_stress/EXTENSION.md) chỉ giữ tỷ lệ trả phí chung. **Giữ quyền không mở** khi chưa đo được giá trị của nhóm vắng mặt và chi phí cố định.

**P03.** Trong 30 hạt, lịch theo ngày thắng 27, hòa 1 và thua 2 ở cơ sở. Hạt 4512 thua 769,99 dù dự báo tốt hơn. Khi đảo biên, lịch theo ngày hơn lịch gộp nhưng **cả hai đều lỗ** so với giữ nguyên, lần lượt −7.124,19 và −8.671,46. [Hậu kiểm phụ phí](../../quality/funding_review/README.md) chỉ xét cơ sở. Khi cả hai được chọn 10, 20 hoặc 30 điểm, hiệu bình quân đổi dấu tại 237,14 điểm phí bù vốn năm. Tại 250 điểm, hiệu −147,43 có khoảng chứa 0. **Dừng** nếu thua giữ nguyên hoặc chưa kiểm được nguồn bù. Không dùng điểm hòa vốn mẫu làm ngưỡng vận hành hay cộng phí hai lần.

**P13.** Chọn `premium` từ ba biến thể trên 32 hạt phát triển. Đánh giá 150 hạt khác. Một kỳ đạt khi phục vụ ít nhất 98% số bó. Để có bằng chứng xác suất đạt ít nhất 90%, phép kiểm một phía hiệu chỉnh 27 cặp lịch và tình huống cho phép hụt tối đa 4 kỳ. Khi cầu còn 40%, `premium` đạt 150/150, rẻ nhất trong 7 lịch đủ điều kiện, còn `simple` đạt 111/150. Dù vậy, 100 kỳ của `premium` có máy dưới 90%. Ở cầu gốc và đảo pha, **không chọn lịch nào tại 98%**. Kể cả biết trước nhu cầu sau bốn ngày khóa chung, lần lượt 39 và 10 kỳ không thể đạt. [Kiểm chéo](../../quality/service_review/README.md) phân biệt cận biết trước với lịch ra quyết định theo quan sát. Việc quét các ngưỡng khác để xếp chi phí là hậu kiểm.

## Chạy từ gốc và lấy dữ liệu biểu đồ

Dùng Python 3.10 trở lên. Phần tổng hợp chỉ dùng thư viện chuẩn, pytest dành cho kiểm thử. Thay `python` bằng trình thông dịch của môi trường dự án nếu cần.

```text
python -B -X utf8 -m quality.stress_release check
python -B -X utf8 -m quality.stress_release summary
python -B -X utf8 -m quality.stress_release chart P13
python -B -X utf8 -m pytest quality/stress_release -q -p no:cacheprovider
```

`check` kiểm [30 dấu SHA-256 chuẩn LF](sha256_lf.json) rồi dựng lại và so [summary.json](summary.json). `summary` xuất đúng nội dung đó ra đầu ra chuẩn UTF-8. `chart` nhận P02, P03 hoặc P13. Mã 1 báo lỗi đầu vào hoặc sai khác. Dừng nếu sai dấu, mất cặp hay chênh số, không tự cập nhật dấu. Chương trình chỉ đọc bảng đã bàn giao, không chạy bộ giải, sinh thêm hạt hoặc chứng thực thời điểm khóa.

```python
from quality.stress_release.release import chart
panel = chart("P03")
base = [r for r in panel["pairs"] if r["scene"] == "base"]
print(panel["notice"], panel["summary"]["unit"], len(base))
```

Gắn `notice` và đơn vị lên từng biểu đồ. `rows` là dữ liệu theo phương pháp. `pairs` giữ hạt ghép cặp. Không coi các tình huống cùng hạt là độc lập. Các trường `_k` tính bằng nghìn đồng, `_k_days` bằng nghìn đồng × ngày, tỷ lệ nằm trong [0, 1].

- **P02** có 3.456 dòng và 12 cặp. Dùng `case` để tách năm điểm `summary.grid_q` với độ phủ 10%, chi phí biến đổi và dương giả. Cùng `q` có thể có nhiều giả định. `pairs[].posthoc` tách phản ví dụ, giá trị trống biểu thị không có nghiệm ví dụ đã lưu.
- **P03** có 750 dòng và 150 cặp hạt × tình huống. Với 60 dòng `posthoc_base`, hiệu ở b điểm phí là `effect_k + b * slope_k_per_bp`. Tách `fixed` và `full`. [Luồng kiểm hồ sơ](../../research/funding_stress/verified/README.md) và [đính chính P02](../../research/menu_stress/ERRATA.md) thay cho các hàm nhận dữ liệu cũ.
- **P13** có 4.050 dòng, 450 cặp và 378 dòng `daily` bình quân theo ngày, ngày đầu là 0. Dùng `summary.scenes[scene].posthoc_frontier` và `service.choice(frontier, "0.98")` trong gói này. Trần `through` là phân số, lấy cả dấu bằng. Kết quả `None` nghĩa là không lịch nào đủ bằng chứng.

## Ba câu hỏi khi bảo vệ trước nhà tuyển dụng

1. **Vì sao hỏi thêm người trả phí chưa chắc giúp quyết định mở gói?** Dùng hạt 4620 để chỉ ra thông tin về nhóm chưa được quan sát còn thiếu.
2. **Nếu đối chứng cũng lỗ thì lấy gì làm mốc?** Đặt cả hai lịch cạnh giữ nguyên, giải thích cách tính phí trên vốn thiếu từng ngày và khi nào phí bị tính trùng.
3. **Vì sao chọn lịch đắt hơn?** Lọc điều kiện phục vụ trước rồi so chi phí trên mọi kỳ, kể cả kỳ hụt. Dùng hạt 2758185422088 để chỉ ra mạng đạt 4.615/4.670 bó nhưng vẫn có 5 máy dưới 90%.

## Khi chạy lại trên máy khác

Cùng một kết quả kinh tế có thể đi kèm các dấu số thực khác nhau. Trong [lượt đo trên hai hệ điều hành](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52095542362), với OpenBLAS SkylakeX 0.3.29, Windows và Ubuntu đều đếm ba trường hợp sát biên ở P02. Hai tập ba trường hợp khác nhau và kho gốc ghi bốn. Cả 12 hiệu chính giữ dấu. Bộ kiểm [P02](../menu_review/BOUNDARY.md) đối chiếu riêng mỗi phép đếm ở hai phía của biên bằng dữ liệu gốc.

Với P03, xác suất của một hồ sơ ở hạt 4525 trên Ubuntu lệch đúng một bước số thực biểu diễn được. API yêu cầu đúng đầu vào lưu trữ sẽ từ chối. [Kiểm trên hai hệ](../funding_review/PORTABILITY.md) tách kết quả theo nền tảng và xác minh từng trường hợp. Tóm tắt kiểm thử thành công cần được đọc cùng trường `native_check_all`. Khi trường này là `false`, phép so tương đương trên dữ liệu cục bộ không chứng nhận tái lập đúng từng byte.
