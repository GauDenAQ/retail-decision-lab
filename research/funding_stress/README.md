# P03 · Vốn tái tục có mặt đúng ngày cần dùng không?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận phát triển.** Trong 30 danh mục giả lập, khi cả hai cách đều được cộng 20 điểm cơ bản năm, phương án khớp theo ngày tăng trung bình **2,42 triệu đồng mỗi danh mục** so với phương án khớp tổng vốn-ngày. Nếu nhu cầu chuyển sang ngày 31, chênh lệch trung bình đổi thành **−0,82 triệu đồng** và khoảng mô tả chứa 0. Kết quả phụ thuộc lịch nhu cầu giả định.

**Quyết định nghiên cứu.** Giữ hai cột độc lập trên bảng so sánh gồm giá trị tăng thêm và khả năng bù dòng tiền. Khi cả hai phương án được chọn cả ba mức ưu đãi, cách khớp theo ngày có điểm cao hơn 2,72 triệu đồng nhưng đỉnh thiếu sau đệm tăng bình quân **223,03 triệu đồng**. Phải kiểm cả thời gian thiếu, nguồn bù và phụ phí trước khi kết luận cách nào có lợi hơn. Đây là thí nghiệm phần mềm, chưa có kiểm định ngoài mẫu hay cơ sở lựa chọn lãi suất thực.

| Phạm vi | Thiết kế | Bằng chứng |
|---|---|---|
| Chính, ghi giả thuyết trước khi chạy | [20 điểm, 5 kịch bản](PROTOCOL.md), 30 hạt phát triển 4501–4530 | [Bảng tổng hợp](summary.json) · [750 dòng chấm](development.csv) · [Nghiệm và cận](development.jsonl) |
| Kiểm thêm sau khi xem kết quả chính | [Cùng mở 10, 20, 30 điểm](menu/SCOPE.md), chỉ kịch bản cơ sở | [Thuyết minh và phép kiểm](menu/README.md) · [Tổng hợp](menu/summary.json) · [Chứng cứ](menu/development.jsonl) |
| Độ nhạy hậu nghiệm | [Định giá thời gian thiếu vốn](bridge/SCOPE.md), giữ bốn lịch cơ sở | [Ngưỡng đổi dấu](bridge/README.md) · [Dữ liệu](bridge/development.json) |

Ba phần dùng cùng 30 hạt phát triển. Đơn vị thống kê là danh mục. Các đường mô phỏng ghép cặp trong một hạt và các kịch bản có chung nhiễu. Không nhân cỡ mẫu bằng số lần chấm.

## Chạy và kiểm

Từ gốc dự án với môi trường đã cài theo `requirements.lock`, chạy trong PowerShell. Các lệnh kiểm chỉ đọc dữ liệu.

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = $env:VECLIB_MAXIMUM_THREADS = '1'
& $py -B -m research.funding_stress.examples
& $py -B -m research.funding_stress.study --example 4501
& $py -B -m pytest -p no:cacheprovider -q research/funding_stress
& $py -B -m research.funding_stress.study --check
& $py -B -m research.funding_stress.menu.batch audit
& $py -B -m research.funding_stress.menu.batch check
& $py -B -m research.funding_stress.bridge.cost check
```

Lệnh `--example` chỉ nhận 4501–4530. `study --check` giải lại toàn bộ phần chính và so từng tệp sau chuẩn hóa xuống dòng LF. `menu.batch audit` kiểm chứng cứ có sẵn mà không gọi bộ giải. `menu.batch check` dựng lại cả nghiệm và giá dùng để kiểm cận. `bridge.cost check` lập lại sổ phụ phí. Xem [biên bản chạy và giới hạn tái lập](HANDOFF.md).

## Vì sao phải thay cách chấm?

[P03 gốc](../../projects/P03/README.md) đặt câu hỏi có bao nhiêu tiền gửi tăng thêm sau khi trừ người tự tái tục và tiền chuyển nội bộ. [Nghiên cứu P03 thích nghi](../../pilots/deposits/PROTOCOL.md) so một phương án dự báo bền vững với dự báo danh nghĩa. Cả hai cùng cho phép bù vốn-ngày trong một kỳ. [Báo cáo cũ](../../adaptive/REPORT.md) ghi chênh trung bình +6.625,06 nghìn đồng cho so sánh đó khi gộp các chế độ. Thí nghiệm hiện tại giữ cùng dự báo bền vững ở hai bên rồi thay **cách ghép thời gian**. Không cộng hai con số vì khác mục tiêu, đối chứng và mẫu.

**Một sai lệch từng xảy ra.** [Lần chạy P03 đầu](../../pilots/round1/README.md) dừng ở danh mục thứ 63. Bộ giải báo thành công với khoảng cách 0, nhưng nghiệm đối chứng danh nghĩa chỉ đạt 56.190,62 nghìn đồng trong khi cận trên là 61.857,32. Cận lỏng tự nó chưa nói nghiệm sai. Một lần giải chẩn đoán tìm được phương án khả thi tốt hơn, làm chênh lệch tưởng là 11.320,27 giảm xuống 3.897,91. Cả đợt bị loại, gồm 186 lượt kịch bản trước đó. Kết quả tổng hợp công bố dùng đợt thay thế. Nghiên cứu này không nạp danh sách xác nhận của đợt nào.

Bài học kỹ thuật là phải kiểm cả đối chứng. Vòng chính dùng hai phép duyệt hữu hạn. Phần lưới mở rộng dùng cận có thể kiểm độc lập, kể cả trường hợp có một nghiệm tốt hơn nằm bên ngoài các lựa chọn ưu tiên của thuật toán.

### Phản ví dụ tính tay

Giả sử cần 10 đơn vị tiền mỗi ngày trong ba ngày đầu. Biên 200 điểm năm, phí dư 25 điểm, bỏ qua mọi chi phí chung.

| Vốn có thể dùng | Tổng vốn-ngày | Khớp nếu gộp | Khớp theo ngày | Tử số lợi ích gộp | Tử số theo ngày |
|---|---:|---:|---:|---:|---:|
| 10 mỗi ngày, ngày 4–6 | 30 | 30 | 0 | 6.000 | −750 |
| 8 mỗi ngày, ngày 1–3 | 24 | 24 | 24 | 4.800 | 4.800 |

Chia hai cột cuối cho 3.650.000 để có giá trị theo đơn vị tiền ban đầu. Cách gộp chọn phương án đầu vì 30 > 24. Trong thực tế của ví dụ, toàn bộ 30 vốn-ngày ở phương án đầu đến sau khi nhu cầu kết thúc. Xem [examples.py](examples.py).

## Thiết kế có thể kiểm tay

Mỗi hạt sinh 8.000 hồ sơ. Chỉ dùng người có tiền gửi dương, đồng thuận và dưới hai lượt gần đây theo [bộ lọc](../../pilots/deposits/population.py). Gọi P là tổng gốc đủ điều kiện, bình quân 218,45 tỷ đồng trên 30 danh mục. Chọn một trong bốn hành động cho mỗi nhóm phân khúc × hoạt động × nửa tháng đến hạn, tối đa 12 nhóm. Có thể giữ nguyên hoặc mời tái tục 3, 6, 12 tháng. Cùng một nhóm nhận cùng một đề xuất.

- **Ngày**. Đáo hạn cũ tại d thuộc 1–30. Sổ mới hết hạn ở e sau số tháng theo lịch, tính lãi theo số ngày thực D = e − d chia 365. Vốn được dùng trên khoảng [d + trễ, e). Ngày e đã trả gốc. Trễ không lùi ngày trả. Mô hình dừng sau một lần tái tục.
- **Cam kết cứng**. Dự phòng 0,40 nghìn cho mỗi lượt mời cộng thưởng trên toàn bộ gốc được mời ngay cả khi tất cả đều nhận. Tổng cam kết tối đa 0,05% P. Gốc được mời theo kỳ tối đa 42%, 60%, 40% P. Dùng số nguyên với đơn vị 0,01 nghìn và mẫu số chung 3.650.000.
- **Gốc phát sinh**. Gọi R₀ là cờ tự tái tục, R₁ là cờ nhận nếu được mời, dùng cùng ngưỡng ngẫu nhiên và R₀ ≤ R₁. Với gốc A, số dư nguồn khác B và I = min(0,21 A, B), sản phẩm tăng A(R₁ − R₀). Nguồn vốn ròng tăng (A − I)(R₁ − R₀). Tất cả người nhận, kể cả người tự tái tục, đều hưởng thưởng.
- **Nhu cầu tăng thêm**. Ba khoản cần lần lượt 1,8%, 3,0%, 2,2% P trong 91, 182, 365 ngày, khởi đầu ngày 1, 12, 24. Nhu cầu có nhãn kỳ hạn. Việc gắn nhãn để trả biên cao hơn cho vốn phù hợp là giả định định giá, không ngăn bù tiền gốc giữa các kỳ trong sổ thanh khoản.

Với kỳ j, gọi Cⱼ là toàn bộ vốn-ngày ròng trong hợp đồng, Fⱼₜ là gốc có thể dùng, Qⱼₜ là nhu cầu. Hai mức khớp là

```text
M_gộp(j)   = min(Cⱼ, tổng theo ngày Qⱼₜ)
M_ngày(j)  = tổng theo ngày min(Fⱼₜ, Qⱼₜ)
```

Vì tổng Fⱼₜ ≤ Cⱼ nên M_ngày ≤ M_gộp cho cùng danh mục. Mỗi vốn-ngày khớp nhận biên sⱼ và tránh phí dư 25 điểm. Công thức chấm dùng nghìn đồng trên toàn kỳ.

```text
V = [Σⱼ {sⱼ Mⱼ − 25(Cⱼ − Mⱼ)}
     − Σᵢ {60 Iᵢ(R₁ᵢ − R₀ᵢ)Dᵢ + bᵢ Aᵢ R₁ᵢ Dᵢ}] / 3.650.000
    − 0,40 × số lượt mời
```

bᵢ là thưởng năm theo điểm cơ bản. Tích 60 I… là chi phí chuyển từ nguồn vốn nội bộ. Có thể kiểm riêng cho từng đường bằng đẳng thức

```text
V_gộp − V_ngày = Σⱼ (sⱼ + 25)(M_gộp(j) − M_ngày(j)) / 3.650.000 ≥ 0.
```

Đẳng thức nói về **hai phép chấm cùng một lịch**. Nó không bảo đảm lịch tối ưu dự báo theo ngày luôn thắng lịch khác khi mở nhãn.

### Giữ đối chứng ngang sức

`bucket` chọn tối ưu với M_gộp. `dated` chọn tối ưu với M_ngày. Cả hai nhận cùng hồ sơ, lịch dự kiến, dự báo xác suất, hạn mức, bốn đường biên và tiêu chí 80% trung bình có trọng số cộng 20% mức thấp nhất. Hai bên cùng xấp xỉ tác động chung bằng 5 nút Gauss–Hermite, ρ = 0,16. Mọi kết quả trong bảng chính bên dưới đều **chấm theo ngày** trên 128 đường nhiễu và 128 đường đối dấu sau khi đã chốt cả năm phương án.

`nominal` cũng tối ưu theo ngày nhưng dùng đường biên cơ sở và xác suất biên trực tiếp. So với nó đồng thời thay hai thành phần dự báo nên không thể quy toàn bộ chênh lệch cho riêng tiêu chí bền vững. `uniform` mời kỳ 6 tháng theo thứ tự mã nhóm trong giới hạn. `keep` không mời. Chỉ so với `uniform` có thể thổi phồng lợi ích vì quy tắc này không đánh giá chi phí cơ hội theo nhóm.


## Kết quả chính, 20 điểm

Điểm tăng thêm bình quân của danh mục tính bằng **nghìn đồng trên toàn kỳ**, sau phí liên hệ, thưởng, chuyển nội bộ và vốn không khớp. Khoảng t 95% dưới đây dùng 29 bậc tự do trên 30 hiệu ghép cặp, chỉ có ý nghĩa mô tả trong bộ phát triển.

| Kịch bản sau chốt | `bucket` | `dated` | Hiệu theo ngày trừ gộp | Khoảng t 95% | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| Cơ sở | 44.975,86 | 47.392,01 | +2.416,15 | [1.362,09 đến 3.470,21] | 27 / 1 / 2 |
| Vốn bị giữ 7 ngày | 42.422,94 | 44.698,83 | +2.275,89 | [1.240,02 đến 3.311,77] | 27 / 1 / 2 |
| Cả ba nhu cầu dời sang ngày 31 | 41.947,94 | 41.131,59 | −816,36 | [−1.745,04 đến 112,33] | 13 / 1 / 16 |
| Biên thấp, tương quan cao, trễ 7 ngày | 4.580,54 | 6.354,42 | +1.773,88 | [1.015,19 đến 2.532,58] | 27 / 1 / 2 |
| Đảo biên, tương quan cao | −8.671,46 | −7.124,19 | +1.547,28 | [−104,54 đến 3.199,10] | 20 / 1 / 9 |

Chỉ hàng đầu là phép so sánh chính đã chốt. Hiệu có độ lệch chuẩn 2.822,82, trung vị 1.796,87, phân vị 10% bằng 66,96, thấp nhất −769,99 và cao nhất 10.153,84. `dated` và `bucket` ra cùng lịch ở một hạt. Đảo biên làm cả hai có điểm bình quân âm so với không mời. Một hiệu dương giữa hai lịch vẫn có thể đi kèm thua lỗ.

**Khoản cải thiện đến từ đâu?** Nếu chấm lại hai lịch cơ sở bằng phép gộp, lịch theo ngày kém 766,60. Khi chấm đúng thời gian, phần khấu trừ do lệch ngày trung bình giảm từ 6.219,39 còn 3.036,64. Hiệu ròng vì thế là −766,60 + 3.182,75 ≈ 2.416,15. Có thể kiểm qua `bucket_score_k`, `timing_k` và `score_k`.

### Tách giá trị thương mại và rủi ro gốc

Giả lập cho phép bù gốc giữa các kỳ vào cuối ngày. Khoản cần bắc cầu là phần dương của tổng nhu cầu trừ vốn đang dùng được. Đệm giả định 2% P chỉ trừ một lần trên **tổng** thiếu mỗi ngày. `gap_k` là trung bình đỉnh còn lại sau đệm, `breach_rate` là tỷ lệ đường có ít nhất một ngày vượt đệm. `tail90_k` lấy trung bình 10% đỉnh thiếu cao nhất từng danh mục rồi mới bình quân 30 danh mục. Với 256 đường đồng trọng số, lấy 25 giá trị đầu và 0,6 giá trị thứ 26 theo thứ tự giảm dần, chia 25,6.

| Phương án cơ sở | Giá trị, nghìn đồng | Vượt đệm | Đỉnh sau đệm, tỷ đồng | Đuôi 10%, tỷ đồng | Ngày thiếu sau đệm |
|---|---:|---:|---:|---:|---:|
| Giữ nguyên | 0,00 | 100,00% | 10,922 | 10,922 | 377,00 |
| Đồng loạt 6 tháng | −18.956,86 | 100,00% | 1,883 | 3,580 | 218,93 |
| Dự báo danh nghĩa theo ngày | 45.608,32 | 98,87% | 4,007 | 6,095 | 91,29 |
| Gộp bền vững | 44.975,86 | 98,26% | 3,033 | 5,052 | 75,41 |
| Theo ngày bền vững | 47.392,01 | 96,04% | 2,936 | 5,005 | 72,06 |

- **Đỉnh hụt.** Hiệu cơ sở của hai lịch bền vững là −96,73 triệu đồng, khoảng mô tả [−244,97 đến +51,50] triệu. 20 danh mục giảm, 9 tăng, 1 bằng nhau. Chưa đủ căn cứ khẳng định giảm đỉnh ổn định. Mời đồng loạt có đỉnh thấp hơn nhưng thiếu lâu và điểm âm.
- **Hết hạn.** Một khoản 10 hết hạn đúng lúc nhu cầu 10 kết thúc không gây thiếu. Nếu còn phải dùng 5, đệm 2, phần còn thiếu là 3. Ngược lại, lịch nhu cầu dời sang ngày 31 có một ngày thiếu tất yếu. Nguồn 12 tháng chấm dứt muộn nhất ở đầu ngày 395, trong khi nhu cầu 2,2% P vẫn còn đến hết ngày này. Sau đệm còn thiếu ít nhất 0,2% P. Tỷ lệ vượt đệm 100% trong kịch bản đó là hệ quả cấu trúc.
- **Hành vi người tự tái tục.** Cơ sở giả định thời gian vốn của người vốn đã tái tục giống nhau ở hai trạng thái. Nếu họ mặc định chọn 6 tháng rồi đổi theo lời mời, đỉnh sau đệm của gộp và theo ngày tăng lần lượt lên 5,691 và 4,463 tỷ đồng. Đây là kiểm độ nhạy sổ gốc. Chưa định giá thay đổi kỳ của nguồn vốn nền.
- **Thanh khoản.** Gốc vào và ra được bù cuối ngày. Chi 100 trước khi thu 100 có thể hụt 100 trong ngày dù số dư cuối ngày bằng 0 ở cả hai thứ tự. Thí nghiệm chỉ có phần tăng thêm, thiếu bảng cân đối, luồng thanh toán theo giờ, tài sản thanh khoản, hạn mức bù, tài sản thế chấp và chi phí khẩn cấp đã kiểm chứng. Không suy từ xác suất vượt đệm sang xác suất một tổ chức mất khả năng chi trả.

### Kiểm tay hạt 4501 và hai ca thua

Hạt 4501 có 1.599 hồ sơ đủ điều kiện, P = 219.954.916,60 nghìn đồng. Hai cách duyệt cùng tìm thấy 1.288.302 lịch hợp lệ. Đối chứng gộp tối đa hóa đúng mục tiêu của mình ở 43.188,83. Dùng cùng dự báo nhưng ghép ngày, chính lịch ấy còn 34.488,42 so với 39.231,59 của `dated`.

Khi mở nhãn cơ sở, lịch theo ngày mời 816 lượt. Kiểm điểm theo nghìn đồng, dùng số chưa làm tròn trong [bảng chi tiết](development.csv).

```text
Lợi ích khớp                              123.550,80
Trừ phí vốn không khớp                       594,14
Trừ phí chuyển nguồn nội bộ                9.677,99
Trừ thưởng                                67.701,03
Trừ 816 × 0,40                               326,40
Còn lại                                   45.251,24
```

Trong 67.701,03 đã có 51.706,65 trả cho người tự tái tục. Không trừ lại phần này. Đối chứng đạt 41.882,94, chênh +3.368,30. Khi dời ngày nhu cầu, **cùng hai lịch** cho hiệu −2.457,64.

**Hạt 4512** là mức thua lớn nhất ở cơ sở. Hai lịch cùng mời 872 lượt. Chỉ đổi nhóm 8 từ 12 sang 6 tháng và nhóm 9 từ 6 sang 12 tháng. Lịch theo ngày được dự báo hơn 3.383,01 nghìn đồng khi cùng chấm theo ngày. Sau mở nhãn, lợi ích khớp giảm 111,24, phí vốn dư giảm 458,85, phí chuyển nội bộ giảm 270,68 và thưởng tăng 1.388,28. Kết quả thực nghiệm −769,99 nghìn đồng dù đỉnh thiếu giảm 234,46 triệu đồng. Hạt 4526 thua 512,78 nghìn, hạt 4524 hòa.

## Thuật toán và mức bảo đảm

1. [objective.py](objective.py) lập bảng dự báo cho 2¹² tập nhóm ở từng kỳ. Hai bên dùng cùng 5 nút chuẩn. Tích phân xấp xỉ trên kỳ vọng có điều kiện rồi mới áp ngưỡng không mô tả toàn bộ dao động riêng lẻ. Vì min(x,Q) lõm, chặn kỳ vọng có thể lạc quan hơn lấy kỳ vọng lượng khớp. Số điểm dự báo vì thế khác điểm trên các đường ẩn.
2. [search.py](search.py) tách hai nửa 6 nhóm. Mỗi nửa có 4⁶ trạng thái trước lọc. Không thể cứu một nửa đã vượt trần vì tất cả hệ số nguồn lực không âm. Ghép theo khối 64 dòng, so từng mục tiêu trên mọi cặp còn hợp lệ. Trường hợp xấu nhất vẫn tăng theo 4ⁿ.
3. [oracle.py](oracle.py) dựng lại nguồn lực theo từng người. Duyệt hợp S của hai nhóm kỳ 3 và 6 tháng, mọi tập con kỳ 3 trong S, rồi mọi tập kỳ 12 ngoài S. Mỗi bộ ba rời nhau xuất hiện đúng một lần. Kiểm số nghiệm, cực đại và quy tắc hòa cho ba mục tiêu. Hai cách khớp **36.091.140** phương án hợp lệ cộng dồn và 90 cực đại. Chúng dùng chung bảng mục tiêu cho lượt duyệt chính. Các lịch nộp được tính lại bằng một quy ước Gauss–Hermite khác, chỉ báo thời gian trực tiếp và bộ định giá P03 cũ.
4. [settle.py](settle.py) cộng sự kiện vào và ra. [ledger_review.py](ledger_review.py) dựng lại ma trận người × ngày và CVaR bằng cực tiểu theo ngưỡng. Kiểm 22 chỉ số ở mỗi dòng của 750 dòng cùng sổ đổi kỳ cơ sở. Kiểm chéo riêng phần gộp bằng [bộ chấm thích nghi](../../pilots/deposits/cash.py). Mốc kiểm sai khác là 10⁻⁶ với số thực của sổ, giới hạn cứng được so bằng số nguyên.

Đây là tối ưu trên bảng dự báo hữu hạn ở độ chính xác tính toán đã nêu. Không bảo đảm tối ưu trên tương lai ẩn. Chỉ tiêu gốc sau đệm được đo khi chấm. Việc thỏa cam kết chi thưởng không bảo đảm đủ tiền theo ngày.

## Điều cần kiểm trước một vòng nghiên cứu tiếp theo

- **Giữ cùng miền quyết định.** [Phép kiểm mở rộng](menu/README.md) cho thấy `dated` chỉ có 20 điểm thua đối chứng gộp đủ ba mức ở 20/30 hạt. Muốn tách tác động lịch thì hai bên phải có cùng quyền chọn.
- **Định nghĩa chi phí thiếu.** [Phép tính bắc cầu](bridge/README.md) cho ngưỡng đổi dấu trung bình khoảng 237 điểm năm ở lưới đủ ba mức khi có phụ phí riêng. Đây là ngưỡng toán học có điều kiện. Chỉ tính phụ phí nếu nó chưa nằm trong biên.
- **Mô hình thay thế.** Đưa số tiền rút từ nguồn dự phòng và hoàn trả vào biến quyết định giai đoạn hai. Giới hạn số dư rút theo ngày. Chỉ cho lịch sau điều chỉnh theo thông tin đã quan sát, các nhánh cùng lịch sử phải có cùng hành động. Ghi tách chi phí rút, thiếu chưa bù và CVaR đỉnh thiếu. Nếu không có nguồn bù khả thi, trả rõ thiếu tiền ngày nào. Đừng giả định có thể vay vô hạn để biến bài toán thành khả thi.
- **Phạm vi.** Ngày đáo hạn hiện sinh từ mã hồ sơ, độ co giãn cố định theo dấu dương, không rút trước hạn, không cạnh tranh, không tái tục lần kế tiếp. Cần kiểm thêm hành vi đổi kỳ, trễ riêng theo khách, nhu cầu nền và tương quan giữa nhu cầu với khả năng giữ vốn. Trước vòng xác nhận riêng phải chốt lại mục tiêu, đối chứng, lịch phát sinh và tiêu chí dừng, không chọn hạt từ kết quả phát triển.

Xem [nguồn kỹ thuật và phần đã đối chiếu](SOURCES.md), [kiểm thử](test_dates.py), [biên bản](HANDOFF.md).

