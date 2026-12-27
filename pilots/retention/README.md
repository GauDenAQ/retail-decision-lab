# RDL-29 · Thử nhỏ có tránh được lỗ khi mở rộng hỗ trợ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Thử nhỏ giúp phát hiện suy giảm đã có từ trước, nhưng không dự báo được cú đảo chiều ngay sau thử.** Ở kịch bản suy giảm kéo dài, quy tắc dùng cận dưới 95% đã dừng mở rộng 30/30 lần, giảm lỗ trung bình 9.887,62 nghìn đồng so với làm ngay. Riêng đợt thử vẫn lỗ 1.126,74 nghìn và có trung bình 76,17 liên hệ làm giảm khả năng duy trì hoạt động. Khi hiệu quả đảo chiều sau thử, quy tắc mở nhầm 22/30 lần.

Đây là bài nghiên cứu khám phá trên người giả lập, tách riêng khỏi [P10](../../projects/P10/README.md) và [RDL-25](../../studies/retention/README.md). Mục đích là kiểm tra điều kiện thất bại của một quy tắc quyết định trong mô phỏng. Chưa có bằng chứng về tính an toàn, hiệu quả hay mức phí thực tế. Không áp dụng cho người thật.

[Giao thức đã chốt](PROTOCOL.md) · [Phương pháp](METHODS.md) · [Kết quả tổng hợp](summary.json) · [720 dòng theo hạt](by_seed.csv) · [Sổ nguồn](sources.csv)

## Hai đợt độc lập, một lần xem kết quả

Mỗi hạt trong 4101–4130 sinh lịch sử gồm 7.200 người, sau đó sinh hai quần thể độc lập. Không dùng dữ liệu xác nhận. Mỗi người trong một đợt có thể nhận hướng dẫn số ngày 1, hẹn hỗ trợ ngày 7 hoặc không nhận gì. Bộ học DR của RDL-25 chỉ dùng lịch sử đã có nhãn. Nó xếp theo lãi dự báo sau phí 5 nghìn đồng một liên hệ. Mọi quy tắc dùng cùng danh sách tiềm năng dưới ngân sách riêng từng đợt.

1. **Ngày 0.** Trong 2.000 hồ sơ đầu, lấy danh sách tối đa 260 người theo chính sách đã cố định. Mọi người thuộc danh sách này đi vào thí điểm. Ghép cặp trong từng tầng theo độ quen kênh số và hỗ trợ dự kiến. Một người nhận hỗ trợ, một người đối chứng, ngẫu nhiên với xác suất bằng nhau. Người lẻ có đồng xu riêng.
2. **Cuối ngày 95.** Xem một lần sau khi đủ nhãn. Thành công là duy trì hoạt động ở cả ngày 60 và 90. Quy tắc chỉ nhận phân công, dự báo trước thử, nhãn thực sự quan sát và thời điểm nhãn đến. Mọi quy tắc thử dùng lại cùng lần ngẫu nhiên hóa.
3. **Ngày 96.** Xét đợt sau gồm 10.000 người khác, tối đa 1.300 hỗ trợ. Mở toàn bộ, từng nhóm hoặc giữ đóng theo quy tắc. Không chuyển quỹ giữa các đợt, không lấp chỗ trống của nhóm đã dừng. Đo tiếp 90 ngày.

Khi làm ngay, hỗ trợ toàn danh sách của cả hai đợt, không đợi tín hiệu thí điểm. Khi không làm, cả hai đợt bằng 0. Các mốc đến của quần thể giống nhau giữa các cách. Mô phỏng chưa định giá độ trễ, chiết khấu hay khả năng điều phối lại quỹ chưa sử dụng.

## Kết quả theo quy tắc

Đơn vị tiền trong toàn bộ báo cáo là **nghìn đồng**, tính cho hai đợt gộp trong một lượt mô phỏng. Mỗi ô là lãi tăng thêm kỳ vọng theo phản thực của bộ sinh sau phí, trung bình 30 hạt. Hai chế độ ổn định và đảo sau thử có thí điểm giống hệt nhau. Các cột dùng lại hạt và không được xem là 120 lần độc lập.

| Quy tắc | Ổn định | Suy giảm kéo dài | Đảo sau thử | Chỉ nhóm ít quen số suy giảm |
|---|---:|---:|---:|---:|
| Không làm, `none` | 0 | 0 | 0 | 0 |
| Làm ngay, `immediate` | 30.660,97 | −11.014,36 | −4.066,37 | 15.130,31 |
| Mở khi ước lượng lãi dương, `point` | 26.852,16 | −2.328,49 | −6.720,21 | 10.815,99 |
| Cận dưới chuẩn 95%, `lower95` | 20.943,48 | −1.126,74 | −4.498,99 | 3.360,98 |
| Cận dưới Hoeffding 95%, `bounded95` | 2.343,32 | −1.126,74 | 2.343,32 | 1.049,22 |
| Xét lãi và duy trì từng nhóm, `group` | 9.257,75 | −1.126,74 | 370,11 | 7.781,25 |

Cột ổn định giữ nguyên cơ chế tác động, nhưng nhiễu và người trong hai đợt khác nhau. Cột suy giảm hạ log-odds của hai hỗ trợ đi 0,8 ở cả hai đợt. Cột đảo sau thử chỉ hạ ở đợt sau. Cột cuối hạ 1,2 ở cả hai đợt cho người có độ quen số dưới 0,5. Nhánh không hỗ trợ giữ nguyên. Đây là các cú sốc đặt trước để tìm giới hạn của mô hình, không phải tần suất đã đo.

### Bao nhiêu lượt mở ít nhất một nhóm?

| Quy tắc có thử | Ổn định | Suy giảm kéo dài | Đảo sau thử | Suy giảm theo nhóm |
|---|---:|---:|---:|---:|
| Điểm ước lượng | 29/30 | 4/30 | 29/30 | 24/30 |
| Cận dưới chuẩn | 22/30 | 0/30 | 22/30 | 5/30 |
| Cận Hoeffding | 0/30 | 0/30 | 0/30 | 0/30 |
| Cận riêng theo nhóm | 11/30 | 0/30 | 11/30 | 10/30 |

Cận Hoeffding không mở lần nào. Lãi ở cột đảo sau thử của quy tắc này đến hoàn toàn từ đợt đầu. Cận quá rộng cũng bỏ qua cả 30 cơ hội có lãi khi ổn định. Trong kịch bản đảo sau thử, **tất cả** lượt mở của mọi quy tắc đều lỗ ở riêng đợt sau.

**Phản ví dụ, hạt 4101.** Lãi ước lượng thí điểm là 21,49 trên mỗi người dự kiến hỗ trợ, cận dưới chuẩn 6,86. Quy tắc mở trong cả hai chế độ không phân biệt được ở ngày 95. Nếu ổn định, đợt sau lãi 28.237,42 và tổng lãi 30.730,83. Nếu đảo sau thử, đợt sau lỗ 7.441,17 và tổng lỗ 4.947,75. Cùng thông tin đầu vào buộc một quy tắc tất định có cùng quyết định. Khoảng tin cậy ở đợt đầu không giới hạn được biến động chưa quan sát ở đợt sau.

## Giá của việc học

Mỗi thí điểm có 260 người, trung bình 130,10 nhận hỗ trợ. Phí quản lý 120 cộng 0,5 mỗi người được phân công, kể cả đối chứng, thành 250. Phí liên hệ trung bình 650,50. Tổng chi thí điểm 900,50 kể cả khi dừng. Lợi ích bỏ lỡ của nhóm đối chứng được thể hiện qua so sánh với làm ngay, không trừ thêm lần nữa.

Bảng này tách hai đợt của `lower95`. Cột hại đếm số liên hệ làm giảm xác suất hoạt động. Cột mất đếm số trường hợp chuyển từ còn hoạt động sang không hoạt động khi ghép hai kết quả mô phỏng cùng một biến ngẫu nhiên. Cả hai đều cần thông tin ẩn, không quan sát được trên một cá nhân chỉ nhận một phân công.

| Chế độ | Lãi thí điểm | Hại khi thử | Mất khi thử | Lãi đợt sau | Hại đợt sau | Mất đợt sau |
|---|---:|---:|---:|---:|---:|---:|
| Ổn định | 2.343,32 | 0,07 | 0 | 18.600,15 | 0,90 | 0 |
| Suy giảm kéo dài | −1.126,74 | 76,17 | 4,83 | 0 | 0 | 0 |
| Đảo sau thử | 2.343,32 | 0,07 | 0 | −6.842,31 | 567,07 | 34,73 |
| Suy giảm theo nhóm | 1.049,22 | 28,67 | 3,70 | 2.311,76 | 38,83 | 5,77 |

Khi suy giảm kéo dài, làm ngay gây trung bình 923,40 liên hệ có tác động âm. Thí điểm với `lower95` giảm số đó còn 76,17 nhưng vẫn lỗ ở cả 30 lượt so với không làm. Khi ổn định, làm ngay hơn `lower95` trung bình 9.717,50. Chênh này gồm 2.843,125 ở đợt đầu và khoảng 6.874,374 do bỏ lỡ cơ hội ở đợt sau.

### So chính theo cặp, cận dưới chuẩn trừ làm ngay

Trừ trong từng hạt, rồi tính khoảng t hai phía 95% trên 30 chênh. Đây là khoảng mô tả biến động theo bộ sinh. Nó khác cận một phía dùng cho quyết định trong từng thí điểm.

| Chế độ | Trung bình | Độ lệch chuẩn | Trung vị | Phân vị 10% | Nhỏ nhất / lớn nhất | Thắng / hòa / thua | Khoảng 95% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ổn định | −9.717,50 | 11.712,42 | −3.014,45 | −28.506,52 | −34.047,27 / −2.350,00 | 0 / 0 / 30 | −14.090,99 đến −5.344,01 |
| Suy giảm kéo dài | 9.887,62 | 3.266,75 | 9.901,05 | 6.403,79 | 3.767,79 / 17.408,00 | 30 / 0 / 0 | 8.667,80 đến 11.107,45 |
| Đảo sau thử | −432,62 | 4.552,50 | −2.714,13 | −3.130,92 | −3.211,06 / 13.913,37 | 8 / 0 / 22 | −2.132,55 đến 1.267,31 |
| Suy giảm theo nhóm | −11.769,33 | 5.682,72 | −13.558,34 | −17.774,86 | −19.521,93 / −1.104,33 | 0 / 0 / 30 | −13.891,30 đến −9.647,37 |

## Ai bị bỏ qua hoặc bị hại?

**Sai lệch chọn người so sánh.** Xét riêng đợt thử, tính chênh lệch duy trì hoạt động theo điểm phần trăm. Cột so sai lấy người nhận hỗ trợ trừ người đủ điều kiện nhưng bị loại khỏi danh sách ưu tiên. Cột ngẫu nhiên hóa dùng đúng chỉ định thử và dự báo trước thử. Hai cột cuối là căn sai số bình phương trung bình so với tác động trên người trong danh sách.

| Chế độ | Tác động ẩn | So sai | Ngẫu nhiên hóa | Sai số so sai | Sai số ngẫu nhiên hóa |
|---|---:|---:|---:|---:|---:|
| Ổn định hoặc đảo sau thử | 16,65 | 28,28 | 16,09 | 12,42 | 5,36 |
| Suy giảm kéo dài | −0,60 | 10,65 | −1,55 | 12,32 | 5,67 |
| Suy giảm theo nhóm | 10,81 | 22,34 | 10,14 | 12,44 | 5,53 |

Thay nhóm đối chứng bằng người bị loại làm đảo dấu khi suy giảm kéo dài. Ngẫu nhiên hóa nhận diện hiệu ứng trung bình **trong danh sách đã chọn**, chưa trả lời cho người ngoài danh sách hoặc người ở kỳ khác.

**Rủi ro tập trung.** Khi chỉ nhóm ít quen số suy giảm, làm ngay vẫn lãi tổng cộng. Trong riêng đợt sau, 8.500 trên 8.762 người ít quen số được liên hệ chịu tác động âm, tức 97,01%. Tương ứng ở nhóm còn lại là 18 trên 30.238. Quy tắc `lower95` vẫn mở cả hai nhóm 5 lần, có 1.163 trong 1.206 liên hệ nhóm ít quen số chịu tác động âm.

Quy tắc `group` dừng nhóm ít quen số trong cả 30 lượt ở chế độ này. Nó cũng bỏ lỡ 20 lượt có lãi của nhóm còn lại. Khi ổn định, nó chỉ mở nhóm ít quen số 1 lần trong 30 lượt. Lấy cận quá rộng có thể hạn chế tiếp cận của nhóm nhỏ ngay cả khi tác động dương. Riêng thí điểm ban đầu đã có 860/880 liên hệ tác động âm và 111 trường hợp mất hoạt động trong nhóm ít quen số ở chế độ bất lợi. Các số đếm ở đây gộp 30 hạt của từng chế độ. Độ quen số là biến mô phỏng dùng để dò bất cân xứng, không phải phân loại pháp lý hay thông tin về một nhóm người thật.

## Kiểm thêm tại điểm hòa vốn

Phép thử này được bổ sung **sau lượt đầu tiên**, trước khi tổng hợp 30 hạt. Nó giữ nguyên danh sách và dự báo, gán xác suất duy trì khi không hỗ trợ bằng 0,4 và tăng đúng $5/m$ nếu hỗ trợ, với $m$ là biên lợi ích từng người. Như vậy lãi ròng của từng can thiệp bằng 0 trước phí quản lý. Mỗi hạt có thêm 64 lần phân công và sinh nhãn độc lập có điều kiện trên cùng danh sách. Không dùng phép thử này để đổi ngưỡng.

| Cách xét mở | Lượt mở ít nhất một nhóm / 1.920 | Tỷ lệ | Khoảng t 95% trên 30 tỷ lệ theo hạt |
|---|---:|---:|---:|
| Điểm ước lượng | 986 | 51,35% | 49,60% đến 53,11% |
| Cận dưới chuẩn | 102 | 5,31% | 4,37% đến 6,25% |
| Cận Hoeffding | 0 | 0% | Mẫu hằng, không suy luận t |
| Cận riêng theo nhóm | 63 | 3,28% | 2,42% đến 4,14% |

Không quan sát thấy lần mở nào ở quy tắc Hoeffding chưa chứng minh xác suất mở sai bằng 0. Tỷ lệ 5,31% của cận chuẩn chỉ là một kiểm tra trong cấu hình hòa vốn cụ thể. Độ bao phủ trên mọi phân phối chưa được chứng minh.

## Tái lập từ thư mục gốc

```powershell
.\.venv\Scripts\python.exe -B -m pytest pilots/retention -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m pilots.retention.development
.\.venv\Scripts\python.exe -B -c "import lab, json; from pilots.retention import api; r=api.run(4101); print(r['notice']); print(r['scenarios']['stable']['gate']); print(api.audit(json.loads(json.dumps(r,allow_nan=False))))"
```

Lệnh hai phát lại từng hạt rồi kiểm [JSON tổng hợp](summary.json) và [CSV](by_seed.csv) với kết quả đã ghi. Lệnh cuối in bằng chứng một lần xem và `[]` nếu kiểm nghiệm không phát hiện lỗi. [Bộ kiểm](validator.py) đối chiếu hệ số, danh sách, phân công, nhãn, chi phí, kết quả nhóm và quy tắc mở. [Kiểm thử](test_pilot.py) sửa có chủ đích nhiều trường và thay đợt sau để xác minh việc tách thông tin. Biến `observed_backfire` trong CSV là kết quả ghép hai phản thực của mô phỏng, bằng tổng hai cột `realized_backfire` theo đợt. Không thể quan sát trực tiếp biến này trong một thử nghiệm chỉ có một nhãn mỗi người.

**Bài tự kiểm.** Chứng minh không thể phân biệt hai chế độ ổn định và đảo sau thử chỉ từ sổ ngày 95. Tự tạo một ví dụ tổng lãi dương nhưng một nhóm bị hại. Trên dữ liệu giả, so sánh hai quy tắc khi tính thêm chi phí chậm trễ. Chấm 30 điểm cho lập luận thông tin, 25 điểm cho ví dụ số có hai nhóm, 25 điểm cho sổ chi phí không trừ hai lần và 20 điểm cho kiểm thử bất biến.
