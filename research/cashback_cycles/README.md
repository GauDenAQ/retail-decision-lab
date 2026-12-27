# P06 · Khi nào nên dừng hứa hoàn tiền kỳ tới?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận phát triển.** Chưa có cơ sở thay chính sách phẳng đã hiệu chỉnh trong mọi tình huống. Cập nhật nội dung cam kết sau từng sao kê có lợi nhất khi phản ứng thị trường kéo dài sang kỳ sau. Khi trạng thái đổi hướng liên tục, lịch cập nhật thua đối chứng mạnh trên 25/30 hạt. Khi hoàn đơn tăng kéo dài, quy tắc đơn giản chỉ mở sau tín hiệu mạnh thắng ứng viên trên cả 30 hạt. Quỹ đủ trả mọi lời hứa trong cả hai trường hợp. Đủ quỹ vẫn có thể lỗ.

Đây là nghiên cứu cục bộ RDL-56. [Giao thức chính](PROTOCOL.md) được ghi trước lần chấm, [chẩn đoán bổ sung](SUPPLEMENT.md) sau thử tích hợp trên hạt 5101 và [phân tích điều kiện](CONDITIONAL.md) sau khi xem toàn dãy. Các kết quả đều dùng cùng 30 hạt phát triển 5101–5130. Chưa có xác nhận độc lập. [Mô hình và căn cứ](METHODS.md) · [Bài tự học](EXERCISE.md) · [Biên bản](HANDOFF.md).

## Vì sao V1 hòa?

Chạy trực tiếp [P06 V1](../../projects/P06/model.py) ở cỡ 1.000 thẻ với mặc định một kỳ. Lưới cho phép ngưỡng 0 nên chứa toàn bộ nhóm phẳng. Cả 30 lần tối ưu toàn lưới và phẳng hiệu chỉnh chọn **đúng cùng bộ** gồm ngưỡng 0, tỷ lệ 25 điểm cơ bản (0,25%), trần 35.000 đồng. Hai kết quả cùng luật nên bằng nhau cả khi chấm lại trên biến ẩn. Không suy ra mọi mức ngưỡng đều vô ích.

| Phương pháp V1 | Dự báo, triệu VND/kỳ | Thực hiện, triệu VND/kỳ |
|---|---:|---:|
| Phẳng mặc định 1% | −14,852 | −14,886 |
| Phẳng hiệu chỉnh `best_flat` | 7,136 | 6,618 |
| Toàn lưới `solve` | 7,136 | 6,618 |

[Kiểm độc lập](legacy.py) dùng sổ vô hướng của V1, rà 123 phương án kể cả dừng. Ở mọi hạt, ngưỡng dương tốt nhất là 1 triệu đồng, cùng tỷ lệ và trần với nghiệm phẳng. Bình quân, áp ngưỡng tiết kiệm **153.290 đồng** tiền thưởng nhưng giảm **19.574.265 đồng** chi chuyển ví, tương ứng mất **352.282 đồng** biên thu. Chênh dự báo là $153.290-352.282=-198.992$ đồng theo cách viết dấu chấm phân cách hàng nghìn.

Cơ chế có hai phần. Ngưỡng làm giảm khả năng đạt thưởng và loại một số giao dịch có biên dương. Khi đã đạt, chương trình trả trên toàn giá trị ròng, kể cả nền và khoản mua sớm. Đạt ngưỡng nhờ dồn không tạo doanh thu biên trên phần dồn. Trên dãy này, tiết kiệm thưởng không bù phần biên mất. V1 không chuyển hóa đơn đã mua sớm thành giảm chi ở kỳ tiếp theo vì chỉ chấm một kỳ.

## Thí nghiệm nhiều kỳ

Một nhóm 1.000 thẻ, bốn kỳ nhận cam kết và một mốc xử lý hoàn đơn cuối cùng. Mỗi kỳ chọn một luật chung hoặc không mở. Tín hiệu nhiễu từ một nhóm khảo sát mô phỏng độc lập với người nhận ưu đãi chỉ đến sau từng sao kê. Mỗi chính sách được chốt thành một cây trước khi bộ chấm mở trạng thái và giao dịch ẩn. Các lịch có cùng lựa chọn đầu vào và cùng biến ngẫu nhiên gốc. Tín hiệu được giả định miễn phí trong điểm chính.

| Khóa | Cách ra quyết định |
|---|---|
| `none` | Không mở trong cả bốn kỳ |
| `baseline` | Phẳng mặc định V1 lặp lại |
| `reference` | Đúng nghiệm `best_flat` V1, lặp lại. Đây là đối chứng chính |
| `v1` | Đúng nghiệm toàn lưới V1, lặp lại |
| `threshold` | Ngưỡng 3 triệu, tỷ lệ 0,5%, trần 25.000 đồng, để quan sát dồn chi |
| `simple` | Kỳ đầu dùng `best_flat`. Các kỳ còn lại chỉ mở nếu tín hiệu liền trước mạnh |
| `static` | Tối ưu cả lịch và quyền dừng trên cùng menu, bỏ qua tín hiệu |
| `flat_dp` | Cập nhật Bayes như ứng viên, chỉ dùng luật phẳng hoặc dừng |
| `candidate` | Tối ưu động theo tín hiệu, quỹ còn được hứa và hóa đơn dồn từ kỳ trước |

Các luật V1 giữ đúng cách chọn và điều khoản, được **chấm lại** trong môi trường nhiều kỳ. Khác với V1 một kỳ, khách chuyển từng giao dịch rời rạc, có hủy muộn, chi vận hành và dồn có hoàn trả. Không lấy điểm một kỳ nhân bốn làm đối chứng.

### Kết quả chính

Lợi nhuận trung bình sau chi phí, triệu VND cho cả nhóm trong bốn kỳ có quyết toán. `base` có trạng thái chung tương quan dương theo thời gian. `shift` gặp làn sóng hoàn đơn từ kỳ 2. `reversal` đổi hướng liên tục. `iid` rút trạng thái từng kỳ độc lập, vẫn chịu cùng trạng thái trong toàn nhóm. Các tình huống cùng một hạt không được xem là các quan sát độc lập.

| Phương pháp | base | shift | reversal | iid |
|---|---:|---:|---:|---:|
| none | 0 | 0 | 0 | 0 |
| baseline | −63,338 | −64,184 | −64,233 | −62,581 |
| reference | 10,803 | −1,520 | 11,673 | 12,222 |
| v1 | 10,803 | −1,520 | 11,673 | 12,222 |
| threshold | −12,839 | −15,781 | −13,286 | −12,109 |
| simple | 11,994 | 1,592 | 0,001 | 6,281 |
| static | 10,851 | −1,212 | 11,697 | 12,304 |
| flat_dp | 12,868 | −0,662 | 6,024 | 11,160 |
| candidate | 12,949 | 0,143 | 6,900 | 11,014 |

**Hiệu ứng đã chốt** là `candidate` trừ `reference` trên `base`. Đơn vị triệu VND. Khoảng t hai phía 95% có 29 bậc tự do, mô tả biến động trong mô phỏng. P10 nội suy tuyến tính. Thắng/hòa/thua tính trên số đồng nguyên.

| Tình huống | Trung bình | Độ lệch chuẩn | Trung vị | P10 | Nhỏ nhất đến lớn nhất | Khoảng t 95% | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| base | +2,146 | 5,891 | +0,149 | −1,666 | −9,538 đến +16,441 | −0,054 đến +4,346 | 17/2/11 |
| shift | +1,663 | 1,373 | +1,166 | +0,230 | −0,201 đến +4,983 | +1,151 đến +2,176 | 27/1/2 |
| reversal | −4,773 | 6,291 | −0,356 | −13,158 | −17,668 đến +3,685 | −7,122 đến −2,424 | 2/3/25 |
| iid | −1,208 | 4,822 | −0,187 | −8,660 | −14,671 đến +6,297 | −3,008 đến +0,593 | 11/2/17 |

Trung vị `base` chỉ +149 nghìn đồng và khoảng t chứa 0. Ở `base` ứng viên hơn `static` 2,098 triệu, hơn `flat_dp` 0,080 triệu (khoảng −0,342 đến +0,503) và hơn `simple` 0,955 triệu dù chỉ thắng đối thủ đơn giản 10 lần, hòa 5 lần và thua 15 lần. Phần lớn cải thiện trung bình so với lịch phẳng cũ gắn với quyền cập nhật, bằng chứng riêng về lợi ích của ngưỡng còn yếu. Trong `shift`, ứng viên thua `simple` trung bình 1,449 triệu. Xem [bảng đủ đối chứng và thống kê](development/summary.json).

### Kiểm sổ và rủi ro

Cam kết thưởng tối đa cho bốn kỳ là **140 triệu đồng**. Mỗi lời hứa giữ toàn trần của 1.000 thẻ. Không hoàn lại quỹ cam kết khi thấy chi thấp, hủy đơn hoặc thu hồi. Giữ chi vận hành riêng và trừ khỏi lợi nhuận. Không có lỗi hạn mức trong 120 hồ sơ × 9 phương pháp, đã kiểm cả mọi nhánh không xảy ra. Cột bỏ kỳ đếm số lần không mở trên 120 cơ hội của từng kịch bản. Cột lỗ đếm số hạt có lợi nhuận thấp hơn không làm.

| Ứng viên | Cam kết bình quân | Chi thưởng gộp | Thu hồi | Biên thu | Chi vận hành | Bỏ kỳ | Lỗ |
|---|---:|---:|---:|---:|---:|---:|---:|
| base | 115,333 | 27,631 | 2,000 | 41,028 | 2,449 | 24 | 12/30 |
| shift | 133,833 | 30,102 | 6,244 | 26,753 | 2,752 | 11 | 16/30 |
| reversal | 123,333 | 28,091 | 0,807 | 36,596 | 2,413 | 20 | 8/30 |
| iid | 130,000 | 29,793 | 1,864 | 41,569 | 2,626 | 15 | 6/30 |

Đơn vị tiền trong hai bảng sổ là triệu VND. Số giao dịch là trung bình trên cả nhóm qua bốn kỳ. Chuyển ví là chi tăng thêm **trên thẻ** sau hủy. Mô hình không nhận diện mức tăng tiêu dùng toàn xã hội. Hóa đơn dồn chỉ chuyển thời điểm, giá trị mỗi hóa đơn tính một lần trong cột dồn.

| Ứng viên | Giao dịch chuyển ban đầu | Còn hiệu lực | Giá trị còn hiệu lực | Số hóa đơn dồn | Giá trị dồn | Thưởng không thu lại được |
|---|---:|---:|---:|---:|---:|---:|
| base | 3 623,50 | 3 382,33 | 2 279,393 | 9,77 | 0,918 | 0,500 |
| shift | 2 502,80 | 1 940,43 | 1 486,305 | 15,50 | 1,678 | 1,562 |
| reversal | 3 027,83 | 2 904,20 | 2 033,158 | 10,70 | 0,927 | 0,202 |
| iid | 3 561,10 | 3 327,30 | 2 309,463 | 12,20 | 1,247 | 0,466 |

Ở `base` ứng viên kiếm nhiều hơn lịch phẳng hiệu chỉnh dù giao dịch tăng thêm thấp hơn (3 382 so với 4 043) và giá trị chuyển ví thấp hơn (2 279 so với 2 616 triệu). Lý do là giảm chi thưởng và chi vận hành. Khi cấm dồn và giữ cùng mọi quyết định, chênh lợi nhuận có dồn trừ không dồn của ứng viên là +25.038 đồng ở `base` và +44.831 đồng ở `shift`. Hóa đơn dồn có thể giúp một giao dịch chuyển ví đạt ngưỡng hoặc thay đổi tiền thưởng. Chỉ phần chuyển ví còn hiệu lực sinh biên thu.

**Các trường hợp phản tác dụng**

- Hạt 5123, `base`. Phản ứng thật mạnh cả bốn kỳ nhưng tín hiệu đầu báo yếu. Ứng viên bỏ kỳ 2 và mất 9.538.016 đồng so với `reference`. Ở 5125 cùng kịch bản, nhu cầu yếu kéo dài, bỏ ba kỳ giúp giảm lỗ 16.440.709 đồng. Ứng viên vẫn lỗ 5.259.740 đồng.
- Hạt 5107, `reversal`. Tín hiệu yếu, mạnh, yếu, mạnh đều đúng vào thời điểm báo. Lịch cập nhật mở kỳ 1 và 3, bỏ đúng hai kỳ mạnh. Lỗ 9.821.577 đồng so với lãi 7.846.860 đồng của `reference`. Khoản chênh bất lợi là 17.668.437 đồng.
- Hạt 5109, `shift`. Nếu chỉ cộng số tạm ghi của bốn sao kê, bỏ qua hoàn muộn thì ứng viên lãi 12.149 đồng. Sau hủy muộn, 505 giao dịch chuyển ví bị loại, tổng thưởng thu lại được 7.951.360 đồng và phần không thu lại được 1.988.483 đồng. Kết quả cuối **lỗ 763.965 đồng**. Riêng mốc thứ năm thu về 1.898.571 đồng. Bỏ đuôi quyết toán cũng làm sai kết quả.


## Phân tích bổ sung sau lượt chính

Tại `base`, trạng thái toàn nhóm trùng kỳ liền trước ở 73/90 lần chuyển, tín hiệu sai 16/120 lần. Ở `iid`, tương ứng là 32/90 và 20/120. Một cú sốc chung tác động đồng thời tới nhiều thẻ. Để xem mức phụ thuộc vào một đường rút, giữ nguyên nhiễu thẻ và chính sách của từng hạt, cộng hết tối đa $3^4\times3^3=2.187$ tổ hợp trạng thái và tín hiệu hữu ích. Mỗi hạt vẫn chỉ đóng góp **một** kỳ vọng có điều kiện. Không dùng kết quả để chọn lại chính sách.

| Kịch bản | Lãi ứng viên | So với reference | So với static | So với simple | Xác suất lỗ ứng viên |
|---|---:|---:|---:|---:|---:|
| base | 14,455 | +1,021 | +0,989 | +0,960 | 36,25% |
| shift | 0,635 | +1,634 | +1,317 | −1,636 | 50,00% |
| reversal | 8,382 | −3,372 | −3,391 | +8,767 | 13,53% |
| iid | 11,823 | −1,610 | −1,643 | +3,439 | 20,05% |

Đơn vị triệu VND, bình quân trên 30 hồ sơ điều kiện. Ở `base`, khoảng t mô tả hiệu có điều kiện so với `reference` là +0,865 đến +1,178 triệu. Điều này phụ thuộc chặt vào đúng phân phối chuyển và tín hiệu đã giả định. Phép cộng bổ sung không thay khoảng của phép thử chính đã chốt. Mô hình lập kế hoạch dự báo trung bình 15,925 triệu cho ứng viên, cao hơn cả kết quả có điều kiện và kết quả một đường ở mức gốc.

Nếu tín hiệu độc lập với thị trường nhưng cây vẫn tin tín hiệu, chênh `candidate` trừ `static` ở mức gốc chuyển từ +0,989 sang −1,643 triệu. Nếu tín hiệu luôn đúng ở kỳ vừa đóng, hiệu là +1,728 triệu. Giữ nguyên cây và giả định mua tín hiệu theo phí cố định, mức hòa vốn so với `static` tại cơ chế tín hiệu ban đầu là khoảng **329.590 đồng mỗi lần** cho cả nhóm, tương ứng 988.769 đồng chia ba lần hữu ích. Không phải báo giá khảo sát. [Trọng số nguyên, kết quả theo hạt và các trường hợp biên](conditional.json).

## Chạy thử và tái lập

Từ gốc kho với [môi trường đã khóa](../../requirements.lock), dùng một luồng. Lệnh đầu ra màn hình không ghi kết quả mới. Lệnh `batch` tạo thư mục con mới và từ chối ghi đè.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.venv/Scripts/python.exe -m research.cashback_cycles.demo --seed 5107 --scenario reversal
.venv/Scripts/python.exe -m research.cashback_cycles.demo --seed 5109 --scenario shift
.venv/Scripts/python.exe -m research.cashback_cycles.study run --seed 5101 --scenario base
.venv/Scripts/python.exe -m pytest research/cashback_cycles -q -p no:cacheprovider
.venv/Scripts/python.exe -m research.cashback_cycles.verify
.venv/Scripts/python.exe -m research.cashback_cycles.conditional
.venv/Scripts/python.exe -m research.cashback_cycles.study batch --folder rerun
```

- [Demo](demo.py) in bảng tiếng Việt. `study run` in một bản ghi JSON. [API](api.py) dùng `import lab` trước, sau đó `from research.cashback_cycles.api import run, audit`. `run(5101,"base")` trả một từ điển JSON. `audit(record)` trả danh sách trống nếu khớp. Mã thoát CLI 0 khi thành công, 1 khi kiểm sai hoặc không thể lưu, 2 khi sai cú pháp. Pytest có mã riêng.
- Khóa chuỗi rỗng trong cây là quyết định đầu tiên khi chưa có tín hiệu. Để đọc JSON trong PowerShell 7, nối `| ConvertFrom-Json -AsHashtable` sau lệnh `study run`. Cách chuyển thành đối tượng mặc định từ chối khóa rỗng.
- [Thiết lập](development/setup.json) ghi băm nguồn chuẩn hóa LF trước khi chạy. [120 hồ sơ gzip](development/records.jsonl.gz) lưu cây chính sách, quyết định từng kỳ, sổ và thu hồi. [Kết quả từng cặp](development/pairs.json) gồm chấm V1 và các chẩn đoán. [Dấu vân tay](development/manifest.json) cùng thời gian chạy giúp đối chiếu. Lượt phát triển mất 46,92 giây thực, 46,58 giây CPU, đỉnh 49,64 MiB. Bình quân lập cây 0,100 giây một hạt và chấm, xuất JSON 0,009 giây mỗi kịch bản, bộ kiểm có lưu đệm chứng nhận V1 mất 0,213 giây mỗi hồ sơ. Không dùng thời gian này làm cam kết vận hành.
- [52 kiểm thử](test_cycles.py) gồm biên đồng, dồn có hoàn trả, ngừng mở, chi trần đồng loạt, đối chiếu cây nhỏ và thử làm sai cả nhánh chưa hiện thực. [Trình kiểm](verify.py) đọc lại 1.080 sổ, đối chiếu nguồn, tiền, thẻ, lịch sử và thống kê, kiểm lại phép cấm dồn bằng sổ khác và tính lại phụ lục điều kiện. Xem [phạm vi kiểm](METHODS.md) trước khi diễn giải.

