# P13 · Khi nào phải đổi lịch để giữ mức phục vụ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Khi cầu còn 40% suốt hai tuần, lịch `premium` rẻ nhất trong các lịch đủ bằng chứng đạt mức phục vụ đã đặt.** Lịch này phục vụ ít nhất 98% số bó ở 150/150 kỳ. Quy tắc cộng hai bó chỉ đạt 111/150 kỳ. Để cải thiện phục vụ, lịch mới **tốn thêm 1.320,67 nghìn đồng** mỗi mạng 180 máy trong 14 ngày. Khi cầu ở mức gốc hoặc bật tăng, cả chín lịch đều chưa đủ bằng chứng cho mức 98%.

[Đổi ngưỡng trên máy](#chạy-lại-và-đổi-ngưỡng) · [Giao thức trước khi đo](PROTOCOL.md) · [Mô hình và chứng minh](METHODS.md) · [Kết quả](evaluation.json) · [Bài thực hành](EXERCISE.md) · [Biên bản](HANDOFF.md)

## Từ câu hỏi ở slide 15 tới tiêu chí đo

[Trang 15 của bản trình bày 2.1](../../reports/adaptive/slides/Adaptive_Brief.pptx) đặt vấn đề lọc lịch theo tỷ lệ phục vụ hoặc số ngày thiếu quỹ. Phép thử này dùng **tỷ lệ theo bó** làm tiêu chí chính và đo cả mức phục vụ từng máy, số máy-ngày thiếu và số máy thiếu nhiều ngày. Mọi hệ số là giả định nghiên cứu. Đề bài không dựa trên tiêu chuẩn của một mạng thật.

- Mỗi kỳ có 180 máy, 14 ngày từ 0 đến 13, tối đa 604 lượt kể cả chuyến rỗng. Cả sáu lịch thích nghi cùng lịch bốn ngày đầu, cùng ba mốc được sửa trước ngày 4, 7 và 10. Mỗi lần sửa toàn mạng tính 100 nghìn đồng.
- Khi cạn máy, lượng đã rút chỉ là cận dưới của cầu. Kế hoạch chỉ dùng lịch sử và hai số đã quan sát là lượng sẵn có và lượng đã phục vụ. Các thuật toán không có số bó thiếu thật, cú sốc hoặc tên tình huống. Khi chấm, mọi lịch dùng cùng đường cầu trong từng kỳ.
- Mỗi kỳ đạt khi phục vụ ít nhất 98% tổng lượng yêu cầu. Quy tắc nghiên cứu đòi bằng chứng ít nhất 90% kỳ đạt. Với 150 hạt đánh giá riêng, hiệu chỉnh cho chín lịch và ba tình huống ở độ tin cậy chung tối thiểu 95% theo giả định lấy mẫu, được hụt tối đa **4 kỳ**. [Xem phép tính nhị thức](METHODS.md#5-tại-sao-lấy-giá-trị-thứ-năm-từ-dưới-lên).
- Chọn từ ba biến thể mới bằng 32 hạt phát triển trước khi mở mẫu đánh giá. Cả ba đạt 32/32 kỳ khi cầu giảm. `premium` có chi phí trung bình thấp nhất trong ba. Không dùng lại 100 hạt P13 của bản 2.1. Đây là kiểm tra trên hạt mới của cùng mô hình giả lập.

## Cầu giảm còn 40% · Chi phí của việc tăng phục vụ

Mỗi dòng là trung bình trên 150 kỳ ghép cặp, **kể cả những kỳ hụt**. C là phí chuyến, giữ tồn, thiếu cầu và sửa lịch, tính theo nghìn đồng cho cả mạng trong 14 ngày. Báo riêng trường hợp cộng phạt hụt tồn cuối kỳ. F là trung bình tỷ lệ từng kỳ, cột cuối là số kỳ dưới 98%.

| Cách lập lịch | C | C cộng phạt cuối | F | Số kỳ hụt |
|---|---:|---:|---:|---:|
| `simple` · cập nhật thô, cộng 2 bó | 37.812,34 | 38.290,74 | 98,293% | 39 |
| `candidate` · thích nghi cũ, tính cầu bị che | 38.133,55 | 38.495,31 | 98,650% | 10 |
| **`premium` · tăng giá thiếu khi lập lịch lên 30** | **39.133,01** | **39.461,65** | **99,487%** | **0** |
| `shield` · tăng giá thiếu khi lập lịch lên 72 | 40.314,41 | 40.596,49 | 99,760% | 0 |
| `reserve` · mức 30, giữ hệ số cầu từ 0,75 | 44.803,16 | 44.822,44 | 99,923% | 0 |
| `state` · chỉ cập nhật tồn và quỹ | 47.119,13 | 47.121,77 | 99,936% | 0 |
| `baseline` · lịch điểm cố định | 50.586,47 | 50.603,83 | 99,920% | 0 |
| `reference` · lịch nhiều kịch bản cố định | 54.953,95 | 54.955,95 | 99,957% | 0 |
| `periodic` · định kỳ nạp đầy | 62.284,53 | 62.292,21 | 99,833% | 0 |

Mức 30 và 72 chỉ dùng khi lập lịch. **Bộ chấm luôn tính 12 nghìn mỗi bó cầu bị hụt** và tách phạt hụt sàn tồn cuối 12 nghìn mỗi bó. `premium` trung bình có 349,05 lượt, so với 321,69 của `simple`. Chênh lệch chi phí gồm tăng 683,83 phí chuyến, tăng 1.335,32 chi phí giữ tồn, giảm 698,48 chi phí thiếu cầu và không khác phí sửa.

**So sánh đã chốt.** Chi phí `premium` cao hơn `simple` ở cả 150 kỳ, trung bình 1.320,67 nghìn, SD mẫu 336,07 và khoảng t ghép 95% từ 1.266,45 đến 1.374,90. Chọn `premium` trong hai lịch vì chỉ nó đủ điều kiện phục vụ. So với `candidate` cũ, `premium` cũng tăng chi 999,46 nghìn. So với lịch cố định nhiều kịch bản `reference`, `premium` giảm 15.820,93 nghìn nhưng mức đáp ứng trung bình thấp hơn.

**Tần suất và mức hụt.** `simple` hụt ở 26% kỳ, bình quân thiếu 0,107 điểm phần trăm so với mục tiêu nếu các kỳ đạt tính 0, riêng những kỳ hụt thiếu 0,412 điểm. `candidate` tương ứng 6,67%, 0,014 và 0,217 điểm. `premium` không hụt ở mẫu này, kỳ thấp nhất đạt 98,822%. Các cận dưới một phía đã hiệu chỉnh cho xác suất đạt là 62,45%, 85,26% và 95,89%. `candidate` đạt 93,33% số kỳ quan sát nhưng chưa có đủ chứng cứ vượt mốc 90% với độ tin cậy đã đặt.

## Những mức phục vụ làm đổi lựa chọn

Lọc lịch theo bằng chứng về xác suất đạt. Trong số lịch còn lại, xem lịch có C trung bình thấp nhất. Mỗi dòng bắt đầu **ngay trên** trần của dòng trước, dòng đầu bắt đầu từ 0. Dấu bằng thuộc dòng có trần đó. Các phân số là giá trị chính xác, phần trăm chỉ để đọc nhanh.

| Lịch rẻ nhất đủ chứng cứ khi cầu giảm | Trần của khoảng | Phân số gốc |
|---|---:|---:|
| `simple` | 97,19383% | 4849/4989 |
| `candidate` | 97,82958% | 1217/1244 |
| `premium` | 99,04602% | 1765/1782 |
| `shield` | 99,48805% | 583/586 |
| `reserve` | 99,77108% | 2615/2621 |
| `state` | 99,82483% | 5129/5138 |

Ví dụ mức 97% giữ lịch cộng hai bó. Tăng lên 97,5% chuyển sang lịch thích nghi cũ. Mức 98% và 99% đều chọn `premium`. Đòi 99,9% thì không có lịch nào còn đủ chứng cứ. Các mốc là thống kê trên mẫu, không tự xác lập yêu cầu vận hành. Kết quả xếp chi phí trên toàn bộ các khoảng là mô tả sau khi đo.

**Thử sát ngưỡng.** Trần của `premium` là 1765/1782, tương ứng khoảng 99,04601571%. Nhập `--pct 99.04601` vẫn chọn `premium`. Nhập `--pct 99.04602` đã vượt trần thật, dù bằng số làm tròn trong bảng, nên chuyển sang `shield`.

Ở mốc 98%, tăng phí sửa mỗi lần từ 0 đến 2.000 nghìn vẫn giữ `premium` rẻ nhất trong các lịch đủ điều kiện. Nếu ngoại suy tuyến tính mà giữ nguyên lịch, điểm hòa với lịch cố định đủ điều kiện rẻ nhất `baseline` là khoảng 3.917,82 nghìn mỗi lần. Điểm này nằm **ngoài** khoảng phí đã đặt. Cộng phạt cuối hoặc chỉ dùng chi trực tiếp đều giữ các mốc chuyển lựa chọn trong tình huống giảm.

## Một tỷ lệ tốt có thể che thiếu quỹ cục bộ

Trong 150 kỳ cầu giảm, `premium` đạt mục tiêu toàn mạng cả 150. Tuy vậy, **100 kỳ có ít nhất một máy dưới 90%** và 15 kỳ có máy thiếu từ ba ngày trở lên. Không kỳ nào vừa đạt mức mạng vừa có trên 10% số máy dưới 90%. Các số đếm trên giải thích vì sao cần xem cả từng máy và tổng mạng.

| Khi cầu giảm | Máy dưới 90% | Máy thiếu ≥ 3 ngày | Máy-ngày thiếu | Tỷ lệ bình quân của 10% máy thấp nhất |
|---|---:|---:|---:|---:|
| `simple` | 6,65 | 0,72 | 42,45 | 90,25% |
| `candidate` | 4,81 | 0,49 | 34,80 | 91,58% |
| `premium` | 1,37 | 0,11 | 14,22 | 96,06% |

Các cột là trung bình mỗi kỳ. Một máy bị thiếu hai ngày đóng góp hai máy-ngày. Tỷ lệ toàn mạng nếu cộng toàn bộ bó trước khi chia là 99,484% với `premium`. Máy có cầu bằng 0 không vào chỉ số theo máy.

**Ca kiểm lại.** Hạt 2758185422088 là kỳ có F thấp nhất của `premium` khi cầu giảm. Mạng phục vụ 4.615/4.670 bó, vẫn có 27 máy-ngày thiếu và 5 máy dưới 90%. Máy mô phỏng số 114 phục vụ 40/51 bó, tương đương 78,43%, thiếu vào ngày 12 theo quy ước bắt đầu từ 0. Trong kỳ đó, `simple` chỉ đạt 96,70% và cần phục vụ thêm 61 bó để đạt ngưỡng. Ca này được chọn để giải thích một trường hợp xấu.

## Khi nào chưa thể chọn lịch?

| Tình huống với `premium` | F bình quân | Kỳ hụt 98% | Hụt bình quân, điểm % | Bó cần thêm để đạt mốc, bình quân | Máy dưới 90%, bình quân |
|---|---:|---:|---:|---:|---:|
| Cầu còn 40% | 99,487% | 0 | 0,000 | 0,00 | 1,37 |
| Cầu gốc | 96,261% | 147 | 1,742 | 216,39 | 16,71 |
| Từ 40% lên 160% | 87,332% | 150 | 10,668 | 1.279,43 | 94,19 |

**Cầu gốc.** Cả chín lịch đều thiếu bằng chứng đạt mức 98%. Ngay cả khi biết trước mọi nhu cầu từ sau bốn ngày khóa chung, 39/150 kỳ không thể đạt. Riêng lượng hụt đã phát sinh trong bốn ngày đầu đã khiến 36 kỳ mất khả năng đạt. Một hướng thử tiếp là thay thiết kế bốn ngày đầu đồng thời cho mọi lịch rồi đánh giá trên mẫu khác.

**Đảo pha.** Cầu bật tăng ngày 7 nhưng lịch ngày 7–9 buộc giống tình huống giảm. Trong tổng bình quân 1.516,62 bó thiếu của `premium`, riêng ba ngày đó mất 1.301,69 bó. Dù biết trước sau ngày 3, vẫn có 10/150 kỳ không thể đạt 98%. `reserve` cho F bình quân tốt nhất trong chín lịch với 90,589% và C thấp nhất 56.995,62 nghìn, song cả 150 kỳ đều dưới 98%. Nếu được biết trước từ ngày 0 và tự chọn lại cả lịch đầu, cận cho thấy cả 150 kỳ ở mỗi tình huống đều có thể đạt 98% trên lý thuyết. Bộ lập lịch thực nghiệm không biết trước.

**Phạt cuối có thể đảo kết luận.** Khi đảo pha, chỉ cập nhật tồn `state` tốn 60.591,37 nghìn, thấp hơn lịch thích nghi cũ `candidate` ở 61.892,69. Nếu cộng phạt tồn cuối, hai chi phí thành 65.825,93 và 63.939,65. Thứ tự đổi dù lịch và lượng phục vụ giữ nguyên. Cả hai không đạt điều kiện phục vụ.

[Chi tiết theo hạt](evaluation.csv) · [Các cận và dấu vân tay](evaluation_prefix.csv) · [Thiếu và số chuyến theo ngày](evaluation_days.csv) · [Số đo tài nguyên](evaluation_resources.json)

## Chạy lại và đổi ngưỡng

Từ gốc kho, dùng .venv với [các phiên bản đã khóa](../../requirements.lock). `compare` chỉ đọc bảng đánh giá. Thêm `--seed` sẽ tái tạo riêng kỳ đó để xem năm máy có tỷ lệ thấp nhất sau khi chấm. Có thể đổi `--pct` từ 0 đến 100, `--fee` từ 0 đến 2.000 và `--terminal` từ 0 đến 60. Phí và phạt tính bằng nghìn đồng. Không đưa số liệu bên ngoài vào.

```powershell
$py = ".venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
& $py -B -m research.service_level.compare --scenario shift --pct 98
& $py -B -m research.service_level.compare --scenario shift --pct 99.9
& $py -B -m research.service_level.compare --scenario reversal --pct 98 --terminal 12
& $py -B -m research.service_level.compare --seed 2758185422088 --method premium
```

Dựng một kỳ với toàn bộ quyết định, các lần sửa, dấu vết và nhật ký thiếu theo máy. `--out` chỉ nhận đường dẫn mới. `audit` trả mã 0 nếu sổ khớp, mã 1 nếu phát hiện sai. Tệp mẫu có thể xem bằng trình đọc JSON. Trong `machine.premium.short_days_mask`, bit thứ t bằng 1 khi máy đó thiếu thật trong ngày t.

```powershell
& $py -B -m research.service_level run --seed 2286987179293 --scenario shift --out research/service_level/first.json
& $py -B -m research.service_level audit research/service_level/first.json
& $py -B -m pytest research/service_level -q -p no:cacheprovider
& $py -B -m research.service_level study --phase development --check
& $py -B -m research.service_level study --phase evaluation --check
```

Từng lệnh `study --check` chạy lại thuật toán, đối chiếu hồ sơ đầy đủ theo SHA-256 rồi so bốn tệp xác định sau chuẩn hóa xuống dòng. Kết quả số thực có thể khác chút giữa nền tảng hoặc phiên bản thư viện, làm đổi dấu băm. Không tạo lại tệp khóa. Lượt ghi đánh giá mất 330,04 giây tính từ khi bắt đầu vòng thử đến lúc dựng xong nội dung bảng, 126,20 MiB bộ nhớ làm việc đỉnh của tiến trình. [Biên bản và giới hạn kiểm chứng](HANDOFF.md).

