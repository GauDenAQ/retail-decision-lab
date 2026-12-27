# P06 · Khi tín hiệu vừa đúng mà kỳ sau lại đảo chiều

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**RDL-79 giảm thiệt hại lớn so với lịch phẳng khi đảo chiều, nhưng lịch phẳng vẫn có lãi trung bình cao hơn trong tình huống đó.** Trên 30 hạt phát triển, trung bình ba mức hụt nặng nhất giảm từ 16,479 triệu đồng ở lõi cũ xuống 0,498 triệu đồng. Đổi lại, khi sức mua yếu kéo dài, việc bám sát lịch phẳng làm mất cơ hội dừng. Chưa đề xuất đổi chính sách trên mọi thị trường.

Đây là nghiên cứu phát triển **hậu kiểm** sau [RDL-56](../cashback_cycles/README.md) và [phản biện RDL-72](../../quality/cashback_review/README.md). Đã biết các ca thua cũ. [Giao thức RDL-79](PROTOCOL.md) chốt trước lượt tính mới, giữ đúng 5101–5130, không dùng tập xác nhận. [Phép so thêm với lịch tĩnh](EXTRA.md) chỉ được đặt sau khi xem kết quả mới. Không sử dụng dữ liệu thật.

## Cách chạy

Từ gốc kho với môi trường sẵn có theo [requirements.lock](../../requirements.lock).

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -B -m research.cashback_revision.cli run 5107 reversal
.venv/Scripts/python.exe -B -m research.cashback_revision.cli verify
.venv/Scripts/python.exe -B -m research.cashback_revision.extra
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider research/cashback_revision
```

`run` xuất JSON sau khi kiểm. Với PowerShell 7, nối `| ConvertFrom-Json -AsHashtable` để đọc khóa rỗng ở gốc cây. `verify` đọc và kiểm lại mọi tệp phát triển chính. `extra` kiểm phụ lục. Nếu cần dựng lại cả lô, dùng `.venv/Scripts/python.exe -B -m research.cashback_revision.cli create rerun` rồi `.venv/Scripts/python.exe -B -m research.cashback_revision.cli verify rerun`. Thư mục phải là tên con mới. CLI trả 0 khi thành công, 1 khi kiểm sai hoặc không ghi được, 2 khi sai cú pháp. Không ghi đè thư mục cũ.

[API](api.py) cung cấp `run(seed, scenario)` và `audit(record)`. Lệnh nghiên cứu giới hạn ở hạt phát triển. Một hồ sơ chứa bốn chỉ số luật trong `decisions`, toàn cây `policies`, các điều khoản `menu` theo thứ tự ngưỡng VND, tỷ lệ điểm cơ bản và trần VND. `signals` dùng 0 mạnh, 1 yếu, 2 sóng trả hàng. `score` là lợi nhuận VND nguyên sau quyết toán, cao hơn tốt hơn, `violations` đếm vi phạm cứng. Bộ chấm từ chối hồ sơ sai. Các chỉ tiêu `*_vnd` là đồng, `*_count` đếm giao dịch hoặc hóa đơn theo tên trường, `active_cycles` đếm kỳ có hứa, `at_cap` đếm lượt thẻ chạm trần và `adjusted_count` đếm lượt thẻ bị điều chỉnh.

## Phương pháp

Giữ bộ sinh, điều khoản, lưới, hành vi chuyển ví, hủy sớm và muộn theo [giao thức gốc](../cashback_cycles/PROTOCOL.md) và [phương pháp gốc](../cashback_cycles/METHODS.md). Mỗi nhóm 1.000 thẻ nhận cùng luật ở đầu từng kỳ. Quyết định được lập trước khi mở đường chấm, đầu vào của [plan](policy.py) chỉ gồm các biến công khai. Tín hiệu ngoại sinh đến cuối kỳ. Ở đầu kỳ thứ t chỉ xem t−1 tín hiệu trước đó. Kỳ 1 và 3 có thể kéo một hóa đơn từ kỳ tiếp theo. Khi tắt kỳ sau vẫn phải khấu trừ hóa đơn đó và xử lý hoàn đơn muộn.

**Tại sao chia cặp kỳ?** Hóa đơn dồn không đi qua ranh giới kỳ 2 sang 3. Trả hàng muộn được tính về luật và lợi nhuận kỳ gốc. Dành cho mỗi cặp một quỹ riêng 70.000 đồng/thẻ giúp xét chiến lược của từng cặp độc lập khi đã biết lịch sử tín hiệu. Đây là ràng buộc bổ sung, có thể bỏ lỡ cơ hội chuyển quỹ giữa hai cặp. Đối chứng `split` đo ảnh hưởng khi chỉ chia quỹ mà bỏ giới hạn thiệt.

Gọi R(i,j,a,b) là lãi dự báo của cặp kỳ có trạng thái i, j và hai hành động a, b. Lãi sau phải trừ hóa đơn đã được mua sớm theo a. Gọi f là luật phẳng hiệu chỉnh của [P06](../../projects/P06/model.py). Chỉ nhận cặp khi tổng hai trần không quá 70.000 đồng/thẻ và

$$
\min_{i,j}\{ R(i,j,a,b)-R(i,j,f,f)\}\ge -B.
$$

B = 1.000.000 đồng mỗi cặp cho cả nhóm, tương đương 1.000 đồng mỗi thẻ theo quy mô nhóm. Đây là giả định mức chấp nhận thiệt, không phải hạn mức cho từng cá nhân. Xét mọi cặp trạng thái, kể cả các chuyển tiếp ít khả năng. Luật (f,f) luôn khả thi. Mọi phản ứng đều phải thỏa điều kiện này, kể cả ở nhánh chưa đi. Cộng hai bất đẳng thức được cận −2B trên **bảng dự báo** cho cả kỳ thử. Quỹ cam kết 140 triệu đồng là giới hạn cứng trên mọi đường, không tái cấp quỹ từ phần thu hồi. Chi phí vận hành trừ riêng.

Với tiền tố h dài 0 hoặc 2, đặt w(i,j,s) bằng khối lượng đồng thời của h, hai trạng thái trong khối và tín hiệu s giữa chúng, dưới mô hình cơ sở. Với mỗi a, chọn b hợp lệ tốt nhất **riêng cho từng s**, rồi chọn a có tổng lớn nhất

$$
\max_a\ \sum_s \max_{b\text{ hợp lệ với }a}\ \sum_{i,j}w(i,j,s)R(i,j,a,b).
$$

Ba nhánh loại trừ nhau. Không chọn a sau khi biết s. Tín hiệu không tùy thuộc quyết định, nên giá trị khối sau khi đã tối ưu độc lập với lựa chọn trong khối trước. Công thức đạt cực đại trên tập lịch chia quỹ có ràng buộc đã định. Nếu cho phép chuyển quỹ, thay đổi xác suất phản hồi theo hành động hay kéo hóa đơn qua hai khối thì lập luận không còn đủ. Khi hòa, ưu tiên trần, ngưỡng rồi tỷ lệ thấp.

[policy.py](policy.py) tính mẫu đại diện bằng phép đảo chữ số nguyên và giữ lợi nhuận nhân đôi vì mỗi thẻ có hai bản đại diện. `safeguards.min_delta_x2_vnd` bằng hai lần hiệu tệ nhất của một khối trên mọi trạng thái và tiền tố. Khối lượng Bayes dùng mẫu số chung 10 × 4.000^(|h|+1), nhân với tiền bằng số nguyên Python để tránh tràn 64 bit. Các khoản thanh toán thực tế vẫn tính tròn xuống từng thẻ mỗi kỳ như cũ. Với Z trạng thái, M luật và n thẻ, phần lập bảng hai kỳ bằng phép nhân ma trận tốn O(Z²M²n) thời gian và O(ZMn + Z²M²) bộ nhớ. Với S tín hiệu, có 1+S² gốc khối, mỗi gốc xét tối đa SM²Z² phép nhân cộng. Đây là chi phí phần mới, chưa kể việc chạy đối chứng cũ.

## Kết quả phát triển

Đơn vị trong các bảng tiền là triệu đồng cho 1.000 thẻ qua bốn kỳ đã xử lý trả hàng muộn. Mỗi cột gồm 30 hạt ghép cặp. Các kịch bản cùng một hạt không độc lập.

| Luật | Cơ sở | Sóng hoàn đơn | Đảo chiều | Trạng thái độc lập |
|---|---:|---:|---:|---:|
| Không mở, none | 0 | 0 | 0 | 0 |
| Phẳng 1%, baseline | −63,338 | −64,184 | −64,233 | −62,581 |
| Phẳng hiệu chỉnh, reference | 10,803 | −1,520 | 11,673 | 12,222 |
| Mở đầu và mở tiếp khi tín hiệu mạnh, simple | 11,994 | 1,592 | 0,001 | 6,281 |
| Bayes toàn quỹ RDL-56, legacy | 12,949 | 0,143 | 6,900 | 11,014 |
| **Giới hạn 1 triệu mỗi khối, candidate** | **11,035** | **−0,982** | **11,474** | **12,247** |
| Giới hạn 0, strict | 10,803 | −1,520 | 11,673 | 12,222 |
| Giới hạn 4 triệu, loose | 11,588 | −0,269 | 10,361 | 11,902 |
| Chỉ chia quỹ, split | 12,724 | 0,178 | 7,109 | 11,101 |

### Tiêu chí chính khi đảo chiều

Sắp 30 hiệu so với reference theo thứ tự tăng và lấy trung bình ba hiệu thấp nhất. Cột lãi tuyệt đối lấy ba **lợi nhuận** thấp nhất, không trừ đối chứng. Hai danh sách có thể thuộc các hạt khác nhau.

| Phương pháp | Ba hiệu thấp nhất, bình quân | Ba lãi thấp nhất, bình quân | Số hạt lỗ | Số hạt kém phẳng trên 5 triệu |
|---|---:|---:|---:|---:|
| reference | 0 | +7,146 | 0 | 0 |
| legacy | −16,479 | −5,858 | 8 | 12 |
| candidate | −0,498 | +6,910 | 0 | 0 |
| strict | 0 | +7,146 | 0 | 0 |
| loose | −4,639 | +3,255 | 0 | 1 |
| split | −16,463 | −5,914 | 7 | 11 |

Kiểm tay từ [các cặp](development/pairs.json). Ba hiệu thấp nhất ở lõi cũ là −17.668.437, −16.578.277, −15.190.165 đồng. Ở phương án mới là −561.148, −518.702, −413.894 đồng. Lấy hiệu hai trung bình được **+15.981.045 đồng**. Đây là mức cải thiện đuôi trên dãy phát triển, không phải lợi nhuận tăng thêm trung bình. Cải thiện so với legacy bình quân trên cả 30 hạt là 4.573.883 đồng, trung vị 0, thắng/hòa/thua 13/16/1. Với B = 0 mọi cây đều trùng lịch phẳng. Kết quả split cho thấy riêng việc chia quỹ chưa đủ giảm thiệt hại lớn.

### Hiệu ứng trung bình và các trường hợp thua

| Thị trường | So với phẳng hiệu chỉnh | Khoảng t 95% mô tả | Thắng/hòa/thua | So với legacy |
|---|---:|---:|---:|---:|
| base | +0,232 | [+0,065, +0,399] | 19/2/9 | −1,914 |
| shift | +0,538 | [+0,406, +0,670] | 27/1/2 | −1,125 |
| reversal | −0,199 | [−0,258, −0,141] | 1/3/26 | +4,574 |
| iid | +0,025 | [−0,124, +0,174] | 15/2/13 | +1,233 |

Khoảng t ghép cặp có 29 bậc tự do, không hiệu chỉnh việc lựa chọn câu hỏi sau RDL-72. Không dùng khoảng này để tuyên bố xác nhận. Xem [report.json](development/report.json) để tra P10 nội suy tuyến tính, độ lệch chuẩn, cực trị và mọi so sánh.

- **5107 đảo chiều.** Tín hiệu yếu, mạnh, yếu, mạnh đều đúng về kỳ vừa đóng. Cây cũ lỗ 9.821.577 đồng. Phương án mới lãi 7.642.461 đồng, vẫn kém lịch phẳng 204.399 đồng.
- **5118 đảo chiều.** Lõi cũ bỏ kỳ cuối. Phương án mới tiếp tục hứa và lãi 14.093.831 đồng, kém lõi cũ 3.880.403 đồng.
- **5125 cơ sở.** Tín hiệu yếu kéo dài. Cây cũ chỉ mở kỳ đầu, lỗ 5.259.740 đồng. Phương án mới mở cả bốn và lỗ 21.026.888 đồng. Trung bình ba lãi thấp nhất ở base cũng xấu hơn, từ −10,126 xuống −19,195 triệu. Giới hạn hụt so với một lịch có thể lỗ không bảo vệ mức lãi tuyệt đối.
- **Sóng hoàn đơn.** Phương án mới thua simple cả 30 hạt, bình quân 2,574 triệu và lỗ 16 hạt. Nếu quan tâm chống thua lỗ tuyệt đối trong tình huống này, cần xem cả không mở và quy tắc dừng sớm.

### Độ nhạy và phụ lục sau khi xem kết quả

Giữ nhiễu thẻ, cộng tối đa 81 đường thị trường × 27 tín hiệu có ích mỗi nhóm, trọng số nguyên mẫu số 640.000.000.000. Không nhân cỡ mẫu thống kê lên theo số đường. Hiệu lãi kỳ vọng có điều kiện so với phẳng như sau.

| Cơ chế | legacy | candidate |
|---|---:|---:|
| base | +1,021 | +0,188 |
| base báo đúng kỳ trước | +1,761 | +0,242 |
| base báo độc lập với thị trường | −1,611 | +0,024 |
| shift | +1,634 | +0,570 |
| reversal | −3,372 | −0,209 |
| reversal báo đúng kỳ trước | −3,677 | −0,285 |
| iid | −1,610 | +0,025 |

Báo đúng hơn vẫn có thể làm xấu đi kết quả khi niềm tin về kỳ sau sai. Trong mọi đường chấm với nhiễu thẻ đã giữ, mức hụt tệ nhất của ứng viên là 1.185.455 đồng ở hạt 5113, bốn kỳ đều mạnh nhưng ba tín hiệu đầu yếu. Chưa thấy đường nào vượt cận 2 triệu, song đây không phải bảo đảm cho nhiễu ngoài tập. Nếu sai số lãi của **mỗi** cặp hành động trên một khối có độ lớn tối đa ε, thì cận cả bốn kỳ chỉ còn −2B−4ε vì lãi của cả lịch chọn và lịch phẳng đều có thể sai.

Trên mọi nhánh, ứng viên chỉ dùng ngưỡng 0 hoặc 1 triệu, cùng tỷ lệ 25 điểm và trần 35 nghìn đồng. Cả 30 đầu vào đều có ít nhất một kỳ thay đổi theo lịch sử tín hiệu. [Chẩn đoán bổ sung](extra.json) cho thấy so với lặp ngưỡng 1 triệu, ứng viên hơn trung bình 127.111 đồng trên base nhưng khoảng mô tả từ −3.359 đến +257.582 đồng và trung vị bằng 0. Khi đảo chiều, ứng viên kém luật đó 193.543 đồng, kém lịch tĩnh tối ưu RDL-56 khoảng 223.762 đồng. Chưa đủ căn cứ để trả phí lấy tín hiệu dựa vào số liệu này.

## Kiểm điểm và kiểm toán

Không đổi hàm lợi nhuận của các đối chứng. Đối chiếu chính xác với [kho quyết định cũ](../cashback_cycles/development/records.jsonl.gz) cho cả năm phương pháp kế thừa. Lãi cuối bằng biên thu từ chuyển ví còn hiệu lực trừ quyền thưởng cuối, phần không thu lại và chi vận hành. Không tính dồn là tăng thêm. `flows_vnd` ghi lãi tạm kỳ t cộng điều chỉnh kỳ t−1. Mốc 5 chỉ ghi điều chỉnh cuối. Đây là lịch hạch toán mô phỏng. `recoveries` là riêng khoản thu lại đã tính trong điều chỉnh, không cộng lần thứ hai.

Ví dụ 5109 shift. Tổng lãi tạm của ứng viên dương 474.830 đồng. Mốc cuối có truy thu 1.971.970 đồng nhưng sau khi giảm biên thu và trừ phí, điều chỉnh ròng là −690.272 đồng. Tổng năm mốc là 124.916 − 458.410 − 554.869 − 615.818 − 690.272 = −2.194.453 đồng. Đối chiếu theo quyền lợi cũng ra 23.967.074 − 20.984.272 − 2.053.975 − 3.123.280 = −2.194.453 đồng.

[audit.py](audit.py) dùng sổ ma trận độc lập và bộ cộng đường của [RDL-72](../../quality/cashback_review/README.md). Dựng lại dữ liệu, V1, cây cũ và mọi phản ứng tối ưu của chính sách mới theo cách riêng. Kiểm cả 40 nút mỗi cây, hạn mức mọi đường, lựa chọn theo tiền tố, từng sao kê và mốc điều chỉnh. Sửa nhánh 222 chưa đi rồi băm lại bị từ chối. Kiểm toán không gọi `run`, `plan`, `choose` hay sổ chấm chính. [study.py](study.py) so hai phép hạch toán cả trên đường điều kiện. [Bộ kiểm thử](test_cashback_revision.py) vét đủ 81 lịch mỗi gốc trên bảng ba luật nhỏ, thử hòa, chênh nửa đồng, số lớn, mất dữ liệu và sai điểm.

[Khóa nguồn](development/source.json) chuẩn hóa CRLF thành LF, giữ byte gốc với gzip. [Manifest](development/manifest.json) gắn các kết quả với lượt tạo. Đây là kiểm nhất quán nội bộ, không phải chữ ký, bảo chứng thời gian hoặc cơ chế chống thay toàn bộ mã cùng bằng chứng. [Biên bản](HANDOFF.md) ghi môi trường và phạm vi đã chạy.
