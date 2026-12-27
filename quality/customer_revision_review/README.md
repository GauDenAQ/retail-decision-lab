# RDL-87 · Kiểm chéo P05 và P11 sau sửa

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Cập nhật sau sửa** · [Bộ kiểm RDL-94](../../research/customer_revision/rdl94/README.md) thay điểm gọi kiểm dòng tiền trong thử nghiệm này. Đã ghim cả hai khóa nguồn và chạy nguyên các ca từ chối trên bộ mới. Bốn phép thử riêng còn xác nhận đích danh bộ cũ chấp nhận cả bốn đột biến. Lần chạy ghép của Leader trên Windows 3.10.7 có 90 ca đạt, gồm cả P05, P06 và P11.

## Biên bản gốc trước khi sửa

**Chưa đề nghị nhận toàn bộ RDL-77.** P11 còn một sai lệch giữa cam kết kiểm chính xác dòng tiền nguyên và cách kiểm bốn tổng. Tách lỗi kiểm hồ sơ khỏi độ đúng của số liệu tái lập. Không thay bất kỳ dữ liệu, mã hay giao thức nào của tác giả.

## Phát hiện cần xử lý

Ở hạt phát triển 5801, nhánh `stable`, phương án `none`, tổng từng dòng tiền của sổ 90 ngày bằng 0. Đổi riêng một tổng thành `5e-7` nghìn đồng, giữ nguyên mọi dòng ngày. [Bộ kiểm](../../research/customer_revision/verify.py#L109) trả `[]` cho cả bốn trường hợp độc lập.

| Tổng trong `methods` | Cột trong `daily` | Tổng sổ | Giá trị bị thay | Kỳ vọng |
|---|---|---:|---:|---|
| gross | credits | 0 | 0,0000005 | Bác |
| sales | sales | 0 | 0,0000005 | Bác |
| internal | internal | 0 | 0,0000005 | Bác |
| returned | returns | 0 | 0,0000005 | Bác |

[Kiểm tiền kế thừa](../../research/merchant/audit.py#L218) chuyển bốn tổng sang số thực và [cho sai số tuyệt đối 10⁻⁶](../../research/merchant/audit.py#L239). [Kiểm bổ sung](../../research/customer_revision/verify.py#L49) chỉ siết các dòng ngày. [Giao thức](../../research/customer_revision/PROTOCOL.md) cho dung sai chấm tiền. [Mô tả bản sửa](../../research/customer_revision/README.md#bản-sửa) yêu cầu dòng tiền giả lập nguyên khớp chính xác và dành dung sai cho số dư, tiền giải phóng, lãi. Bốn tổng trên đều là tổng dòng nguyên theo bội 50 nghìn, có thể so chính xác dù biểu diễn bằng số thực. Sai lệch thử tương đương 0,0005 đồng. Đây là lỗi tính nhất quán, không cho thấy thay đổi lợi ích kinh tế.

Đề nghị chủ bài đối chiếu chính xác từng tổng với giá trị dựng lại và tổng cột ngày tương ứng, sau khi kiểm kiểu và tính hữu hạn. Giữ nguyên dung sai cho các đại lượng thực. Không cần thay số liệu gốc. Nếu tạo phiên bản mới, lưu riêng khóa và tái kiểm độc lập trước khi thay dấu đối chiếu. [Bốn ca hồi quy](test_revision_edges.py) dùng khẳng định phải bác, không đánh dấu bỏ qua.

```python
from research.customer_revision import merchant
_, record, _ = merchant.compare(5801)
w = record["worlds"]["stable"]
assert sum(w["daily"]["none"]["credits"]) == 0
w["methods"]["none"]["gross"] = 5e-7
print(merchant.audit(record))
```

## Phạm vi kiểm

Chỉ dùng lại 12 hạt phát triển và 100 hạt đã biết của từng bài trong [giao thức hồi cứu](../../research/customer_revision/PROTOCOL.md). Hai bài có tập hạt riêng. Mỗi hạt là một quan sát. Không gộp nhiều thế giới thành nhiều quan sát độc lập. Không có mẫu xác nhận mới.

- [Mã kiểm](checks.py) ghim SHA-256 sau chuẩn hóa CRLF thành LF của khóa nguồn RDL-77, cả hai tệp bằng chứng, mã kiểm chéo kế thừa và mốc đối chiếu đa nền tảng. Đi tiếp theo khóa đến nguồn cha và CSV. So cả trước và sau khi chạy. Bản kiểm không gọi `experiment.panel` hay hàm tổng hợp của tác giả.
- P05 dùng [mã dựng lại độc lập](../customer_review/journey_replay.py) để tính lịch từ thông tin từng phiên, kết quả tiềm năng, phút, phí và chỉ tiêu của tám chính sách. Đối chiếu từng hàng CSV và dấu lịch, so bản mới với bản cũ sau khi thêm duy nhất trường phiên bản trong lô chuẩn. Kiểm riêng ca nhỏ có thay đổi đúng một chỉ tiêu.
- P11 dùng [bộ dựng sổ độc lập](../customer_review/merchant_replay.py) trên nền bộ sinh dân số chung. Dựng lại lịch sử, ghép tối đa qua cả hai hoán vị của hai ô, tính giá và giải lại ngân sách. Hai lịch chốt trước khi mở cùng một tương lai. Nhãn thật chỉ dùng hậu kiểm. Dựng lại cận biết trước, phí, doanh thu, rút và hoàn trễ một ngày, số dư, lãi, chỉ tiêu từng phương án. So trực tiếp mọi cột dòng nguyên, kiểm sai số dòng thực tối đa 10⁻⁶ nghìn và tính bảo toàn theo hộ. Kiểm đồng nhất dấu bản ghi P11 gốc ở mọi hệ điều hành.
- Tính lại cả cây kết quả lưu. Chênh lệch báo cáo số thực tối đa cho phép 10⁻⁷, riêng chỉ tiêu tái dựng P05 có làm tròn dùng 1,1 × 10⁻⁸. Tính SD mẫu theo hạt, tìm phân vị t bằng chia đôi hàm phân phối, khoảng mô tả 95% để trống khi không có biến thiên. Hòa nếu trị tuyệt đối của hiệu không quá 10⁻⁸. Dấu tệp gốc vẫn phải đúng tuyệt đối.
- P05 theo [quy ước đa nền tảng](../portability/README.md). Luôn kiểm các dấu Windows đã lưu trong CSV với mốc đã ghim, tự dựng dấu đầu vào từ dữ liệu cục bộ và đối chiếu cả đầu vào lẫn bản ghi trên lưới 2⁻³² cho số thực. Số nguyên, mã và lịch giữ nguyên. Windows còn đòi khớp dấu thô của lần chạy lại. Ngoài Windows, đếm và cảnh báo khác biệt dấu thô khi đã qua mọi kiểm tra khác. Không làm tròn đầu vào bộ giải. Kiểm âm bằng đổi một bước biểu diễn thực, sửa dấu nguồn và xóa liên hệ.


## P05 · Kết quả kiểm lại

Hạt 6101, 9 hồ sơ, quỹ (0, 3), danh sách giữ chỗ rỗng. Phiên sau có đúng `[6, 0, "chat"]`. Hiệu hai tập mã có lực lượng 1. Bản gốc đếm 0, bản sửa đếm 1. Kiểm thêm 60 tổ hợp hạt và quỹ nhỏ, gồm cả phiên hai không có phút. Thay số đếm bằng số thực, giá trị logic, số sai hay lặp liên hệ đều phải bị bác.

| Lô | Bản ghi | Liên hệ ngoài danh sách | Đổi kênh cùng mã | Hiệu base | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| Phát triển | 48 | 330 | 8 | −0,0833 | 3 / 7 / 2 |
| Dùng lại | 400 | 2.508 | 149 | +0,0900 | 27 / 51 / 22 |

Hai cột liên hệ cộng các lượt chấm trong cả bốn thế giới của candidate. Cột hiệu đo candidate trừ rolling ở base trên 180 hồ sơ trong 7 ngày. Mỗi bản ghi chuẩn có ít nhất 16 đặt chỗ của candidate. Cả 448 bản ghi, tương ứng 3.584 lịch, giữ nguyên quyết định và chỉ tiêu. Đổi kênh không làm tăng số liên hệ ngoài danh sách. Khoảng mô tả ở lô dùng lại là [−0,0722, +0,2522] lượt. Chưa có căn cứ khẳng định ưu thế.

## P11 · Sai số ghép còn lại

Hai phiên bản cùng quỹ 2.880 nghìn đồng, 320 hộ, 90 ngày. Mỗi phiên bản kiểm 112 × 3 × 9 = 3.024 sổ, gồm cả cận biết trước. Hộ 4 tại hạt 940838855147, ngày −56 có ghi có mã 1607. Ngày −57 không hoạt động. Tính tay ⌊1607 / 16⌋ × 50 = 5.000 nghìn. Bản sửa giữ nguyên ghi có, đưa số ghép từ 5.000 về 0. Thử đủ 25 tổ hợp hai ô có cả mã lặp. Ngược lại, 98.520 ô có hoàn thật quan sát được vào ngày nhận không hoạt động ở lô dùng lại. Lọc nhầm theo ngày nhận sẽ bỏ các khoản này.

| Giai đoạn | Ghép cũ | Hoàn thật thấy được | Đã loại | Còn ghép thừa | Số ô loại / còn thừa |
|---|---:|---:|---:|---:|---:|
| Phát triển | 119.975.250 | 111.751.000 | 4.710.600 | 3.513.650 | 2.117 / 1.684 |
| Dùng lại | 993.875.450 | 923.138.350 | 40.837.750 | 29.899.350 | 18.162 / 13.420 |

Đơn vị tiền trong bảng là nghìn đồng lịch sử, không phải lãi. Tại mỗi ô, ghép cũ ≥ ghép sau lọc ≥ hoàn thật có đối soát. Trên lô dùng lại, lọc được 57,73% giá trị ghép thừa. Trong 198.518 ô có ghép cũ, 170.443 ô có khoản hoàn thật được thấy. Hiệu số 28.075 chỉ đếm ô hoàn toàn sai. Có thêm 3.507 ô chứa cả khoản thật và phần thừa, nên ban đầu có 31.582 ô sai. Nhãn hoàn thật không truyền cho kế hoạch.

## P11 · Hiệu kinh tế

Đơn vị nghìn đồng mỗi danh mục. Tính hiệu candidate trừ reference theo từng hạt. Bình quân ba thế giới với trọng số bằng nhau trước khi tổng hợp theo hạt.

| Lô và thế giới | Trước | Sau | Thay đổi hiệu | Sau sửa thắng / hòa / thua |
|---|---:|---:|---:|---:|
| Phát triển bình quân | −256,69 | −289,60 | −32,91 | 2 / 0 / 10 |
| Dùng lại stable | +1.618,46 | +1.598,98 | −19,48 | 100 / 0 / 0 |
| Dùng lại cycling | +1.323,43 | +1.306,58 | −16,84 | 100 / 0 / 0 |
| Dùng lại switch | −3.787,44 | −3.774,36 | +13,08 | 0 / 0 / 100 |
| Dùng lại bình quân | −281,85 | −289,60 | −7,75 | 19 / 0 / 81 |

Hai số −289,60 có giá trị lần lượt −289,598115 và −289,598174. Ở lô dùng lại, khoảng mô tả hiệu sau sửa [−359,97, −219,23]. Khoảng của thay đổi hiệu [−27,71, +12,22] chứa 0, với 49 tăng và 51 giảm. Từ 25 hạt thắng ban đầu, 10 đổi thắng thành thua và 4 đổi thua thành thắng. Ví dụ hạt 594801918720 đổi từ +23,375 thành −48,147 và hạt 742169292793 từ −49,275 thành +20,282.

| Lô dùng lại | Trước | Sau | Tăng lãi | Hộ đổi gói trung bình | Tăng / hòa / giảm |
|---|---:|---:|---:|---:|---:|
| reference | 7.749,65 | 7.782,98 | +33,33 | 4,58 | 64 / 7 / 29 |
| candidate | 7.467,80 | 7.493,38 | +25,58 | 7,91 | 67 / 0 / 33 |
| covered | 7.328,30 | 7.349,32 | +21,02 | 7,52 | 59 / 0 / 41 |
| greedy | 5.652,98 | 5.651,65 | −1,33 | 5,24 | 49 / 1 / 50 |

- Cả hai bên cùng hưởng lợi. Mức tăng riêng của candidate cao hơn mức thay đổi hiệu 33,33 nghìn do reference cũng đổi. Hạt 727706586103 là phản ví dụ. Candidate giảm ở cả ba thế giới, bình quân giảm 167,54 nghìn. Reference tăng 105,07 nghìn. Hiệu giảm 272,61 nghìn.
- Tỷ lệ cấp nhầm ở stable tính theo tổng số cấp. Candidate đi từ 213/5.279 (4,035%) xuống 202/5.272 (3,832%). Reference đi từ 1.392/5.376 (25,893%) xuống 1.363/5.380 (25,335%). Cả hai bên đều có `newly_active` bằng 0 trong cả ba thế giới của lô dùng lại trước và sau. Không diễn giải số hộ có thêm ngày bán là số hộ mới vượt ngưỡng hoạt động.
- Kiểm độ nhạy hậu nghiệm, giữ stable và cycling chia đều phần trọng số còn lại. Gọi A là hiệu bình quân hai thế giới này và S là hiệu ở switch. Hiệu đổi dấu ở trọng số switch bằng A/(A−S), từ 27,97% trước sửa xuống 27,79% sau sửa. Trọng số quy định 1/3 nằm trên cả hai mốc. Đây là phép đổi trọng số mô tả, không ước lượng xác suất thị trường.


## Tái kiểm

Từ thư mục gốc trên Windows, chạy lần lượt. Lệnh cuối bao gồm cả các ca phải bác hồ sơ hỏng.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$exe = ".venv/Scripts/python.exe"
& $exe -B -X utf8 -m pytest -p no:cacheprovider -q research/customer_revision
& $exe -B -X utf8 -m research.customer_revision verify development
& $exe -B -X utf8 -m research.customer_revision verify reused
& $exe -B -X utf8 -m pytest -p no:cacheprovider -qs --tb=short quality/customer_revision_review
```

Với Python Windows nhúng có `._pth` riêng, đặt `$exe` thành đường dẫn trình thông dịch. Ưu tiên mã kho hiện tại chỉ trong tiến trình kiểm, không sửa môi trường.

```powershell
$start = "import sys,runpy; sys.path[:0]=['.','src']; "
& $exe -B -X utf8 -c ($start + "import pytest; sys.exit(pytest.main(['-p','no:cacheprovider','-q','research/customer_revision']))")
foreach ($phase in ("development","reused")) {
    & $exe -B -X utf8 -c ($start + "runpy.run_module('research.customer_revision',run_name='__main__',alter_sys=True)") verify $phase
}
& $exe -B -X utf8 -c ($start + "import pytest; sys.exit(pytest.main(['-p','no:cacheprovider','-qs','--tb=short','quality/customer_revision_review']))")
```

Linux dành cho vòng kiểm riêng. Không dùng `-O`.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
.venv/bin/python -B -m pytest -p no:cacheprovider -qs --tb=short quality/customer_revision_review
```


## Biên bản chạy cục bộ

Mỗi lần một luồng, tách hai tệp pytest kiểm chéo để phân biệt lỗi hồ sơ và kết quả của toàn bộ lô.

| Windows | Kiểm tác giả | verify development / reused | [Kiểm lô](test_revision_panel.py) | [Kiểm biên](test_revision_edges.py) |
|---|---|---|---|---|
| Python 3.10.7 | 13 đạt | 0 / 0 | 2 đạt, 117,47 giây | 7 đạt, 4 trượt, mã 1 |
| Python 3.13.17 | 13 đạt | 0 / 0 | 2 đạt, 110,33 giây | 7 đạt, 4 trượt, mã 1 |

Số 0 ở cột verify là mã thoát. Cả hai lần kiểm lô có 0 bản ghi P05 khác dấu thô. Python 3.13 nhúng ban đầu không tìm thấy mô đun qua `-m` trực tiếp. Đã xác minh tệp nạp thuộc đúng kho hiện tại và chạy lại qua `runpy` như trên. Chưa chạy Linux. Cả bốn lỗi đều từ phép kiểm tổng dòng nguyên. Các ca giả mạo lịch cũ, mã gói logic, cận biết trước, xê dịch doanh thu, sửa một phần ngày và ca lợi ích 5 × 10⁻⁷ nghìn đều cho kết quả đúng kỳ vọng. Thử vét cạn ba hộ, bảy lựa chọn, tám mặt nạ đủ điều kiện và 13 mức quỹ, kể cả trường hợp hòa.

Đối chiếu tại khóa nguồn `4c923eb900b9fd76179cb9f5506610416d8553e788bef0c85a0d494283101e18`. Các khóa dữ liệu nằm trong [checks.py](checks.py). Không công bố, không thay kết quả gốc. Chờ chủ bài xử lý và kiểm lại trước khi đề nghị Leader nghiệm thu.

