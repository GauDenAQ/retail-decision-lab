# RDL-78 · Kiểm lịch P12, đính chính sai số và thử khi nhiễu thay đổi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chạy và đối chiếu cùng lúc** bằng `python -m tools.trial --profile small --seed 42` ở gốc kho. [Lệnh này](../../tools/trial.py) gọi `lab.py run P12`, kiểm lại vai trò, điểm, chi phí và cận của từng lịch rồi mới ghi `audit-P12.json` cạnh thư mục P12. Biên nhận phản ánh trạng thái lúc kiểm. Muốn kiểm lại sau đó, dùng lệnh `check-run` trên thư mục gốc chứa quyết định.

Khi tái lập trên máy khác, `python -m research.trial_revision drift --verify` yêu cầu dãy nhiễu khớp từng byte. Thêm `--portable` để kiểm độc lập [lưới nhiễu](../../quality/portability/README.md) rồi so toàn bộ kết quả với sai số tuyệt đối tối đa 10⁻¹⁰ cho số thực. Trường `differing_raw_digests` liệt kê hai dấu của từng hạt có chênh lệch. Cờ này chỉ dùng khi đọc. Mặc định giữ nguyên phép kiểm gốc.

**Đề xuất cho người nghiệm thu.** Dùng bộ kiểm bổ sung để bác lịch tự nhận tối ưu. Thay phần hiển thị khoảng bất định bằng bản đính chính sau khi xác minh. Giữ quy tắc thử mới ở mức nghiên cứu. Tại biên nhiễu giả định, `bands` báo nhầm 4,069% so với 15,197% của `guard`, nhưng công suất chỉ đạt 7,729% khi ba nhóm có lợi. Ngay trong mô hình này, một lần xem có cùng mức bảo vệ có thể có lợi hơn.

Đây là **hậu kiểm** sau khi đã biết [kết quả RDL-57](../sequential/README.md) và [phản biện RDL-71](../../quality/trial_review/README.md). Thí nghiệm độ nhạy có [giao thức riêng](PROTOCOL.md) ghi trước khi chạy, vẫn dùng lại 5201–5230. Không có tập xác nhận mới. Tất cả mức nhiễu, giá và hiệu ứng là giả định D. Không suy ra hướng dẫn áp dụng thực tế. [Chứng minh](MATH.md) · [Kiểm thử](test_trial_revision.py) · [Hướng tích hợp](HANDOFF.md).

## Chạy ngay

Từ gốc kho, dùng môi trường của dự án. Các lệnh kiểm in JSON UTF-8. Mã 0 khi đạt, 1 khi sai hồ sơ, sai cú pháp hoặc không khớp. Hai lệnh được chú thích “dự kiến 1” là kiểm thử âm có chủ đích.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -m research.trial_revision.demo
.venv/Scripts/python.exe -m research.trial_revision check --file research/trial_revision/golden.json
.venv/Scripts/python.exe -m research.trial_revision check --file research/trial_revision/forged.json  # dự kiến 1
.venv/Scripts/python.exe -m research.trial_revision diagnose --file research/sequential/development.json  # dự kiến 1
.venv/Scripts/python.exe -m research.trial_revision diagnose --file research/trial_revision/corrected.json
.venv/Scripts/python.exe -m research.trial_revision report --verify
.venv/Scripts/python.exe -m research.trial_revision drift --verify
.venv/Scripts/python.exe -m pytest research/trial_revision quality/trial_review research/sequential -q -p no:cacheprovider
```

Linux dùng Python của môi trường dự án ở `.venv/bin/python`, đặt các biến môi trường trên bằng `export`. Mã không dùng đường dẫn cố định theo máy. Lần đầu chạy trên Windows, Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Xem [hậu kiểm RDL-93](HANDOFF.md) cho bản sửa sau phản biện và các môi trường đã kiểm lại.

Sau phản biện, `check-run` đối chiếu cả bốn mục kiểm, nhãn `separate pytest run` và trạng thái thành công trong `test_report.json`. Nếu hồ sơ đồng thời ghi lỗi thì lệnh bác hồ sơ. Vẫn cần chạy pytest riêng.

## 1. Lịch hợp lệ có thực sự tối ưu?

[Demo](demo.py) gọi chính `engine.execute` cho P12, hồ sơ small, hạt 5201 và các mặc định, sau đó đọc lại thư mục vừa tạo, kiểm và tự dọn thư mục tạm trong nhánh này. Để kiểm thư mục đã có, đặt biến `$RunP12` trỏ đến **thư mục P12 con** chứa `run_manifest.json` và dùng

```powershell
.venv/Scripts/python.exe -m research.trial_revision check-run --folder $RunP12
```

[Trình kiểm](records.py) đọc tên tệp cố định, từ chối JSON lặp khóa, giá trị không hữu hạn, tệp quá 64 KiB hoặc tệp liên kết tượng trưng. Đối chiếu lệnh, cấu hình, bốn vai trò, tệp và dấu vân tay gốc qua `engine.audit_files`. Dựng lại bảng đầu vào từ số hồ sơ mỗi nhóm theo hạt đã ghi, kiểm lịch và chấm lại chỉ tiêu thực hiện bằng `model.evaluate`. Ba đối chứng được kiểm cách chia theo vòng. `solve` phải có nhãn tối ưu và đạt cận. Đọc lại cuối lượt để phát hiện tệp bị đổi trong lúc kiểm. Không thực thi trường `command`. Phần tái chấm dùng hàm gốc, không chứng nhận độc lập từng phép tính của hàm này. Không xác thực thời gian chạy, chi tiết diễn giải tự do hay danh tính người sinh hồ sơ.

`check` nhận một JSON qua `--file` hoặc đầu vào chuẩn, gồm `data`, `cfg`, `decision` và tùy chọn `disclaimer`. Kết quả có lịch chứng minh `witness`, cận `upper_k` và khoảng hụt `shortfall_k` theo nghìn đồng. Lệnh này kiểm đề tự chứa. Nếu cần đối chiếu hạt hoặc nhãn phương pháp, dùng `check-run`. Chỉ đọc JSON, không nhập mã do người nộp cung cấp.

- [Ca đúng](golden.json) lấy từ lần chạy mẫu. [Ca sai](forged.json) thay lịch bằng lịch chia đều rồi gán nhãn tối ưu, cận bằng mục tiêu và khoảng cách bằng 0. Cả hai cùng cam kết 932 nghìn đồng. Cận dự báo là **10.798,918680** nghìn đồng, lịch chia đều chỉ đạt **8.363,810998**, hụt **2.435,107682**. Trong cùng demo, điểm thực hiện của lịch `solve` là 4.674,570580 nghìn đồng. Cận dự báo không dự đoán chính xác điểm thực hiện từng hạt.
- [Bộ kiểm cận](../../quality/trial_review/p12.py) duyệt tối đa $19^3$ bộ, bỏ các bộ quá quỹ, tính lại lãi theo kỳ vọng số đợt và số người triển khai. Có 3.163 lựa chọn khả thi ở ca mẫu. Dung sai tuyệt đối $10^{-7}$ nghìn đồng. Chấp nhận lịch hòa trong dung sai. Với `FEASIBLE`, cận và khoảng cách đều phải để trống. [Ca hồi quy](test_trial_revision.py) thay cả điểm, thời gian gắn với tên phương pháp, số bước khai báo và dấu vân tay tương ứng. Bộ kiểm gốc vẫn trả 0 vi phạm, lệnh mới bác lịch.
- Không dùng hồ sơ giả để thay lịch đã lưu. Các tệp nộp không có chữ ký xác thực. Cần có đề và bản nguồn tin cậy. Không dùng tên nhãn để thay chứng minh.

## 2. Đính chính báo cáo cũ

[corrected.json](corrected.json) lưu `payload.methods` và `payload.differences` thay thế hai phần tổng hợp, cùng danh sách `changed` chứa vị trí ô, SE và khoảng cũ. Dấu vết từng hạt, nguồn, thời gian và số đo gốc vẫn trong [development.json](../sequential/development.json). [correction.py](correction.py) chạy lại bộ kiểm độc lập, không dùng ngưỡng “SE nhỏ” để suy ra hằng số.

Nhân số đo mỗi lần thử với 60, đủ cho tiền theo bội 1/20 nghìn và công suất theo bội 1/3. Kiểm từng giá trị nằm trên lưới và kiểm cận số nguyên. Với $R=10.000$ phép thử trong mỗi lịch, tử số phương sai là $R\sum z_i^2-(\sum z_i)^2$. Chỉ kết luận SE điều kiện bằng 0 khi tử số bằng 0 ở mọi lịch. Đối với hiệu, trừ theo cùng đường trước khi tính. Cả 27 ô liên quan đến lịch một mốc có ngày và số cặp tất định trong từng hạt. Số này vẫn có thể thay đổi giữa các hạt.

Trong 1.482 ô, **27 ô** tiền trong thử và tổn thất trong thời gian chờ có SE dương đến khoảng $1,1243\times10^{-15}$ do số thực. Hai đầu khoảng trùng nhau. Chuyển `se` thành 0 và `ci95` thành `null` cho 27 ô ấy. Ví dụ `methods.delayed.fixed.trial_loss_k` giữ trung bình 3.363,22 nghìn và giữ độ phân tán giữa lịch. Kiểm bằng đẳng thức toàn bộ hai cây JSON sau khi chỉ chỉnh các trường này. Không thay quyết định, trung bình, tích phân, chỉ tiêu hay kết luận gốc.

`diagnose` so hai phần tổng hợp với phiên bản đã sửa, trả `invalid_count` cùng danh sách đường dẫn sai nếu chỉ gặp vấn đề khoảng. Nếu có lỗi khác, trả thông tin trường sai. `report --verify` dựng lại bản đính chính đầy đủ và so khớp cả nội dung cùng dấu vân tay. Không sửa tệp nguồn.

## 3. Tín hiệu bất ổn có làm vượt mức báo nhầm?

Mỗi đường có ba nhóm. Dùng đúng lịch nhỏ nhất theo phương sai cỡ cuối, cùng nhiễu cơ sở và cùng chi phí của RDL-57. Mỗi môi trường chấm riêng hai cấu hình hiệu ứng. Toàn không để đo xác suất có ít nhất một báo thắng sai (FWER), và ba nhóm dương để đo công suất bình quân, lãi và cỡ mẫu. Mỗi ô có 30 lịch × 10.000 đường. Có 21 triệu lượt chấm luật trên **300.000 đường chung**. Không coi các lượt ấy là dữ liệu độc lập.

`adjacent` và `guard` giữ nguyên từ RDL-57. Hai luật mới `union` và `bands` cùng xem tối đa bốn lần. `union` dùng chặn phương sai cao nhất và chia mức lỗi theo từng lần. `bands` còn dùng mối liên hệ giữa phương sai mốc trước, mốc sau và tương quan để chặn xác suất vượt lần đầu. `fixed` trong bảng sau là **một lần xem với chặn phương sai mới**, khác `fixed` trong bảng cũ. Xem [định nghĩa môi trường](PROTOCOL.md), [phép tính cận](limits.py) và [mô phỏng](drift.py).

### Toàn không

FWER tính theo %. Cột cuối là tích phân trực tiếp khi có dừng dưới. Cả bảng áp dụng cho hiệu ứng thật bằng 0. Dấu * đánh dấu ngoài miền bảo đảm.

| Môi trường | adjacent | guard | union | fixed | bands | bands tích phân |
|---|---:|---:|---:|---:|---:|---:|
| clean | 4,7643 | 0,1093 | 0,0000 | 0,0023 | 0,0007 | 0,0012 |
| ramp | 7,6520 | 0,5900 | 0,0060 | 0,0523 | 0,0160 | 0,0176 |
| fall | 34,0607 | 9,3653 | 1,4630 | 2,3603 | 1,9517 | 1,9478 |
| jump | 18,2620 | 3,5157 | 0,2133 | 0,7403 | 0,3803 | 0,3850 |
| edge | 42,0050 | 15,1970 | 3,0370 | 4,9337 | 4,0693 | 4,0390 |
| outside* | 54,2853 | 31,8403 | 12,8630 | 18,7950 | 15,5470 | 15,4773 |
| bias* | 56,1220 | 26,2387 | 6,2027 | 11,1820 | 8,3710 | 8,3472 |

Chỉ tiêu chính ở `edge`, độ lệch chuẩn 1,5 lần và tương quan hai khối cách $h$ là $0,35^h$. `bands` có 12.208 đường báo thắng sai. Khoảng xấp xỉ Monte Carlo 95% là **3,9986–4,1400%**. Chênh ghép với `guard` là −11,1277 điểm phần trăm, khoảng −11,2402 đến −11,0151. So `union` lại tăng 1,0323 điểm phần trăm, khoảng 0,9962 đến 1,0685. Đánh đổi ở đây là dùng thêm một phần mức lỗi để tăng khả năng phát hiện.

**Độ nhạy.** Đổi hướng từ tăng dần sang giảm dần giữ cùng tập hệ số nhiễu nhưng đưa khối nhiễu lớn tới sớm hơn. FWER `bands` chuyển từ 0,0160% lên 1,9517%. Lịch có thể kết thúc trước khối thứ 12 nên còn thay đổi cả tập khối đã dùng. Khi tương quan liền kề là 0,75 hoặc khi từ khối 4 thống kê bị cộng 0,6, `bands` đều vượt mức 5%. Ở `clean`, `union` không ghi nhận báo nhầm trong mẫu, tích phân vẫn cho khoảng 0,000616%. Không coi 0 lượt là xác suất bằng 0.

### Ba nhóm có lợi

Công suất tính theo %. Tiền tính bằng nghìn đồng trên toàn bộ 90 ngày. Cột chênh lãi dùng cùng đường nhiễu.

| Môi trường | Công suất guard | Công suất union | Công suất fixed | Công suất bands | Cặp nhận bands | Lãi bands | Lãi bands − union |
|---|---:|---:|---:|---:|---:|---:|---:|
| clean | 5,142 | 0,101 | 0,654 | 0,238 | 356,17 | −303,38 | +57,52 |
| ramp | 7,626 | 0,577 | 1,920 | 1,026 | 357,84 | +46,68 | +194,40 |
| fall | 16,463 | 3,708 | 6,562 | 4,933 | 333,15 | +1.257,37 | +402,37 |
| jump | 11,930 | 2,056 | 4,476 | 2,987 | 356,32 | +861,95 | +376,90 |
| edge | 20,116 | 6,119 | 9,378 | 7,729 | 328,10 | +2.272,07 | +528,00 |
| outside* | 26,200 | 12,589 | 17,173 | 14,639 | 311,15 | +4.524,30 | +614,75 |
| bias* | 29,794 | 11,250 | 17,288 | 13,907 | 326,18 | +4.687,37 | +895,60 |

Ở `edge`, so `union` thì `bands` tăng công suất **1,6104 điểm phần trăm**, giảm 0,69 cặp và tăng lãi 528,00 nghìn đồng, khoảng ghép 95% của chênh lãi 518,82 đến 537,17. Nhưng `fixed` đạt lãi 2.660,96 nghìn và công suất 9,378%, dùng 358,67 cặp. Trong cả năm môi trường thuộc miền thiết kế, `fixed` có công suất và lãi bình quân cao hơn `bands` khi cả ba nhóm dương. Ngay ở `clean`, `bands` còn lỗ 303,38 nghìn so với không làm có giá trị 0. Ngưỡng bảo thủ trên miền rộng buộc phải đánh đổi. Không khuyến nghị áp dụng đồng loạt. Tiền trong tình huống sai lệch đo không phản ánh chi phí phạt do chọn nhầm.

## 4. Đọc và tái lập bằng chứng

[drift.json](drift.json) chứa `payload.designs` cho mọi cỡ 1–12 khối, `scenarios` cho các tham số nhiễu, `traces` cho lịch, cam kết, mã nhiễu và trung bình từng hạt, `fields` cho thứ tự chỉ tiêu, `summary` cho các độ đo và chênh ghép. Tiền dùng hậu tố `_k`. Tỷ lệ trong JSON ở thang 0–1. Đầu vào ngưỡng chỉ là số khối cùng các giới hạn cố định. Dùng lại dòng nhiễu của đề đã lưu theo vị trí, không tìm hạt mới. Tích phân dùng hiệp phương sai đầy đủ cho mọi mốc. Đã thử thêm mọi chuỗi hệ số ở hai đầu 0,65 và 1,5 trên từng cỡ mẫu với tương quan liền kề 0 hoặc 0,35, kiểm 42 mốc và tích phân đảo điều kiện của các góc dải.

`report --save` và `drift --save` chỉ tạo tệp tương ứng nếu chưa có, không ghi đè. Với bản đã bàn giao, dùng `--verify`. Có thể thêm `--file` để kiểm bản sao, không được dùng cùng `--save`. Bộ kiểm đối chiếu SHA-256 của JSON chuẩn hóa trên `payload` và tính lại kết quả. Đính chính so chính xác, độ nhạy cho sai khác tuyệt đối tối đa $10^{-10}$ trên giá trị số thực. Không ghi thời gian chạy hay đường dẫn vào hai báo cáo. Mã băm hỗ trợ phát hiện thay đổi khi giữ bản nguồn tin cậy. Đây không phải chữ ký. Không dùng các khoảng riêng từng ô làm bảo đảm đồng thời.

