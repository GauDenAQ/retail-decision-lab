# Kiểm lại ba quyết định từ dữ liệu gốc

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

P01 tăng điểm nhờ tiếp cận thêm người. P07 tăng điểm chủ yếu nhờ giảm số lần đổi chuyên viên. P13 tiết kiệm hơn lịch định kỳ nhưng đắt hơn lịch cùng ngày có thêm dự trữ. Ba kết luận này đến từ việc đọc từng quyết định đã lưu, dựng lại nhu cầu rồi tự tính các khoản tiền.

| Bài và cỡ mỗi lượt | Cặp bài–hạt | Đối chứng | Δ trung bình | Khoảng t 95% | Δ so với quy tắc ban đầu |
|---|---:|---|---:|---:|---:|
| P01 · 10.000 khách, 30 ngày | 10 | Tham lam | +2.582,59 | +2.359,80 đến +2.805,38 | +7.417,26 |
| P07 · 1.800 việc, 120 người, một ca | 5 | Tham lam | +1.898,87 | +1.191,24 đến +2.606,50 | +17.279,66 |
| P13 · 180 máy, 14 ngày | 5 | Cùng lịch, tăng đích nạp tối đa 2 bó | −1.822,80 | −2.736,92 đến −908,68 | +4.383,40 |

**Cách đọc.** Mỗi Δ bằng điểm `solve` trừ điểm phương án so sánh, đơn vị nghìn đồng cho cả kỳ hoặc cả ca. P13 lấy âm tổng chi phí nên Δ âm nghĩa là tốn hơn. Theo [sổ 100 cặp](../../publication/evidence/README.md), đối chứng được chọn sau khi chấm, lấy phương án có điểm trung bình cao nhất ngoài `solve`. Mỗi bài có hai phương án so sánh. Chỉ kiểm 20 cặp của ba bài gốc ở mức `standard`, với 10 hạt phân biệt. Không cộng tiền giữa ba bài hoặc suy rộng các khoảng mô tả này ra khách hàng thật.

## Tự chạy phép kiểm

Từ thư mục gốc của mã nguồn, dùng môi trường có [thư viện đã khóa](../../requirements.lock). Cấu hình đối chiếu là Windows, Python 3.10.7 và NumPy 2.2.6. Tải [portfolio-100.zip của bản v2.4.0](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.0/portfolio-100.zip) đặt cạnh `lab.py`, giữ nguyên tệp nén.

```text
python -B -X utf8 -m unittest quality.decision_replay.test_check
python -B -X utf8 -m quality.decision_replay --archive portfolio-100.zip --check
```

Lệnh đầu kiểm các ví dụ tính tay, dữ liệu sai và các tổng đã lưu. Lệnh thứ hai mới đọc cả gói để xác minh SHA-256 `54aa119dfcf9afbc87f5fcee0b666d1553720a3c06de2c1ed200b3eecf8daf6c`, rồi giải nén trực tiếp trong bộ nhớ đúng 223 mục cần dùng. Gồm 3 sổ theo bài và 11 tệp cho mỗi cặp bài–hạt. Không gọi mạng, bộ giải hoặc hàm chấm của tác giả. Không dùng tệp `runs` cá nhân.

`MATCH` và mã thoát 0 đòi hỏi hai bản tái tính trùng từng byte với [sổ chính](results.json) và [phân rã P01](composition.json). Bộ kiểm cũng xác minh SHA-256 của từng sổ. Một môi trường số khác có thể tạo khác biệt ở chữ số cuối. Khi gặp sai khác, dừng đối chiếu trên môi trường đó. Không tự thay tệp tham chiếu.

**Ví dụ kiểm tính tái lập.** Trên cùng máy Windows, một lượt thử đặt `OPENBLAS_CORETYPE=Haswell` và `NPY_DISABLE_CPU_FEATURES=AVX512F,AVX2,FMA3` đã bị từ chối. Chỉ trường `projects.P01.cases[1].proof.worst_price_or_probability_error` ở hạt 9001 khác, từ 1,95399 × 10⁻¹⁴ sang 1,77636 × 10⁻¹⁴. Đó là sai số cực đại khi dựng lại giá hoặc xác suất. Điểm và phân rã nhóm đều giữ nguyên. Đây là thay đổi cấu hình trên một máy, chưa kiểm được mọi nền tảng.

Có thể chuyển riêng nguồn lịch sử cho lệnh kiểm nếu các báo cáo hoặc mã gốc trong bản hiện tại đã đổi.

```text
git archive --format=zip --output=decision-sources.zip 15849839de755358d8cf63e4adfa9b82614b163a
python -B -X utf8 -m quality.decision_replay --archive portfolio-100.zip --source-zip decision-sources.zip --check
```

## P01 · Điểm tăng ở nhóm nào?

Cùng một hạt, ghép theo mã khách. Mỗi người được nhận tối đa một đề xuất. Đề xuất giống nhau phải trùng cả sản phẩm, kênh và ngày. Không liên hệ đóng góp 0 vào **giá trị tăng thêm**.

| Phân nhóm theo hai lịch đã khóa | Tổng lượt khách qua 10 hạt | Đóng góp vào Δ trung bình mỗi kỳ |
|---|---:|---:|
| Hai bên cùng đề xuất như nhau | 8.528 | 0,00 |
| Cùng khách, khác đề xuất | 8.515 | −1.352,29 |
| Chỉ `solve` liên hệ | 11.758 | +4.854,02 |
| Chỉ `greedy` liên hệ | 1.335 | −919,13 |

Với nhóm cùng nhận liên hệ, giá trị giảm ở cả 10 hạt. Phần thay đổi phạm vi liên hệ bù lại bình quân 3.934,88 nghìn đồng. Lấy số chưa làm tròn để cộng. Đây là phân rã sau quan sát các lịch cố định. Nhóm do chính hai lịch xác định, nên không thể coi chênh lệch là tác động nhân quả của việc đổi kênh.

**Kiểm tiền.** Cam kết ngân sách giữ đủ phí và quà. Khi chấm, lấy xác suất mua tăng thêm nhân biên lợi ích rồi trừ phí kênh, quà theo xác suất nhận, chuyển dịch nội bộ và mất mát kỳ vọng. Xác suất mua giảm so với không liên hệ ở 41/28.801 lượt của `solve` (0,142%) và 16/18.378 lượt của `greedy` (0,087%). Đây là so sánh hai xác suất mô phỏng, khác với việc quan sát một giao dịch hay đếm số lượt có giá trị ròng âm.

**Kiểm cận.** Với giá kênh λ và giá ngân sách q không âm, cộng giá trị toàn bộ tài nguyên theo giá này với tổng phần dư dương lớn nhất của từng người. Phần dư bằng giá trị dự báo trừ λ của kênh và q nhân tiền cam kết. Mỗi lịch hợp lệ chỉ dùng tối đa từng giới hạn và lấy được tối đa một phần dư mỗi người. Tổng đó là cận trên của điểm dự báo. Bộ kiểm xét đủ 1.790.470 đề xuất, tính bằng số nguyên theo mẫu số chung, làm tròn cận lên ở bước cuối. Với hệ số binary64, 6/10 cận đã lưu thấp hơn biểu thức đối ngẫu tính lại tối đa 2,59 × 10⁻¹² nghìn đồng do làm tròn. Chưa có bằng chứng một nghiệm khác vượt cận gốc. Quy tiền cam kết về đồng nguyên cho chênh lệch tương ứng ở 7/10 hạt, tối đa 3,04 × 10⁻¹² nghìn đồng. Cả hai cận chỉ áp dụng trước khi chấm.

## P07 · Tiết kiệm chi phí có đồng nghĩa phục vụ nhiều hơn?

Tự chia việc theo chuyên viên, kiểm vùng, kỹ năng, 360 phút mỗi người, không trùng việc, không bỏ sót hàng chờ. Xử lý theo hạn sớm nhất, hòa thì theo mã việc. Xong đúng hạn vẫn kịp. Chỉ tiêu trễ tính cả hồ sơ xếp chờ. Điểm chỉ gồm giá trị phục vụ sau nhiễu trừ 18 nghìn đồng mỗi lần đổi người đã phụ trách.

- Giảm 604 lần đổi người trong 5 ca, tiết kiệm 2.174,4 nghìn đồng/ca. Giá trị phục vụ gộp giảm 275,528 nghìn đồng/ca. Cố định cả hai lịch rồi thay đơn giá cho thấy phí hòa trung bình là 2,281 nghìn đồng/lần.
- Hạt 207 phục vụ ít hơn 9 hồ sơ vẫn tăng 1.180,766 nghìn đồng. Hạt 9001 giảm 24 hồ sơ tồn nhưng tăng 8 hồ sơ đã phục vụ trễ.

Để kiểm cận dự báo, cho phép chia nhỏ việc và gộp phút của cả vùng, tính phí tốt nhất mà mỗi việc có thể đạt. Xếp theo giá trị mỗi phút cho cận vùng độc lập. Phép kiểm này chưa chứng minh lại cận quy hoạch tuyến tính gốc.

## P13 · Tách chi phí vận hành khỏi phạt cuối kỳ

Một bó tương ứng 5 triệu đồng. Mỗi chuyến tốn 25 nghìn kể cả khi không cần nạp thêm. Giữ một bó cuối ngày tốn 1 nghìn. Thiếu một bó khi phục vụ hoặc thấp hơn mục tiêu tồn cuối kỳ tốn 12 nghìn. Kiểm từng máy, từng ngày theo phương trình tồn đầu cộng nạp bằng phục vụ cộng tồn cuối. Ba lịch được chấm trên cùng nhu cầu. Hai lịch `solve` và `buffered` có cùng ngày ghé. `buffered` nâng đích nạp thêm 2 bó tới giới hạn máy.

**Tự tính hạt 9001.** Hai lịch cùng 604 chuyến. `solve` thiếu thêm 263 bó khi phục vụ và tiết kiệm 3.155 bó-ngày tồn. Chi vận hành tăng 263 × 12 − 3.155 = 1 nghìn đồng. Tồn cuối hụt thêm 74 bó nên phạt tăng 888 nghìn. Tổng chi 48.557 so với 47.668 nghìn, suy ra Δ = −889. Bỏ riêng phạt cuối kỳ, `solve` vẫn đắt hơn cả 5 hạt, bình quân 682,8 nghìn.

So với lịch định kỳ ban đầu, `solve` ít tốn hơn cả 5 hạt nhưng tỷ lệ đáp ứng thấp hơn 1,30–2,58 điểm phần trăm. Tỷ lệ này bằng tổng số bó phục vụ chia tổng nhu cầu. Nhãn `OPTIMAL` trong sổ gốc chỉ nói về dự báo. Phép kiểm xác nhận số học của lịch đã lưu, không tự giải lại để khẳng định tối ưu toàn cục.

## Phạm vi và nguồn

[Trình đọc](archive.py) kiểm dấu năm tài liệu và mã lịch sử. [Kiểm hồ sơ](evidence.py) đối chiếu tệp nhập, quyết định, biên bản từng ca. [Sổ kinh tế](economics.py) dựng lại các luồng số ngẫu nhiên và chấm trên cùng nhiễu sau khi kiểm quyết định cố định. [Tổng hợp](check.py) tự tính độ lệch chuẩn mẫu và khoảng t theo cặp. Đặt x = √ν tan θ với ν = số cặp − 1, tích phân mật độ t chuyển thành tích phân của cos(θ) mũ ν − 1 sau chuẩn hóa. [Phân nhóm](mix.py) kiểm từng nhóm cộng lại khớp từng hạt.

Đã đối chiếu 750 trường chỉ tiêu của 60 phương án, trong đó mảng số lượt theo kênh tính là một trường. Khi cộng theo thứ tự gốc, cả 60 điểm trùng đúng. Khi cộng riêng từng cấu phần bằng `math.fsum`, sai khác tuyệt đối lớn nhất dưới 2,77 × 10⁻¹⁰ nghìn đồng. Khoảng t tự tính có thể lệch ở chữ số cuối so với bảng dùng SciPy. Mốc 10⁻⁸ khi phân loại thắng, hòa, thua là của sổ gốc. Các phân rã nhóm, thay phí và bỏ phạt cuối kỳ là phân tích bổ sung sau quan sát, không dùng để chọn lại phương án.

Xem [dữ liệu chung](../../src/retail_lab/world.py), mô hình [P01](../../projects/P01/simulation.py), [P07](../../projects/P07/model.py), [P13](../../projects/P13/model.py), [bảng chính](../../runs/summary.csv), [bảng mở rộng](../../reports/extended/summary.csv) và [cách chọn đối chứng](../../publication/evidence/ledger.py).
