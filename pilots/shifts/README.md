# RDL-40 · P09 · Có nên gọi cả tổ đi sớm?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

> **Phân biệt hai vòng.** Phân tích phát triển bên dưới giữ nguyên so sánh chính trên base. Khi xác nhận, áp dụng [giao thức cấp kho](../CONTRACT.md). Mỗi hạt đóng góp một giá trị bằng trung bình cộng của ba hiệu điểm candidate trừ reference trên base, shift và reversal. Các trọng số bằng nhau chỉ là quy ước so sánh. Kết quả từng luồng được báo riêng.

**Kết quả phát triển.** So với adaptive_edf, phương án điều động hai lần hòa ở ngày thường, mất bình quân 29,88 điểm nếu cao điểm đến sớm thật và được thêm 117,27 điểm nếu tín hiệu đảo chiều. Trong tình huống đảo chiều, lịch giữ nguyên vẫn hơn phương án mới 86,12 điểm. Chưa có căn cứ áp dụng chung. Đặc biệt, chuyển ca ít hơn không bảo đảm ít người chờ lâu hơn.

- [Giao thức chốt trước](PROTOCOL.md) · [Bài tự học và phản biện](EXERCISE.md) · [Biên bản](HANDOFF.md)
- [Bảng 90 ngày](days.csv) · [Kết quả theo cặp](summary.json) · [Thời gian và bộ nhớ](measurement.json) · [Khóa nguồn](lock.json)

## Câu hỏi và phạm vi

Đội xử lý có thể mua quyền gọi sớm 24 người. Nếu cao điểm thật sự đến sớm, đợi thêm tín hiệu làm mất thời gian phục vụ. Nếu đó là báo động giả, người đến sớm cũng về sớm trong lúc nhu cầu dồn cuối ngày. Thí nghiệm tách chi phí mua quyền, thực hiện quyền, trải nghiệm chờ, hồ sơ tồn và công sửa. Điểm có đơn vị **hồ sơ đúng hạn tương đương mỗi ngày**, mọi hệ số là giả định phục vụ học tập, không quy ra tiền.

Dùng bộ sinh [P09](../../projects/P09/model.py) qua [lớp dữ liệu cũ](../../studies/queueing/inputs.py), cùng hồ sơ và cờ sửa giữa các phương pháp. Dùng [lịch và quy tắc cũ](../../studies/queueing/policy.py) cho so sánh. Chỉ tái sử dụng cấu hình chuẩn 750 hồ sơ. Có bổ sung giờ nghỉ, phí và khả năng điều động ở phút 90 nên không so điểm tuyệt đối với nghiên cứu trước.

| Luồng đến | Thay đổi sau khi đã tạo cùng thế giới tiềm ẩn |
|---|---|
| base | Mật độ P09 theo 10 giờ. Giờ bận nhất có xác suất 19%. |
| shift | Trừ 2 vào chỉ số giờ đến, chặn ở 0 và giữ nguyên phút lẻ. Các giờ đầu có thể dồn vào cùng một giờ. |
| reversal | Lấy y hệt shift cho các lượt đến sớm hơn mốc ngẫu nhiên đều trong {30,60,90,120}. Các lượt còn lại dùng phút base t cộng phần nguyên của (600 − t)/12. |

Hạn từ lúc đến là 60, 90, 120 hoặc 180 phút, luôn chặn ở 600. Kỹ năng, thời lượng gốc và biến sửa ngẫu nhiên giữ nguyên. Tỷ lệ phải sửa giả định 16%. Chỉ sau khi lượt đầu hoàn tất mới biết hồ sơ phải sửa, sẵn sàng lại sau 12 phút, cần kỹ năng kế tiếp theo vòng 0 → 1 → 2 → 0, thời lượng bằng nửa lượt đầu làm tròn lên. Cờ của việc chưa được làm không tính vào số sửa đã biết. Số phút làm lại thấp có thể vì ít hồ sơ được xử lý. Luôn xem cùng số tồn và SLA.

## Ràng buộc và điều phối

68 người, lịch P09 có 17 người bắt đầu ở phút 0 và 51 ở phút 240. Mỗi người có một ca 360 phút, gồm một lần nghỉ bắt buộc 15 phút. Người j nghỉ từ thời điểm vào ca cộng 150 + 15 × (⌊j/4⌋ mod 4). Không cắt việc qua giờ nghỉ, không làm quá ca. Mọi lịch có 24.480 phút trả công và 23.460 phút hữu dụng.

Chỉ 6 tổ, mỗi tổ 4 người mã liên tiếp từ 17 đến 40, đã đồng ý được gọi sớm. Mỗi tổ đủ ba kỹ năng hẹp và một người đa kỹ năng. Lúc 30 chọn x người vào 60, lúc 90 chọn y người khác vào 120, lấy lần lượt theo mã. x, y chia hết cho 4 và x + y ≤ 24. Báo trước 30 phút là giả định mạnh. Không có lần đổi thứ hai cho cùng người. Mô hình một ngày chưa xét thời gian di chuyển, quyền rút lại đồng ý hoặc gánh nặng lặp lại nhiều ngày của các tổ đầu danh sách.

[Đồng hồ sự kiện](events.py) quyết định chuyển ca **trước** các lượt đến cùng phút. Số đếm chỉ gồm hồ sơ mới trong những khoảng đã khép kín, không đếm sửa. Bộ lập lịch chỉ nhận tên phương pháp, số đếm, dự báo lịch sử cố định và số đã điều động. Bộ điều phối chỉ xếp việc đã sẵn sàng, ưu tiên người chuyên môn hẹp, ca kết thúc sớm, rồi mã người. EDF chọn hạn sớm nhất trong các việc phù hợp, hòa xét thời điểm sẵn sàng rồi mã hồ sơ. Việc vừa đủ kết thúc ở đầu giờ nghỉ được nhận.

| Khóa API | Quy tắc |
|---|---|
| baseline | Lịch P09 theo tải lịch sử, EDF, không mua quyền. |
| reference | adaptive_edf cũ. Cập nhật bốn đường tải bằng số đến trước phút 30, chọn số người theo rủi ro quá tải. Có cùng quyền lần hai, quy tắc cũ chọn không gọi thêm. |
| old_candidate | Cùng điều động với reference. Ưu tiên chờ cộng dồn từ 90 phút, sau đó việc còn kịp hạn. |
| threshold | Từ 23 lượt đầu, chuyển 24 người ngay. |
| staged | Từ 23 lượt đầu, chuyển 12 người, thêm 12 nếu 60 phút tiếp có ít nhất 60 lượt. |
| delayed | Chờ đủ cả hai điều kiện của staged rồi chuyển 24 ở lần hai. |
| candidate | Hai lần xét hối tiếc của dự báo, EDF. |

### Cách tính phương án mới

[Hàm lập kế hoạch](planning.py) đóng quyền điều động trong ngày nếu đếm dưới 23 lượt đầu. Nếu vượt cổng, chia ngày thành 20 nửa giờ. Với mỗi đường sớm hoặc muộn trong giao thức, giữ số thực tế của các khoảng đã qua rồi phân bổ nhu cầu dự báo còn lại theo trọng số phần đuôi. Tổng dự báo 750 lấy từ quy mô lịch sử đã công bố. Không đếm trước số lượt chưa đến.

Gọi Dₕ là nhu cầu và Aₕ là số người trong ca ở khoảng h. Từ B₀ = 0, cập nhật Bₕ₊₁ = max(0, Bₕ + Dₕ − 0,9 Aₕ). Xấp xỉ gộp kỹ năng, nghỉ và sửa vào năng suất. Mất mát dự báo của lịch (x,y) trên đường s là

**Lₛ(x,y) = 0,25 Σ Bₕ₊₁ + 2 B₂₀ + 0,50 x + 0,30 y.**

Phí giữ quyền đã trả nên là hằng số khi so lịch. Mốc 30 tối thiểu hóa theo x đại lượng maxₛ [minᵧ Lₛ(x,y) − minᵤ,ᵥ Lₛ(u,v)]. Phép lấy cực tiểu theo y riêng cho từng đường là giả định lạc quan về khả năng phân biệt ở mốc sau. Mốc 90 giữ x, cập nhật ba khoảng đầu. Nếu tổng hai khoảng mới dưới 30 chỉ giữ đường muộn, từ 66 chỉ giữ đường sớm, ở giữa giữ cả hai. Chọn y tối thiểu hóa maxₛ [Lₛ(x,y) − minᵥ Lₛ(x,v)]. Hòa chọn số người nhỏ nhất. Đây là tối ưu trên mô hình dự báo, không đem lại cận cho hối tiếc khi phục vụ từng việc thật trong mô phỏng.

**Kiểm tay.** Nếu có 55 lượt đầu thì sau nửa giờ B₁ = 55 − 0,9 × 17 = 39,7. Với x = 8, tổn thất dự báo tốt nhất cho hai đường xấp xỉ 540,76 và 396,98. Chuẩn của từng đường là 457,56 và 324,83. Tính trước khi làm tròn cho hai mức tiếc nuối 83,20 và 72,16. Giá trị lớn hơn là 83,20, nhỏ nhất trong [bảy lựa chọn](EXERCISE.md). Khi hai khoảng tiếp có 11 và 11 lượt, không chuyển thêm. Nếu có 33 và 33 thì chuyển thêm 16.

Có 7 + 6 + … + 1 = 28 lịch và 7² + 6² + … + 1² = 140 quy tắc khi phân biệt hoàn hảo hai đường. Với G tổ, S đường và H khoảng, lấy cực tiểu riêng theo y giảm chi phí lần đầu xuống O(SHG²), lần sau O(SHG). Không cần liệt kê tích các phản ứng. Điều phối dùng hàng đợi sự kiện, mỗi mốc có tối đa một lần sắp Q việc và quét Q việc cho từng người rảnh. Với J lượt kể cả sửa, W người, E mốc, cận thời gian là O((J + W) log(J + W) + E(Q log Q + W log W + WQ)), bộ nhớ O(J + W). Xem xét chỉ mục theo kỹ năng và thời lượng nếu tăng quy mô.

## Đọc điểm và kiểm toán

Số Y đúng hạn gồm các hồ sơ hoàn tất mọi lượt cần thiết trước hoặc đúng hạn. Gọi T là số hồ sơ chờ cộng dồn **trên** 120 phút, U là tồn, M là phút sửa đã thực hiện, R là số lượt sửa đã biết còn tồn và I là chỉ báo mua quyền.

**Điểm = Y − 0,50 T − 0,25 U − 0,01 M − 0,50 R − 2,40 I − 0,50 x − 0,30 y.**

Đếm chờ từ lúc sẵn sàng đến lúc bắt đầu từng lượt hoặc đóng cửa, không tính thời gian làm và 12 phút chuẩn bị sửa. Hồ sơ tồn được tính trong mẫu số SLA và có thể đồng thời bị phạt chờ. Phân vị 95% nội suy tuyến tính ở chỉ số 0,95 × 749 sau sắp xếp từ chỉ số 0. Không coi mọi hồ sơ tồn có cùng thời gian chờ.

| Trường trong methods | Đơn vị |
|---|---|
| on_time, late_completed, backlog, long_wait_count | Hồ sơ. Ba trường đầu có tổng 750. |
| repeat_required, repeat_done, repeat_pending | Lượt sửa đã lộ, đã hoàn tất và đang tồn. |
| paid_min, break_min, service_min, repeat_min | Phút công. service_min đã gồm repeat_min. |
| p95_wait_min, max_wait_min | Phút chờ cộng dồn trên hồ sơ. |
| moved_60, moved_120, moved_staff | Số người chuyển ở từng mốc và tổng cộng. |
| sla_pct, utilization_pct | Phần trăm Y/750 và phút phục vụ trên 23.460 phút hữu dụng. |
| option_cost, move_cost, wait_cost, backlog_cost, repeat_cost, total_cost, score | Hồ sơ đúng hạn tương đương mỗi ngày. |
| status, violations | FEASIBLE là lịch khả thi, violations đếm vi phạm cứng, tách khỏi số trễ. |

[Kiểm toán](check.py) dựng lại dữ liệu cùng dấu vân tay, không gọi run, hàm lập lịch hay mô phỏng. Mỗi phương pháp có giờ vào ca, hai quyết định và số đếm, các dòng [phút, mã người, mã hồ sơ], danh sách tồn và danh sách cần sửa. Đồng hồ phút dựng hai cửa sổ làm việc mỗi người, kiểm từng dòng với thứ tự ưu tiên, tích lũy chờ từng phút và tính điểm bằng phân số. Chứng nhận độc lập dùng tổng thuần tích lũy Cₕ trừ min(C₀,…,Cₕ), tương đương truy hồi B vì nếu tổng xuống đáy mới thì tồn về 0, nếu không thì cộng chênh lệch thuần vào tồn cũ. Kiểm toàn bộ lựa chọn hợp lệ, kể cả phá hòa. Bảng đối chiếu phương án cũ được kiểm với cả 751 số đếm khả dĩ.

Kiểm toán dùng chung bộ sinh dữ liệu. Vì vậy nó phát hiện sai lệch sổ và điểm nhưng không chứng minh bộ sinh phản ánh thực tế. Kiểm thử thay yêu cầu tương lai và cờ sửa chưa biết, đảo thứ tự dữ liệu, sửa giả từng loại quyết định và điểm, kiểm biên nghỉ và liệt kê sáu thứ tự cho ví dụ EDF thua. Xem [mã kiểm thử](test_shifts_pilot.py).

## Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

30 cặp theo hạt 4301–4330 mỗi kịch bản. Điểm và SLA trung bình theo ngày. Chỉ dấu gạch chéo tách điểm với phần trăm đúng hạn.

| Phương pháp | base | shift | reversal |
|---|---:|---:|---:|
| baseline | 623,99 / 88,51% | 106,96 / 33,72% | 526,82 / 79,07% |
| reference | 621,59 / 88,51% | 663,71 / 95,13% | 323,43 / 59,92% |
| threshold | 621,59 / 88,51% | 663,71 / 95,13% | 323,43 / 59,92% |
| old_candidate | 625,62 / 88,58% | 674,94 / 94,43% | 345,16 / 62,40% |
| staged | 621,59 / 88,51% | 647,07 / 93,82% | 421,84 / 69,60% |
| delayed | 621,59 / 88,51% | 594,03 / 87,65% | 490,60 / 75,91% |
| candidate | 621,59 / 88,51% | 633,83 / 92,33% | 440,70 / 71,36% |

**Chênh lệch candidate − reference**. Mỗi hạt là một đơn vị, ba luồng cùng hạt phụ thuộc nhau. Không gộp thành 90 quan sát độc lập. Khoảng t hai phía 95% mô tả dao động trên tập phát triển, không dùng để kết luận xác nhận.

| Luồng | Trung bình | SD | Trung vị | P10 | Min đến max | Khoảng t | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| base (chính) | 0 | 0 | 0 | 0 | 0 đến 0 | Suy biến | 0 / 30 / 0 |
| shift | −29,88 | 21,79 | −32,24 | −60,94 | −67,55 đến 12,35 | [−38,02, −21,75] | 2 / 0 / 28 |
| reversal | 117,27 | 56,49 | 93,05 | 66,48 | 36,11 đến 223,12 | [96,18, 138,37] | 30 / 0 / 0 |

| Luồng và lịch | x + y | Tồn | P95 phút | Chờ lâu | Phí chuyển | Phạt chờ | Phạt tồn | Phí sửa | Sử dụng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base, cả hai | 0 + 0 | 73,23 | 93,82 | 5,70 | 0 | 2,85 | 18,31 | 18,69 | 84,32% |
| shift, reference | 24 + 0 | 3,60 | 117,70 | 34,60 | 12,00 | 17,30 | 0,90 | 17,16 | 93,66% |
| shift, candidate | 8 + 16 | 2,70 | 128,90 | 59,43 | 8,80 | 29,72 | 0,68 | 17,08 | 93,79% |
| reversal, reference | 24 + 0 | 233,23 | 142,82 | 79,63 | 12,00 | 39,82 | 58,31 | 13,48 | 64,22% |
| reversal, candidate | 8 + 10,53 | 179,97 | 128,04 | 49,90 | 7,16 | 24,95 | 44,99 | 15,03 | 70,92% |

Phí giữ quyền còn thêm 2,40 cho cả hai mỗi ngày. P95 ở bảng là trung bình các phân vị từng ngày. Mọi lịch trực tuyến qua kiểm toán, không có lỗi cứng. Trong mẫu này threshold và reference cùng chọn lịch trên cả ba luồng. Chưa thấy giá trị tăng thêm của dự báo cũ so với ngưỡng đơn giản. Ở shift, old_candidate chấp nhận giảm SLA so với reference nhưng giảm số chờ lâu từ 34,60 xuống 1,73 nên có điểm cao nhất. Ở reversal, cả baseline và delayed thắng candidate cả 30 ngày.

**Phản ví dụ hạt 4320.** Ở shift, trước ba mốc nửa giờ có 59, 68 và 46 lượt. Chuyển 8 rồi 16 thay vì 24 ngay làm giảm 53 hồ sơ đúng hạn và tăng 36 hồ sơ chờ lâu. Tiết kiệm 3,20 phí chuyển và bớt 1 tồn, phí sửa bằng nhau. Chênh lệch bằng −53 − 18 + 3,20 + 0,25 = −67,55. Ở reversal cùng hạt, hai khoảng mới có 68 rồi 0 lượt. Tín hiệu cộng gộp vẫn vượt ngưỡng 66 nên gọi thêm cả 16 dù nửa giờ cuối trống. Điểm 428,79 vẫn thấp hơn 547,83 của baseline. Đây là lý do đáng thử mô hình phát hiện thay đổi tốc độ ở nghiên cứu khác.

### Hối tiếc nhìn lại

Sau khi đã ghi và kiểm toán đủ 90 bản ghi, thử riêng 28 lịch mỗi ngày dùng EDF và đã mua quyền. Hối tiếc bằng điểm tốt nhất trong họ đó trừ điểm đã đạt. Không đưa lịch biết trước vào đầu vào hay vào bảng chính sách. Loại baseline do không mua quyền, loại old_candidate do khác quy tắc hàng chờ.

| Phương pháp | base | shift | reversal | Lớn nhất trong 90 ngày |
|---|---:|---:|---:|---:|
| reference, threshold | 0 | 4,47 | 203,31 | 303,25 |
| staged | 0 | 21,11 | 104,90 | 162,36 |
| delayed | 0 | 74,14 | 36,14 | 135,52 |
| candidate | 0 | 34,35 | 86,04 | 149,23 |

Giảm thiệt hại cực đại so với reference vẫn chưa bằng delayed theo tiêu chí này. Trong 14 ngày reversal có cùng toàn bộ tiền tố với shift đến trước phút 90, candidate hơn reference bình quân 72,91. Trong 16 ngày còn lại, chênh lệch là 156,09. Khi chưa phân biệt được luồng, lợi ích đến từ kiềm chế cam kết ban đầu. Phân nhóm này chỉ để mô tả sau khi chạy.

### Hòa vốn với các lịch đã chốt

- Nhân **cả phí giữ quyền và phí chuyển** với k ≥ 0, giữ các phí khác. Chênh lệch so với reference trên shift là −33,081 + 3,2k, hòa vốn khi k ≈ 10,34. Trên reversal là 112,435 + 4,84k, luôn dương. Riêng base, so baseline thì mất 2,4k vì mua quyền không sử dụng.
- Thay mức phạt chờ lâu bằng w ≥ 0, giữ các hệ số còn lại. Hai chênh lệch với reference tương ứng là −17,464 − 24,833w và 102,408 + 29,733w. Không có điểm đổi dấu trong miền này.
- Nếu chỉ có hai loại ngày bất thường và tỷ trọng reversal là p thì chênh lệch so reference là −29,881 + 147,156p, hòa vốn ở 20,31%. Nhưng để hơn staged cần p trên 41,24%, để hơn delayed cần p dưới 44,37%. Đối chiếu tất cả đường trong **reversal_share** cho thấy candidate đứng đầu trung bình chỉ trong khoảng hẹp này, với trọng số mẫu và hệ số hiện tại. Không có ước lượng thực tế nào cho p.
- Với tỷ trọng ngày bất thường q, so baseline chênh lệch trung bình là −2,4(1 − q) + q(526,865 − 612,982p). Ví dụ p = 0,5 thì cần q trên khoảng 1,08% để bù phí mua quyền. Đây là định giá lại quyết định cố định, chưa tái tối ưu theo mức giá, chưa xét bên nào gánh chi phí và không phải dự báo triển khai.

## Chạy lại tại gốc kho

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest pilots/shifts -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m pilots.shifts.evidence
~~~

~~~python
import lab
from pilots.shifts.api import run, audit

record = run(4301, "reversal")
assert not audit(record)
print(record["disclaimer"])
print(record["methods"]["candidate"])
print(record["decisions"]["candidate"]["reviews"])
~~~

Mỗi lần đo tạo thư mục mới trong .cache/shifts, lưu các bản ghi UTF-8 đầy đủ. Chương trình so với days.csv, summary.json và lock.json theo byte sau chuẩn hóa CRLF thành LF, dừng có lỗi nếu khác. Không so thời gian chạy theo byte. world_hash gắn với đề base và cờ sửa cùng hạt, input_hash với dữ liệu kịch bản và cờ sửa. record_hash dùng JSON sắp khóa, không khoảng trắng, UTF-8. grid_hash băm lần lượt 28 bộ [lịch, quyết định, chỉ tiêu] theo thứ tự x rồi y tăng dần, mỗi bộ thêm LF. Không cần dữ liệu mạng, tài khoản hay tập xác nhận.

## Nguồn và giới hạn bằng chứng

Đọc chọn lọc ngày 27/12/2026. Các tài liệu sau là căn cứ phương pháp, không cung cấp dữ liệu vận hành hay định mức cho bài này.

1. [On the Modeling and Forecasting of Call Center Arrivals, WSC 2012](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/wsc12arrivals.pdf#page=2), đọc trang PDF 2 về dự báo theo thông tin mới và điều chỉnh nhân sự trong ngày. Bài này chỉ dùng số đếm các khoảng đã đóng.
2. [Randomized Minmax Regret for Combinatorial Optimization Under Uncertainty](https://web.mit.edu/jaillet/OldFiles/www/general/rand_mmr_final.pdf#page=2), đọc tóm tắt và mở đầu, trang PDF 1–2 về hối tiếc theo kịch bản. Dùng quy tắc tất định ở đây, không chuyển các bảo đảm cho chiến lược ngẫu nhiên sang tình huống này.
3. [Stable Scheduling Study, 2018](https://worklifelaw.org/wp-content/uploads/2018/03/Stable-Scheduling-Study-Report.pdf#page=7), đọc phần tóm tắt trang PDF 7–8 và các đoạn liên quan ở 14–15 về báo trước và đổi ca trong bán lẻ. Hỗ trợ việc đặt câu hỏi về tính ổn định, không xác thực báo trước 30 phút hay giá của quyền đổi ca.

Tất cả đường tải, ngưỡng, phí, quyền đồng ý và phân bố đảo chiều đều là giả định thiết kế. Kết quả phát triển chưa qua xác nhận độc lập. Thử nghiệm thực tế sẽ cần quy tắc lao động phù hợp, quy trình đồng ý và rút lại, dữ liệu lịch dài hạn, đo bất lợi theo từng người và đánh giá lại trên mẫu mới.
Xem [phụ lục xác nhận](CONFIRMATION.md) tách riêng để bảo toàn dấu của giao thức phát triển.
