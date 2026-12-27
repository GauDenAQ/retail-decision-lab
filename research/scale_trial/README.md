# P01 · Từ diễn tập đến đăng ký trước theo lô

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**RDL-140 đang ở bước phát triển. Chưa mở mẫu xác nhận.** Chỉ diễn tập đến 50.000 hồ sơ. Không dùng dữ liệu khách hàng thật, không tiếp xúc, không đo lợi nhuận thực. Chưa đề xuất thay P01 hoặc duyệt chạy tải lớn.

[Quy tắc khóa](PROTOCOL.md) · [Đề xuất trước](../stream_scale/NEXT.md) · [Kiểm chéo RDL-139](../../quality/stream_scale_review/README.md) · [Tiền kiểm](preflight.json) · [Diễn tập](rehearsal.json)

## Cổng quyết định và cổng dừng

| Mốc được đề nghị | Số ca | Khối mỗi ca | Giây mỗi ca | MiB đỉnh | MiB tệp ca |
|---|---:|---:|---:|---:|---:|
| 100.000 | 30, đúng thứ tự rút | 10 | 180 | 512 | 16 |
| 1.000.000 | 3 vị trí đầu | 100 | 600 | 768 | 32 |
| 10.000.000 | vị trí đầu tiên | 1.000 | 7.200 | 1.024 | 128 |

Hạn 7.200 giây ở mốc cuối thay cho đề xuất 3.600 giây ở NEXT. Các hạn cộng dồn cho mỗi ca qua kiểm, phục hồi và phát lại. Đo ở ranh giới thao tác, có thể phát hiện quá hạn sau khi một lần gọi thư viện kết thúc. Không cam kết ngắt tức thời. Khi lỗi kỹ thuật, tràn, lệch phiên bản, vi phạm lịch, chứng thư sai hay vượt hạn, phải giữ hồ sơ và dừng đợt. Không bỏ ca khó để tính lại. Đặt giám sát tài nguyên độc lập nếu cần trần cứng.

Phép kiểm duy nhất dùng đủ 30 ca đầu. G₀ = U_v0 − L_v0, G₁ = U_nested − L_pooled. Hạt đạt khi G₀ > 0, 5G₁ ≤ 4G₀ và L_pooled ≥ L_v0. G₀ bằng 0 tính trượt. Dùng đuôi siêu bội tại K = N/2, N = 2⁶². Từ 19/30 có đuôi 0,10024421, từ 20/30 có đuôi 0,04936857. Cần ít nhất 20/30 và đuôi không quá 1/20 bằng so sánh số nguyên. Đây là ngưỡng định trước, chưa có kết quả thống kê xác nhận. Các mốc sau dùng mẫu lồng để đo tải. Không coi khách hay khối là lần thử độc lập.

## Đối chiếu RDL-139

[probe.py](probe.py) thay một phản hồi trong từng ca riêng ở hạt 17, 1.000 hồ sơ, khối 250. [Tiền kiểm](preflight.json) ghi FAILED cho cả năm ca thử lỗi. Lượt sạch có G₀ = 4.050 và G₁ = 346 đồng.

| Phản ví dụ | Điều kiện chặn trước khi ghi | Số bước đã ghi hợp lệ |
|---|---|---:|
| pooled đầu rỗng giả | Số dòng khả dụng tính lại mâu thuẫn trạng thái | 6 |
| Khối thứ hai mất cột | Không còn cột có lượng dùng v0 và giá trị ít nhất bằng v0 | 2 |
| Thiếu giá v0 đầu | Thiếu một trong bốn giá hợp lệ | 1 |
| Số biến âm | Số biến khác số dòng khả dụng | 1 |
| LP success đúng nhưng status bằng 1 | Đòi đồng thời thành công và mã 0 | 5 |

Đã kiểm cả mất một cột khác trong khi giữ cột v0, nghiệm rỗng hợp lệ do trần bằng 0 và sai mã dừng. Sáu lượt 20.000 và 50.000 tái hiện đúng **3/63** lần tìm giá mã 2 đều ở khối đầu hạt 59. Cỡ 20.000 gặp ở v0 sau 7 vòng, free sau 6 vòng. Cỡ 50.000 gặp ở v0 sau 7 vòng. Ba lượt 1.000 có thêm 4/36 lần mã 2. Không có mã 1 trong đợt này. Mã 1 hoặc 2 không chứng minh hội tụ. Giữ nguyên giá hợp lệ khi khớp phản hồi và cận cục bộ, quét lại tất cả dòng để chứng nhận. Bất kỳ giá không âm thỏa cấu trúc cũng cho cận hợp lệ. Sai số tìm giá ảnh hưởng độ chặt.

### Cải tiến kiểm trước khóa

[scan.py](scan.py) sắp theo khách rồi lấy cực đại theo đoạn. Với v tính bằng nghìn đồng, tích chính xác cần làm tròn là v × 10⁹. Vì |v| ≤ 10.000, mọi số nguyên trong miền tích đều biểu diễn chính xác bằng binary64. Nếu tích đã làm tròn gần nhất không nguyên, tích thật nằm trong cùng khoảng giữa hai số nguyên liên tiếp. Nếu kết quả nhân là số nguyên, quay về phân số nhị phân chính xác và chia nguyên có hướng. Không bỏ dòng. Số dư cực đại có lựa chọn 0, tổng khối tối đa 10¹⁷ tick và tổng liên khối dùng số nguyên Python.

[Kiểm thử](test_trial.py) so bộ quét mới với vòng lặp vô hướng cũ trên từng dòng của 15 khối phân biệt ở ba hạt 50.000, bao gồm tiền tố 20.000. Dùng cả giá 0, giá khác nhau theo kênh và giá cực đại cho phép. So sát hai phía số nguyên bằng số thực liền kề. Thử sai dữ liệu, tính lại cột, LP, dừng khi hỏng, nối sau mất biên nhận, từ chối lùi mốc và cờ lặp. Phép đối chiếu các khối dùng chung bộ sinh, chưa thay thế thẩm định ngoài nhóm.

## Số đo phát triển và khuyến nghị

Máy thử Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. 27 kiểm thử đạt. `doctor` mất 7,80 giây tính từ lúc khởi tạo tiến trình ngoài. `dry` mất 96,34 giây theo cùng đồng hồ, trong đó thời gian đo từ khi nạp gói đến trước khi xuất JSON là 96,19 giây. Cả chín ca qua kiểm số học và phát lại. Sổ tạm có một lần ngắt và nối ở ca đầu, không phát sinh lỗi trên lượt sạch. Lịch tốt nhất sau dự phòng, cận trên và cận dưới từng phương án đều khớp [các ca nhỏ](../stream_bound/development.jsonl) và sáu bản dev của [RDL-134](../stream_scale/README.md).

Đơn vị G và ΔL là đồng. ΔL lấy pooled trừ v0. Cột vượt P đếm mốc cuối khối của free. Cột thời gian là tổng từng ca gồm chi phí soát cuối và phát lại, tính bằng giây. Đỉnh tiến trình cho toàn bộ diễn tập là 123,39 MiB.

| Hồ sơ | Hạt | G₀ | G₁ | ΔL | Vượt P | Giây |
|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 17 | 4.050 | 346 | 3.427 | 2 | 1,17 |
| 1.000 | 42 | 12.634 | 374 | 7.014 | 0 | 0,90 |
| 1.000 | 59 | 2.534 | 497 | 1.629 | 1 | 1,01 |
| 20.000 | 17 | 5.507 | 263 | 257 | 1 | 8,03 |
| 20.000 | 42 | 980 | 280 | 601 | 0 | 9,25 |
| 20.000 | 59 | 8.997 | 193 | 4.119 | 0 | 9,22 |
| 50.000 | 17 | 29.482 | 651 | 1.080 | 4 | 22,02 |
| 50.000 | 42 | 2.296 | 680 | 798 | 1 | 21,59 |
| 50.000 | 59 | 30.425 | 400 | 6.472 | 1 | 22,04 |

Không có ca trượt tiêu chí chính trên các mẫu đã biết này. Có sáu lịch free vi phạm P, trong đó cả ba lịch ở 50.000. Tổng chi phí lập và kiểm cả gói cao hơn chi phí đo riêng v0. Trung vị 50.000 cho lập gói hai lượt gồm cả v0 và free là 7,48 giây, kiểm số học 2,16 giây, tái tạo và kiểm đối chứng v0 riêng 2,79 giây, soát cuối 8,88 giây. Các trung vị tính riêng nên không nhất thiết cộng thành tổng trung vị. Đo v0 có kiểm chứng, ghi tạm và đối chiếu với gói mới. Số này không phải tốc độ bản thương mại hay chi phí riêng cho pooled.

So [lượt trước tối ưu](rehearsal_scalar.json), [dấu nguồn ban đầu](preflight_scalar.json) và [bảng so sánh](comparison.json). SHA-256 đối tượng gồm các dãy metrics theo mốc và vị trí giống hệt giữa hai bản. Dấu kế hoạch và đầu sổ thay đổi vì phiên bản và thời gian khác. Trung vị thời gian ở 50.000 giảm từ 36,86 xuống 22,02 giây, trung vị CPU từ 31,83 xuống 20,31 giây. Riêng 1.000 hạt 17 tăng từ 1,05 lên 1,17 giây. Mỗi cấu hình đo một lần, không tách được ảnh hưởng tải nền. Giữ nguyên cả hai báo cáo, không chọn lượt nhanh nhất.

**Ngoại suy trên mỗi ca, chưa chạy tải.** Nhân thời gian ba ca 50.000 với 2, 20, 200. Ước tính dung lượng từ tổng lớn nhất của byte ca và tệp v0 tạm. Dải thời gian là cực trị thực nghiệm nhân hệ số, không phải khoảng tin cậy.

| Quy mô | Trung vị trước tối ưu, giây | Trung vị mới, giây | Dải mới, giây | MiB tệp ước tính |
|---|---:|---:|---:|---:|
| 100.000 | 73,7 | 44,0 | 43,2–44,1 | 0,35 |
| 1.000.000 | 737,2 | 440,3 | 431,8–440,8 | 3,48 |
| 10.000.000 | 7.372,1 | 4.403,1 | 4.318,3–4.407,9 | 34,83 |

Chỉ xét duyệt mốc đầu sau phản biện. Với cả 30 ca 100.000, ước tính khoảng 22 phút chưa tính phí chung từng lệnh và kiểm chéo bên ngoài. Mốc 10 triệu có ngoại suy khoảng 73 phút mỗi ca, ngưỡng dừng 120 phút. Hai LP ở 50.000 chỉ tốn trung vị 0,012 giây trong lượt lập, mới có 5 khối. Chi phí LP, bộ nhớ thư viện và tệp chờ khi lên 1.000 khối có thể tăng phi tuyến. Không ngoại suy đỉnh RAM tuyến tính. Nếu số đo mốc trước không còn đủ dư địa cho hạn kế tiếp, không chuyển mốc. Không thay thuật toán hoặc nới hạn trong cùng đăng ký.

## Điều phối từ gốc kho

Diễn tập không cần danh sách mới. Chạy trong môi trường dự án, một luồng. Lệnh kiểm thử không được ghi bộ nhớ đệm chung.

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = '1'
& $py -B -X utf8 -m pytest -q -p no:cacheprovider research/scale_trial
& $py -B -X utf8 -m research.scale_trial doctor
& $py -B -X utf8 -m research.scale_trial dry
```

`doctor` kiểm công bố tệp bằng hard link, so cận với tối ưu nguyên ở ba bài 24 hồ sơ, kích hoạt năm ca âm trong sổ tạm tách riêng. `dry` đi qua ba cổng diễn tập, chủ động ngắt một lần, mở lại từ dấu đúng, kiểm số học, đo đối chứng và phát lại. Các tệp ca diễn tập chỉ tồn tại tạm, lưu JSON đầu ra để so sánh. Tốc độ và dấu sổ thời gian sẽ khác giữa các lần chạy.

### Chỉ dành cho bên điều phối khi có phê duyệt

Các lệnh sau **chưa chạy trên mẫu mới**. Các biến là dữ liệu từ biên bản bên ngoài, không có giá trị mặc định. Không đưa danh sách vào kho hoặc đối số dòng lệnh. Ghi đầu ra từng lệnh vào sổ riêng chỉ ghi nối dưới sự quản lý độc lập. Dùng trình đọc JSON bảo toàn số nguyên, đặc biệt với thời gian nano giây.

1. Hoàn tất phản biện, xác minh miền chọn chưa được sử dụng và khóa quy tắc rút trong [giao thức](PROTOCOL.md). Bên giữ mẫu chuyển riêng dấu SHA-256 của chính xác các byte mảng, 30 số nguyên theo thứ tự, không khoảng trắng, LF cuối. Lệnh dưới chỉ nhận dấu. Không có chức năng tạo hạt, xuất hạt hoặc thay thế vị trí lỗi.

```powershell
& $py -B -X utf8 -m research.scale_trial freeze --seeds-sha256 $seedDigest
```

2. Lưu giá trị `registration` trả về làm `$pin`. Công bố phiên bản mã, giao thức, bộ kiểm, tệp `registration.json` và dấu này trước khi mở danh sách. Tất cả lệnh ghi kế tiếp buộc khớp `--expect-head` của lần ngay trước đã xác nhận. Chỉ lần đầu dùng 64 số 0. Mã commit là SHA 40 ký tự thường, dấu biên bản duyệt mốc là SHA-256 64 ký tự thường. Kiểm thực tế mốc công bố và vai trò người duyệt ở ngoài công cụ. Chương trình chỉ ràng buộc các giá trị đã nhập.

```powershell
$head = '0' * 64
& $py -B -X utf8 -m research.scale_trial gate --registration-sha256 $pin --expect-head $head --stage 100k --git-commit $commit --review-sha256 $review
```

3. Sau mỗi lệnh ghi thành công, đối chiếu, lưu và cập nhật `$head` theo trường `head` mới. Trước khi chạy biết chắc `$seedFile` là đường dẫn tệp riêng đúng định dạng. Dấu sai khi đã mở ca sẽ kết thúc đợt. Dùng từng lệnh theo trạng thái, không chạy liền cả khối dưới.

```powershell
& $py -B -X utf8 -m research.scale_trial batch --registration-sha256 $pin --expect-head $head --seeds $seedFile --count 1
& $py -B -X utf8 -m research.scale_trial status --registration-sha256 $pin --details
& $py -B -X utf8 -m research.scale_trial check --registration-sha256 $pin --expect-head $head --seeds $seedFile
```

- READY hoặc PAUSED nhận `batch`. Khuyến nghị mỗi lệnh một ca để lưu mốc ngoài. Mặc định tối đa 30 ca trong cùng mốc. Thêm `--max-new 3` để tạm dừng có chủ đích sau ba bản ghi mới của ca, rồi dùng `batch` với dấu trả về để nối. Không dùng Ctrl+C làm thao tác tạm dừng thông thường.
- FULL chỉ cho `check` một lần. Lệnh kiểm toàn bộ ca của mốc rồi phát lại, sau đó mới ghi CHECKED và kết luận chính nếu đủ mẫu. `status --details` chỉ đọc sổ lô, không xác nhận lại dữ liệu ca hoặc cấp phép. Hạn chế truy cập sổ chi tiết để tránh xem điểm giữa chừng.
- Chỉ sau khi duyệt riêng, lặp `gate` với `--stage 1m`, rồi tương tự `10m`, dùng cùng commit, dấu sổ mới và dấu biên bản tương ứng. Trước khi chuyển mốc phải kiểm chéo độc lập toàn bộ mốc trước, dự báo lại chi phí LP, xem dung lượng thực và kiểm phục hồi. Không lấy kết quả thuận lợi làm điều kiện nâng mốc.
- OPEN còn dang dở sau mất tiến trình. Đối chiếu sổ ngoài, đầu sổ lô và chuỗi ca đến bước cuối còn nguyên, bao gồm các biên nhận và đuôi mới từ mốc đã tin cậy. Chỉ sau đó dùng lệnh bên dưới. `observed_case_head` trong status là dữ kiện đọc từ đĩa, tự nó chưa chứng minh đuôi đầy đủ. Thiếu căn cứ thì dừng. Nếu đã vào VERIFYING và bị ngắt, recover ghi thất bại. Không thể khởi động lại từ FAILED. Mã thoát 0 biểu thị thao tác hợp lệ, có thể bao gồm PAUSED hoặc một kết luận thống kê không đạt. Mã 1 báo lỗi thực thi hoặc đợt FAILED, mã 2 báo sai cú pháp.

```powershell
& $py -B -X utf8 -m research.scale_trial recover --registration-sha256 $pin --expect-head $head --case-head $trustedCaseHead
```

## Cách kiểm độc lập

[registration.py](registration.py) khóa phiên bản Python, nền hệ điều hành, các thư viện số và thông số máy, SHA-256 mã dự án, bộ sinh, mã kiểm chéo RDL-132/RDL-139, quy tắc và phụ thuộc. Nguồn văn bản chuẩn hóa CRLF thành LF. Tệp danh sách riêng so byte chính xác. JSON chứng thư dùng UTF-8, khóa tăng dần, không khoảng trắng và LF cuối. Hai tệp cùng vị trí không được ghi đè. Dấu phiên bản môi trường chưa chứng minh đồng nhất phần cứng hay toàn bộ thư viện nhị phân.

[runner.py](runner.py) khóa một người ghi và liên kết các tệp `private/NNNNN.event` bằng SHA-256 nội dung trừ trường sha256. Mỗi sự kiện gắn kế hoạch, thứ tự, mốc, vị trí từ 0, dấu trước, thời gian và nội dung. DONE ràng buộc dấu ca, dấu kế hoạch ca, chỉ tiêu và tài nguyên. CHECKED giữ chi phí phát lại. FAIL ghi lỗi rồi dừng. Nếu sự cố khiến không ghi được chính sổ, giữ mốc ngoài và báo trực tiếp, không tự tạo sổ mới. Dấu băm cục bộ không ngăn được thay toàn bộ sổ kèm dấu tự khai. Tệp trong private chứa kế hoạch có hạt, cần tách khỏi bản công khai kể cả khi đã có quy tắc bỏ qua.

[kernel.py](kernel.py) ghi từng ca ở `private/<mốc>_<vị trí hai chữ số>/`. Với B khối có 2B+3 bản JSON nén và biên nhận riêng. Bước 0 giữ kế hoạch, 1…B giữ v0 và lưới cột, B+1 giữ giá, phân bổ và bằng chứng LP, B+2…2B+1 giữ hai lịch mới cùng tổng tích lũy, bước cuối chốt kết quả. Dấu bước tính trên JSON trước nén có liên kết bước trước. Chỉ cho phép thiếu biên nhận cuối khi phục hồi và phải phát lại trước khi bổ sung. Bản phân bổ chỉ giải nén một lần trong mỗi lượt đọc, tránh giải nén B dòng cho từng khối.

[strict.py](strict.py) đếm dòng đủ điều kiện trước khi gọi bộ giải. Có dòng thì bắt buộc FEASIBLE/dual_repair và đúng số biến. Không có dòng mới nhận OPTIMAL/empty. Lưu mã dừng tìm giá từ chính phản hồi SciPy, số vòng, giá, dấu phản hồi, dựng lại cận cục bộ và lưới cột bằng cách gom riêng theo khách. Cả hai LP cần mã 0, kiểm phương trình, trọng số, trần và đối ngẫu. Không dùng mục tiêu LP hạn chế làm cận trên bài đủ. Bước kiểm số học tái sinh tất cả đề xuất, đọc lịch và tính lại cận không gọi bộ giải. Phát lại kiểm thêm nguồn gốc lịch, giá, trọng số và phản hồi. Hai lượt này dùng chung một số thành phần với tác giả, vẫn cần kiểm chéo bên ngoài.

Mỗi tick bằng 10⁻⁶ đồng. Sàn giá trị từng dòng đã chọn tạo cận dưới L. Với giá không âm qᵢ, phần dư của từng khách là giá trị làm tròn lên tốt nhất sau trừ tài nguyên, lấy tối thiểu 0. Cộng phần dư với Σ qᵢ·(Rᵢ − Rᵢ₋₁) rồi làm tròn lên thành U. Với Rᵢ là trần lũy kế cuối khối, tổng này tương đương Σ(qᵢ − qᵢ₊₁)·Rᵢ khi q sau khối cuối bằng 0. Giá giảm theo từng thành phần cho hệ số không âm nên chặn bài tiền tố P. Bài F chỉ có trần cuối, cần giá chung. Lịch free có thể vượt P. Không dùng giá nested cho F. Tính chính xác trên giá trị binary64 do P01 phát ra, không gán tối ưu khi còn khoảng cách.

Chỉ dùng cặp thô U_nested và L_pooled ở phép kiểm chính. Các báo cáo `prefix` và `final` chọn lịch khả thi tốt nhất và cận hợp lệ thấp nhất sau dự phòng. `gain` lần lượt là chênh lệch L của pooled và free so với v0. `tighten` là U_v0 trừ U_nested và U_shared. `loss` chặn OPT_F − OPT_P. `slack` và `free_max` xếp ba kênh trước, số đồng cuối. `search_codes` xếp số lần mã 0, 1, 2 và rỗng. `stopped` liệt kê khối từ 1, phương án, mã dừng và số vòng. Chỉ đếm lần lập chính, không nhân số lần khi kiểm lại.
