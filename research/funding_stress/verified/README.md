# Kiểm lịch tái tục trước khi tính phụ phí

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng `research.funding_stress.verified` để kiểm các lịch cơ sở của [nghiên cứu gốc](../README.md). Chương trình chỉ đọc, không gửi lời mời hoặc kết nối hệ thống thật. Chỉ có 30 hạt phát triển 4501–4530. Các hàm gốc vẫn giữ hành vi cũ để [tái hiện lỗi lịch sử](../../../quality/funding_review/README.md).

## Xem nhanh dưới góc độ kinh doanh

Từ gốc dự án, mở PowerShell và chạy cùng một hồ sơ với hai mức phụ phí năm.

```powershell
$py = ".venv/Scripts/python.exe"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = $env:VECLIB_MAXIMUM_THREADS = "1"
$base = & $py -B -X utf8 -m research.funding_stress.verified example 4501 0
if ($LASTEXITCODE -ne 0) { throw $base }
$fee = & $py -B -X utf8 -m research.funding_stress.verified example 4501 250
if ($LASTEXITCODE -ne 0) { throw $fee }
(ConvertFrom-Json $base).dated_minus_bucket_k
(ConvertFrom-Json $fee).dated_minus_bucket_k
```

Hiệu bằng điểm lịch khớp theo ngày trừ điểm lịch khớp tổng vốn-ngày. Số dương có lợi cho lịch theo ngày. Đơn vị nghìn đồng trên toàn kỳ. Hai cột giữ nguyên lời mời và chỉ đổi giả định chi phí bù vốn.

| Lựa chọn khi lập lịch, hạt 4501 | Không phụ phí | Phụ phí 250 điểm |
|---|---:|---:|
| `fixed` chỉ cộng 20 điểm | +3.368,30 | +7.737,31 |
| `full` cho phép 10, 20 hoặc 30 điểm | +4.238,16 | −4.102,71 |

Trong lưới ba mức, lịch theo ngày có lợi trước phụ phí nhưng thiếu tích lũy khoảng 168,08 tỷ đồng × ngày, so với 46,30 của lịch gộp. Tại 250 điểm, thứ hạng đảo lại. Lịch theo ngày ở lưới chỉ 20 điểm lại cần ít vốn bù hơn đối chứng của mình.

1. Trong `methods`, hai tên `bucket` và `dated` chỉ lưới ba mức. Hai tên có đuôi `20` chỉ lưới một mức. Mức thưởng trong lịch khác phụ phí bù vốn. Phụ phí nhận 0, 25, 100, 250 hoặc 500 điểm cơ bản năm.
2. Đọc `score_k` trước phụ phí, `gap_k` là đỉnh thiếu bình quân sau đệm, `days_short` là số ngày thiếu bình quân, `shortage_k_days` là tổng thiếu theo ngày bình quân. Không lấy tích hai số bình quân để thay cho tổng thiếu.
3. Đọc `score_vs_keep_k` so với giữ nguyên có điểm 0. `adjustment_vs_keep_k` bằng phụ phí nhân chênh lệch tổng thiếu của giữ nguyên và lịch đã chọn, chia 3.650.000. Điều chỉnh dương là tiết kiệm chi phí bù tương đối. Nếu chi phí đã nằm trong biên thì dùng mức 0 để tránh tính trùng.
4. So với giữ nguyên và kiểm giới hạn nguồn bù trước khi diễn giải chênh lệch. Kịch bản giả định bù đủ mỗi ngày. Không tự chọn lịch theo một hạt hoặc mốc hòa vốn. [Phản biện về đảo biên và bất định](../../../quality/funding_review/README.md) giải thích vì sao lịch có hiệu dương vẫn có thể lỗ.

## Hướng dẫn kiểm nghiên cứu

```powershell
& $py -B -X utf8 -m research.funding_stress.verified check
& $py -B -X utf8 -m quality.funding_review.comparison
& $py -B -X utf8 -m quality.funding_review
& $py -B -X utf8 -m pytest research/funding_stress quality/funding_review -q -p no:cacheprovider
```

- `check` chấm lại 120 lịch cơ sở và 30 mốc giữ nguyên, đối chiếu bảng phụ phí ghép cặp ở năm mức. Kiểm cận hai lịch mở rộng bằng chứng cứ có sẵn. Không chạy lại bộ tối ưu hay tối ưu mới theo phụ phí. Chỉ hạch toán thêm ở cơ sở như [phạm vi đã chốt](../bridge/SCOPE.md).
- `comparison` chạy đúng các ca sai trên bản lịch sử và bản bổ sung. Lệnh `quality.funding_review` kiểm độc lập cả năm tình huống ở mức 20, cận nguyên, lưới mở rộng và độ nhạy phí. Xem [lệnh tái lập gốc](../HANDOFF.md) nếu cần chạy lại bộ giải.
- `export 4501` trả một bộ hồ sơ JSON gồm ba mục `main`, `menu`, `bridge`, mỗi mục có cảnh báo. `verify 250` đọc đúng một bộ qua đầu vào chuẩn UTF-8, tối đa 128 KiB. Ví dụ dưới đây chuyển byte trực tiếp để tránh trình lệnh đổi bảng mã.

```powershell
& $py -B -X utf8 -c 'import subprocess as s,sys; cmd=[sys.executable,"-B","-X","utf8","-m","research.funding_stress.verified"]; raw=s.check_output(cmd+["export","4501"]); s.run(cmd+["verify","250"],input=raw,check=True)'
```

Mã thoát 0 khi khớp, 1 nếu hồ sơ hoặc tham số lỗi. Chỉ nhận bản sao đã công bố. Từ chối kế hoạch tự tạo, trường thừa hoặc thiếu, khóa JSON trùng, kiểu sai, số không hữu hạn và số thập phân bị mất độ chính xác. Không nhập dữ liệu khách hàng. `export` chỉ đọc bản có dấu đúng, còn `example` và `verify` tính lại kết quả.

## Tích hợp đúng điểm vào

Chuyển các lời gọi nhận hồ sơ sang [verified.api](api.py).

| Thao tác | Hàm trong `research.funding_stress.verified.api` | Điều kiện |
|---|---|---|
| Kiểm lịch thay cho `menu.batch.measure` | `measure(row, supplied)` | Hồ sơ chính và hai lịch trong `menu.plans` |
| Dựng sổ thay cho `bridge.cost.one` | `one(old, new)` | Hồ sơ chính và mở rộng cùng hạt, đúng bản khóa |
| Kiểm thiếu vốn cơ sở thay cho `settle.bridge` | `bridge(supply, need, buffer)` | Mảng NumPy thực không âm, hữu hạn, cùng trục ngày và đóng sổ về 0. Đệm là số Python hữu hạn không âm. Có thêm tổng thiếu vốn-ngày |
| Kiểm trọn hồ sơ và định giá | `verify_case(case, bp=0)` | Nhận bộ ba như `export`. Để phát hiện khóa trùng cần kiểm JSON gốc qua `verify` |
| Kiểm toàn bảng cơ sở | `check_all()` | Chỉ đọc bằng chứng đã đóng băng |

[contract.py](contract.py) so sáu dấu SHA-256 chuẩn hóa LF trước khi phân tích tệp, kiểm mã nguồn và phạm vi gốc, rồi so đệ quy cả khóa, kiểu, thứ tự danh sách và giá trị với hồ sơ đúng hạt. Chỉ bản tin cậy được đưa tới phép kiểm cận. Dấu giúp phát hiện thay đổi so với bản đã biết, không xác thực tác giả.

Sau khi kiểm chứng cứ và chấm lại bằng phép đo gốc, chương trình dựng thêm một sổ từ quyết định, dùng phân vị chuẩn và ma trận người × ngày. Thưởng áp trên toàn bộ khoản nhận, phí chuyển nội bộ chỉ tính phần phát sinh, thu lợi trên vốn ròng khớp kỳ và ngày. Phí liên hệ tính cho mọi lượt mời. Phần thiếu tính trên tổng vốn sau đệm 2% một lần mỗi ngày. Sổ tự tính `score_k` để định giá. Không đưa sổ đổi kỳ tự nhiên có thể âm qua hàm dành cho cơ sở.

Trước khi làm tròn tám chữ số, so điểm và chỉ tiêu rủi ro với sai số tuyệt đối dưới 10⁻⁷, tích lũy thiếu dưới 10⁻⁶ và tích lũy giữ nguyên dưới 4 × 10⁻⁶ nghìn đồng × ngày. Bảng thống kê phụ phí dùng ngưỡng 10⁻⁶. Bản chấm gốc sau làm tròn phải khớp đúng bản khóa. Sai khác nền tảng có thể khiến kiểm dừng, không tự thay dấu hoặc hạ chuẩn. [Các ca hồi quy](test_verified_funding.py) có cả tình huống hai sổ cùng mang một điểm sai.
