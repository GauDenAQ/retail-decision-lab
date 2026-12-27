# P11 mở rộng · Chọn gói thanh toán khi dòng tiền có thể quay về

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận nghiên cứu.** Giữ cách đối soát trực tiếp làm mốc. Chưa có bằng chứng để thay mốc này bằng cách ước tính phần tiền quay lại trong những ngày thiếu dữ liệu. Phương án mới giảm tỷ lệ cấp nhầm trong hai tình huống đầu, nhưng bỏ lỡ cơ hội nếu bản chất nguồn thu đổi. Chỉ tiêu đã chốt thấp hơn đối chứng **281,85 nghìn đồng mỗi danh mục 320 hộ trong 90 ngày**.

[Chạy ca minh họa](#chạy-lại) · [Giao thức](PROTOCOL.md) · [Mô hình và chứng minh](METHODS.md) · [Kết quả](evaluation.json) · [Bài tập](EXERCISE.md) · [Biên bản](HANDOFF.md)

## Thử nghiệm đo gì?

Hộ kinh doanh có thể nhận tiền thật từ người mua, chuyển nội bộ hay nhận lại tiền đã rút từ hôm qua. Cộng hết ghi có sẽ đánh giá quá cao nguồn tiền mới. Trong [bài viết về quản lý doanh thu](https://www.vietinbank.vn/quan-ly-doanh-thu-51-html), VietinBank nêu khó khăn khi đối chiếu nhiều kênh nhận tiền. Đó là bối cảnh đặt câu hỏi. Mọi hệ số dưới đây đều do nhóm giả định. Không dùng dữ liệu giao dịch thực hay đánh giá hành vi của người thật.

Một hạt sinh 320 hộ, 91 ngày lịch sử và 90 ngày chấm. Đầu ngày 1, chỉ xét đại diện đồng ý và có dưới hai liên hệ gần đây. Chọn QR hay QR kèm đối soát, trong 15, 30 hoặc 45 ngày. Mỗi hộ nhận tối đa một gói. Cùng quỹ 2.880 nghìn đồng, trả đủ chi phí kể cả khi hộ không phản ứng. Đối soát trực tiếp trừ tiền nội bộ và số tiền quay lại ghép được. Phương án mới chia số tiền ghép cho xác suất có đối soát rồi chặn ở tổng ghi có từ ngoài. Cả hai cùng tối ưu toàn bộ danh mục bằng quy hoạch động.

Mỗi hạt dùng chung lịch sử, giao dịch tiềm năng và mức sẵn sàng hoạt động cho mọi quyết định. Cùng một kế hoạch được chấm trong ba tình huống. **Ổn định** giữ cấu trúc nguồn tiền. **Quay vòng tăng** nâng tiền quay lại 70%, giảm tiền mua thật 20% và rút ngắn dư âm. **Đổi nguồn** chuyển khoản vốn sẽ rút rồi trả thành doanh thu mới từ bên ngoài. Tình huống cuối cố ý làm hỏng dự báo dựa vào lịch sử.

## Bằng chứng trên 100 hạt đánh giá riêng

Bảng ghi lãi ròng mô phỏng, đơn vị nghìn đồng trên cả danh mục trong 90 ngày, làm tròn đến nghìn. Lãi ròng gồm thu dịch vụ trên giao dịch mua tăng thêm và giá trị vốn giữ lại, đã trừ chi phí gói. Chưa tính chi phí thiết lập hệ thống. Mỗi dòng là một cách dùng cùng nguồn lực.

| Phương án | Ổn định | Quay vòng tăng | Đổi nguồn | Bình quân đều |
|---|---:|---:|---:|---:|
| Không hỗ trợ · `none` | 0 | 0 | 0 | 0 |
| QR đại trà đến hết quỹ · `uniform` | 1.712 | −528 | 5.596 | 2.260 |
| Dùng toàn bộ ghi có · `gross` | 2.921 | 361 | 15.539 | 6.274 |
| Chỉ trừ nội bộ · `bank` | 3.485 | 772 | 15.516 | 6.591 |
| Đối soát trực tiếp · `reference` | 6.477 | 2.996 | 13.775 | **7.750** |
| Chỉ dùng ngày có đối soát · `covered` | **8.319** | **4.517** | 9.149 | 7.328 |
| Ước tính phần thiếu · `candidate` | 8.096 | 4.320 | 9.988 | 7.468 |
| Cùng ước tính, chọn theo lãi trên chi · `greedy` | 6.254 | 2.716 | 7.989 | 5.653 |
| Cận biết trước từng kết quả · `perfect` | 9.227 | 5.134 | 17.300 | 10.554 |

Chỉ `perfect` được xem kết quả trước khi chọn và được đổi gói theo tình huống. Dòng này là cận trên. Chênh lệch tính trên số gốc, trước khi làm tròn. Xem [2.700 dòng chấm](evaluation.csv), [100 hiệu ghép](evaluation_clusters.csv) và [sổ ngày bình quân](evaluation_days.csv).

| Chênh lệch mới trừ đối soát trực tiếp | Trung bình | Khoảng t 95% | Thắng / hòa / thua |
|---|---:|---:|---:|
| Ổn định | +1.618,46 | [1.529,81 đến 1.707,11] | 100 / 0 / 0 |
| Quay vòng tăng | +1.323,43 | [1.247,98 đến 1.398,88] | 100 / 0 / 0 |
| Đổi nguồn | −3.787,44 | [−4.081,93 đến −3.492,95] | 0 / 0 / 100 |
| **Chỉ tiêu chính, ba trọng số bằng nhau** | **−281,85** | **[−351,46 đến −212,24]** | **25 / 0 / 75** |

Trung bình ba hiệu trong từng hạt trước, sau đó lấy 100 hạt làm đơn vị thống kê. SD mẫu 350,82. Trung vị −231,06. Phân vị 10% −697,87. Nhỏ nhất −1.486,43 và lớn nhất +345,17. Kiểm định t hai phía cho chỉ tiêu chính có p ≈ 2,03 × 10⁻¹². Các hàng riêng và đối chứng phụ chỉ để mô tả. Mẫu này được chốt riêng với 12 hạt phát triển, vẫn dùng cùng họ bộ sinh. Khoảng t phản ánh nhiễu giữa các hạt khi giữ giả định mô hình.

**Độ nhạy sau khi xem kết quả.** Gọi q là trọng số của đổi nguồn, hai tình huống kia cùng trọng số (1 − q)/2. Thay các số trung bình vào, chênh lệch là 1.470,94 − 5.258,38 q. Điểm đổi dấu khoảng 27,97%. Đây là phép tính mô tả. Thực nghiệm chưa ước lượng tần suất đổi nguồn ngoài đời. Giữ nguyên tiêu chí chính q = 1/3.

## Đọc sổ và hiểu hiệu quả sử dụng

Trong tình huống ổn định, tính tổng tử chia tổng mẫu trên cả 100 hạt. Cấp nhầm là tỷ lệ trên số hộ được chọn có ghi có tăng dương với ít nhất 80% số tăng do nội bộ hoặc tiền quay lại. Mẫu số bao gồm cả hộ không tăng giao dịch. Hộ tăng sử dụng có ít nhất ba ngày mua thật tăng thêm so với trạng thái tự nhiên. Hộ duy trì đạt điều kiện ấy riêng trong ngày 61–90. Chi phí và số dư dưới đây tính bằng nghìn đồng.

| Chính sách | Hộ được chọn bình quân | Cấp nhầm | Hộ tăng sử dụng bình quân | Chi / hộ tăng sử dụng | Duy trì trong số tăng sử dụng | Số dư tăng bình quân ngày |
|---|---:|---:|---:|---:|---:|---:|
| Đại trà | 192,00 | 27,57% | 171,81 | 16,76 | 14,13% | 80.068 |
| Toàn bộ ghi có | 52,45 | 60,21% | 52,42 | 54,94 | 80,43% | 78.174 |
| Đối soát trực tiếp | 53,76 | 25,89% | 53,73 | 53,60 | 80,38% | 179.224 |
| Ngày có đối soát | 52,22 | 0,00% | 52,17 | 55,20 | 80,79% | 246.062 |
| Ước tính phần thiếu | 52,79 | 4,03% | 52,75 | 54,60 | 80,91% | 236.856 |

- **Đọc sổ.** Với phương án mới ở tình huống ổn định, ghi có tăng 9.432.504 gồm mua thật 5.759.667, nội bộ 2.743.855 và tiền quay lại 928.982. Thu dịch vụ 8.639,50 cộng giá trị vốn 2.336,12 trừ quỹ 2.880, còn 8.095,62. Số dư ngày 90 là 159.516,42. Khoản lợi ích 4.451,77 sau ngày hết hỗ trợ riêng của từng hộ đã nằm trong giá trị trên, gồm cả tiền còn giữ từ những ngày trước.
- **Giá trị và độ phủ.** Cấp đại trà giúp nhiều hộ tăng sử dụng với chi phí mỗi hộ thấp hơn, song phần duy trì thấp. Khi quay vòng tăng, dùng toàn bộ ghi có cho lãi dương 361,20 nhưng số dư tăng bình quân lại âm 1.844,04. Hai mục tiêu có thể xung đột.
- **Phản biện phương án mới.** Chỉ dùng ngày có đối soát đạt kết quả cao hơn 223,28 ở tình huống ổn định và 197,42 khi quay vòng tăng. Dấu vết ghép sai, độ biến động giữa các ngày và cách chặn ước lượng đều có thể ảnh hưởng. Chưa có phép thử tách riêng tác động của từng nguyên nhân.
- **Giới hạn về kích hoạt.** Trong mẫu đánh giá, mọi cách đều ghi nhận 0 hộ mới vượt ngưỡng ba ngày mua nhờ ưu đãi so với không hỗ trợ. Chi phí trên một hộ mới kích hoạt để trống. Các số đo ở bảng chỉ phản ánh cường độ sử dụng tăng. Ngưỡng nhận nhầm là nhãn mô phỏng khi biết nguồn tiền, không có giá trị quy kết hành vi.

## Chạy lại

Từ gốc kho đã có môi trường theo [requirements.lock](../../requirements.lock). Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3 là bộ đã thử. Dùng một luồng số. Bản chạy tự đặt biến luồng trước khi nạp NumPy trong CLI.

```powershell
$py = ".venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
& $py -B -m research.merchant run --seed 5801
& $py -B -m research.merchant.inspect_case --seed 5801
& $py -B -m pytest research/merchant -q -p no:cacheprovider
& $py -B -m research.merchant study --phase development --check
& $py -B -m research.merchant study --phase evaluation --check
```

Muốn kiểm sổ đầy đủ, chọn một đường dẫn mới. Mã xuất từ chối ghi đè. Lệnh `audit` trả 0 nếu khớp, 1 nếu phát hiện sai. Tệp chỉ chứa số liệu giả lập.

```powershell
& $py -B -m research.merchant run --seed 5801 --out research/merchant/example-5801.json
& $py -B -m research.merchant audit research/merchant/example-5801.json
```

**Ca 5801 thuộc tập phát triển.** Khi đổi từ đối soát trực tiếp sang ước tính phần thiếu, 11 hộ mất gói, 12 hộ được thêm gói, 6 hộ đổi gói. Trong tình huống đổi nguồn, ba nhóm lần lượt đóng góp −3.816,56, +805,33 và +35,29. Riêng hộ mô phỏng 138 có tổng ghi có ngoài 235.150, ghép 103.650 với xác suất quan sát 51,75%. Phương án mới ước lượng 200.290,32 là tiền quay về rồi bỏ gói 6. Từ bỏ gói này giúp thêm 119,19 khi ổn định nhưng mất 1.294,98 khi đổi nguồn. `inspect_case` chọn trường hợp mất nhiều nhất để minh họa, không dùng ca này ước lượng hiệu quả trung bình.

**Kiểm lại.** Lệnh `study --check` tái tạo và so chính xác bốn tệp xác định sau chuẩn hóa xuống dòng. Mã băm của bản ghi chi tiết dùng số thực đầy đủ nên có thể khác giữa nền tảng hoặc bản thư viện. `test_results.py` kiểm độc lập các phép cộng, tỷ lệ và thống kê từ CSV với dung sai. Để dựng lại tệp còn thiếu ở bản sao riêng, có thể dùng `--write` thay `--check`. Không cần khóa lại. Tệp đo thời gian chỉ ghi lần đầu. Một lượt đánh giá mất 18,62 giây từ đầu vòng chạy đến khi tạo nội dung bảng, 101,70 MiB bộ nhớ làm việc đỉnh của tiến trình. [Thông số đo](evaluation_resources.json).

