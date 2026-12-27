# Kiểm chéo lịch tái tục và phụ phí bù thiếu vốn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận của người kiểm tra.** Tái lập được mục tiêu, cận, chi phí và các bảng kết quả trên 30 hạt phát triển 4501–4530. Không thấy lịch vi phạm trần hoặc điểm sai trên bộ đã công bố. Còn ba điểm yếu khi đưa dữ liệu lỗi vào các hàm riêng. Chưa nên dùng các hàm đó như cổng nhận hồ sơ bên ngoài. Chưa có xác nhận ngoài mẫu.

Phạm vi gồm [giao thức gốc](../../research/funding_stress/PROTOCOL.md), [ba mức thưởng](../../research/funding_stress/menu/SCOPE.md) và [phụ phí](../../research/funding_stress/bridge/SCOPE.md). Hai phần sau đều là phân tích bổ sung chỉ ở cơ sở. Phần kiểm này cũng là hậu kiểm, không sinh hạt mới.

## Cập nhật sau sửa RDL141

Để kiểm hồ sơ hoặc tính phụ phí, dùng [luồng đã sửa và hướng dẫn kinh doanh](../../research/funding_stress/verified/README.md). Chỉ nhận các lịch đã công bố ở cơ sở. Bản gốc và [bốn quan sát lịch sử thuộc ba loại lỗi](probes.json) vẫn giữ nguyên cho mục đích tái hiện. Không dùng trực tiếp ba hàm cũ để nhận hồ sơ. Phần kết luận RDL133 và các bảng dưới đây mô tả phiên bản lịch sử.

- [Bản sửa](../../research/funding_stress/verified/api.py) chặn điểm thay thế, trường lạ trên cả lịch lẫn chứng cứ giá và đệm vô hạn. Chấm lại từ hồ sơ và từng lựa chọn trước khi tính phí bù. Chỉ tiêu cơ sở được kiểm thêm bằng sổ vốn-ngày. Không thay nghiệm, bộ giải, giao thức hay bằng chứng khóa.
- [So sánh hai phiên bản](comparison.py) nạp lại đúng hạt 4501, kiểm lại kết quả lịch sử, đưa các biến thể sai qua bản mới và đối chiếu cả hồ sơ hợp lệ ở mức 250 điểm. Các trường trong `historical` là hành vi cũ. Bốn giá trị `true` trong `verified_rejections` là bốn ca bị chặn trong bản sửa.
- [Kiểm hồi quy](test_r141_replay.py) đối chiếu toàn bộ bảng cơ sở sau sửa với [kết quả độc lập RDL133](evidence.json) ở các mức phí chung. Bộ kiểm nguồn yêu cầu đồng thời [41 dấu gốc](sha256.json) và [6 dấu bổ sung](verified_sha256.json). Hai tập không thay thế nhau.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -X utf8 -m quality.funding_review.comparison
& $py -B -X utf8 -m research.funding_stress.verified check
& $py -B -X utf8 -m pytest research/funding_stress quality/funding_review -q -p no:cacheprovider
```

**Biên bản kiểm RDL141.** Trên Windows, CPython 3.10.7, một luồng số, 101 kiểm thử qua trong 21,74 giây. Bốn lệnh gốc `study --check`, `menu.batch audit`, `menu.batch check` và `bridge.cost check` đều khớp. Lệnh `comparison` tái hiện rồi chặn cả bốn biến thể. Lệnh `verified check` kiểm 120 lịch, khớp ngưỡng 237,14449928 và 1.357,64128321 điểm cơ bản. Lệnh `quality.funding_review` tái lập 36.091.140 lịch khả thi ở lưới 20. Đã chạy cả ví dụ và vòng xuất rồi nhập lại hồ sơ JSON. Chưa kiểm bản bổ sung trên hệ điều hành khác.

## Kết quả có ý nghĩa gì cho người chọn lịch?

Đơn vị là nghìn đồng trên toàn kỳ, trung bình theo danh mục. Cả hai lịch trong bảng chỉ mời với mức cộng 20 điểm cơ bản năm. Hiệu bằng điểm khớp theo ngày (`dated`) trừ điểm khớp tổng vốn-ngày (`bucket`). Mỗi lịch được chốt một lần trước khi chấm các tình huống. Giữ nguyên có điểm tăng thêm bằng 0.

| Tình huống | Gộp | Theo ngày | Hiệu | Khoảng t 95% mô tả của hiệu | Số danh mục theo ngày âm |
|---|---:|---:|---:|---:|---:|
| Cơ sở | 44.975,86 | 47.392,01 | +2.416,15 | [1.362,09 đến 3.470,21] | 0/30 |
| Trễ 7 ngày | 42.422,94 | 44.698,83 | +2.275,89 | [1.240,02 đến 3.311,77] | 0/30 |
| Cả ba nhu cầu bắt đầu ngày 31 | 41.947,94 | 41.131,59 | −816,36 | [−1.745,04 đến 112,33] | 0/30 |
| Biên thấp, tương quan cao và trễ | 4.580,54 | 6.354,42 | +1.773,88 | [1.015,19 đến 2.532,58] | 8/30 |
| Đảo biên, tương quan cao | −8.671,46 | −7.124,19 | +1.547,28 | [−104,54 đến 3.199,10] | 22/30 |

- **Cơ sở.** Lịch theo ngày thắng 27, hòa 1 và thua 2. Ở hạt 4512, cùng chấm dự báo theo ngày thì lợi thế là 3.383,01. Khi thực hiện, lợi ích khớp giảm 111,24 và thưởng tăng 1.388,28. Tiết kiệm phí dư 458,85 và chuyển nội bộ 270,68, số lượt mời giữ nguyên. Cộng lại được −769,99. Đỉnh thiếu sau đệm vẫn giảm khoảng 234,46 triệu đồng.
- **Đảo biên.** So với giữ nguyên, lịch theo ngày mất trung bình 7,12 triệu đồng. Mức hơn đối chứng gộp không đủ để quyết định mời. Biên và tương quan cùng đổi nên không tách riêng được nguyên nhân.
- **Dịch lịch.** Ở ngày 395, khoản đến hạn muộn nhất đã rời sổ nhưng nhu cầu dài vẫn còn tới hết ngày 395. Sau đệm 2% P còn thiếu tối thiểu 0,2% P trên mọi đường của kịch bản ngày 31. Đó là hệ quả của giả định ngày, kể cả khi khâu mời hoạt động tốt.
- **Phí và rủi ro.** Lịch theo ngày cơ sở trả thưởng trung bình 67.638,12, gồm 51.031,42 cho phần tự tái tục. Khoảng 96,04% đường vượt đệm ít nhất một lần. Vì vậy cần xem cả số ngày thiếu, lượng thiếu tích lũy và đỉnh thiếu. Không quy tỷ lệ này thành xác suất mất thanh khoản của một tổ chức.

## Kiểm độ nhạy của ngưỡng phí

Với cùng danh mục, đặt X là hiệu điểm trước phụ phí, Y là hiệu tổng thiếu sau đệm theo nghìn đồng × ngày chia 3.650.000. Tại phụ phí b điểm cơ bản năm, hiệu là X − bY. Phần so với lịch giữ nguyên triệt tiêu. Chỉ tính b khi đây là phụ phí riêng chưa hạch toán trong biên. Giả định nguồn bù đủ lớn, điều chỉnh mỗi ngày. Giữ nguyên quyết định khi đổi b.

| Miền | Hiệu khi b = 0 | Hiệu khi b = 250 | Điểm hòa vốn của trung bình | Khoảng bỏ lần lượt một hạt | Tập b không âm mà khoảng t của hiệu chứa 0 |
|---|---:|---:|---:|---:|---:|
| Chỉ 20 | +2.416,15 | +1.971,23 | 1.357,64 | [975,31 đến 2.293,86] | từ 400,67 trở lên |
| 10, 20 hoặc 30 | +2.719,65 | −147,43 | 237,14 | [219,75 đến 254,04] | [157,67 đến 355,01] |

**Hậu kiểm bổ sung.** Tỷ số trung bình X trên trung bình Y rất nhạy khi mẫu số gần 0. [stats.py](stats.py) giải trực tiếp bất đẳng thức Fieller dưới đây với n = 30 và t là phân vị 97,5% của phân phối t có 29 bậc tự do. Dùng phương sai và hiệp phương sai mẫu của các cặp cùng hạt.

```text
(mean(X) − b mean(Y))² ≤ (t²/n) × (var(X) − 2 b cov(X,Y) + b² var(Y)).
```

Đây là phép đảo khoảng t mô tả của từng hiệu, giả định các danh mục độc lập và xấp xỉ t phù hợp. Hai đầu hữu hạn đều được thế ngược. Với mức 20, khoảng của chênh lệch vốn-ngày chứa 0 nên không có cận trên hữu hạn trong phép đảo này (`null` trong [kết quả](evidence.json)). Các giá trị cao là ngoại suy tuyến tính. Khoảng bỏ một hạt chỉ mô tả độ nhạy của ước lượng điểm.

Khi mở cả ba mức, lịch theo ngày cần thêm trung bình 41.859.348,55 nghìn đồng × ngày sau đệm. Mỗi điểm phí làm mất 11,47 nghìn đồng lợi thế. Ở 250 điểm, khoảng hiệu [−1.220,26 đến +925,40] chứa 0. Ở 500 điểm, hiệu trung bình −3.014,51 với khoảng [−4.832,95 đến −1.196,07]. Chưa có phép thử tương ứng cho ba mức trong đảo biên.

**Nhiễu mô phỏng.** Mỗi hạt có 128 cặp đối dấu, dùng chung đường giữa hai lịch. Tính hiệu mỗi đường rồi lấy trung bình hai đường trong cùng cặp. Nếu phương sai mẫu của 128 giá trị là vᵢ thì sai số chuẩn có điều kiện của hiệu chung là √(Σ vᵢ / 128) / 30. Ở cơ sở, kết quả là 122,51 nghìn đồng cho mức 20 và 114,66 nghìn đồng cho ba mức. Đại lượng này giữ cố định hồ sơ và nhãn ẩn. Khoảng t chính dùng 30 hiệu giữa danh mục, đã bao gồm dao động của lần mô phỏng. Không cộng sai số này thêm lần nữa và không xem 7.680 đường là từng ấy danh mục độc lập.

## Khuyến nghị cho lần thử tiếp theo

1. Giữ lựa chọn không mời. Trước khi chốt lịch, yêu cầu đầu vào mô tả thời điểm cần vốn, độ trễ có thể xảy ra, chi phí bù còn thiếu trong biên và hạn mức nguồn bù. Nếu thiếu, chỉ trình bày độ nhạy.
2. So sánh các lịch trên cùng miền thưởng. Dùng dải phí và kịch bản bất lợi định trước để sàng lọc cả điểm so với giữ nguyên và đỉnh thiếu sau đệm. Không dùng mốc 237,14 làm quy tắc tự động. Không chọn lại sau khi nhìn thấy tình huống chấm.
3. Trong một thử nghiệm mới, đưa chi phí bù và trần nguồn bù vào mục tiêu và ràng buộc ngay lúc lập lịch. Giữ các lịch hiện tại làm đối chứng. Chốt trước cách xử lý khi mọi lịch đều vượt trần, rồi kiểm riêng các tổ hợp biên, tương quan, độ trễ và chuyển kỳ tự nhiên. Đây là đề xuất chưa được kiểm nghiệm.

## Cách kiểm độc lập và giới hạn

[inputs.py](inputs.py) chỉ dùng lại [bộ sinh thế giới](../../src/retail_lab/world.py) để khôi phục chính hồ sơ và luồng nhiễu của từng hạt. Đây là phụ thuộc chung. Chương trình chính không gọi mã lập lịch, định giá hoặc chấm của tác giả. Đối chiếu chữ ký đầu vào, chữ ký quyết định, thứ tự nhóm, kiểu số, mặt nạ, giới hạn từng kỳ, ngân sách nguyên và hai quy tắc giữ nguyên, mời tuần tự. Đối chiếu từng ô JSON và CSV. Chữ ký chỉ xác định bản đầu vào, không chứng minh lịch sử chạy.

**Tối ưu dự báo.** [pricing.py](pricing.py) dựng lại 108 lựa chọn và quyền bỏ qua. Đếm ngày bằng lịch tháng 10/2026, được 92, 182, 365 ngày hợp đồng. Nhu cầu kỳ đầu chỉ dài 91 ngày. Dùng năm nút chuẩn 0 và ±√(5 ± √10) với trọng số giải tích, thêm dòng xác suất biên cho lịch danh nghĩa. Mô hình bền vững xét 80% bình quân và 20% đường xấu nhất. Cận áp dụng cho phép xấp xỉ đó. Vì hàm min lõm, lấy kỳ vọng vốn rồi chặn có thể đánh giá cao phần khớp.

- **Một mức.** Mở dần từng nhóm theo thứ tự tiền cam kết giảm dần, mỗi nhóm chỉ chọn một lần. Loại tiền tố đã vượt trần vì các khoản dùng tiếp đều không âm. Bảng giá trị theo tập nhóm của mỗi kỳ cho phép cộng từng đường rồi mới lấy min. Hai đường cao hơn đường thứ hai ở mọi kỳ không thể làm giảm min. Đối chiếu 36.091.140 lịch hợp lệ cộng trên 30 hạt và 90 giá trị tối ưu. Thử thêm cách duyệt trực tiếp 4³ phương án trên ba nhóm của hạt 4501.
- **Ba mức.** Kiểm miền giá, trọng số và hệ số trước khi dùng chứng cứ của tác giả. Với c là giá bình quân lồi trên các đường đã điều chỉnh, 0 ≤ θ ≤ c, có c min(1,x) ≤ θx + c − θ. Với H là ma trận sử dụng chia trần, thêm λ·(1 − Hx) ≥ 0 cho phương án khả thi, λ ≥ 0. Gọi mⱼ là giá trị tuyến tính của mỗi lựa chọn sau khi trừ phí và giá nguồn lực. Chọn tối đa riêng theo nhóm, kể cả m = 0 khi bỏ qua, cho cận U = Σ nhóm max m + Σ(c − θ) + Σλ. Nếu tổng mất m so với các cực đại nhóm lớn hơn U trừ điểm lịch nộp cộng 10⁻⁵ thì không thể tốt hơn. Chỉ cắt bằng điều kiện này và trần nguyên, không dùng ước lượng tài nguyên thừa ở các nhóm chưa chọn. Chấm lại 1.092.232 lá gộp và 40.518 lá theo ngày còn lại, bắt buộc gặp chính lịch nộp và khớp cả 60 tối ưu. Không chứng minh bộ nhân là nghiệm đối ngẫu tốt nhất. Đếm lại `split_examined`, còn `examined` của cách cắt khác chỉ kiểm nằm trong [1, số lá đã chấm].
- **Độ chính xác.** Số thực có dung sai, không phải chứng minh hữu tỷ. Điểm dự báo và sổ chính dùng sai số tuyệt đối 10⁻⁷, kiểm lá toàn miền dùng 10⁻⁵ nghìn đồng. Số nguyên giới hạn phải đúng tuyệt đối. Giới hạn công việc chứng nhận là 60 triệu lượt mở lựa chọn mỗi bài, vượt thì dừng báo lỗi.

**Kết quả sau chốt.** [flows.py](flows.py) so biến chuẩn trực tiếp với phân vị, giữ phần tiền chuyển nội bộ và phần gốc mới bằng số nguyên đơn vị 10⁻⁴ nghìn đồng. Gom theo ngày đến hạn gốc. Tại ngày t, một khoản có hiệu lực khi t − D < d ≤ t − trễ. Lấy hiệu hai tổng tiền tích lũy, nhân độ dài các khoảng không đổi rồi kiểm bảo toàn gốc-ngày. Chỉ phần tăng ròng sinh lợi. Toàn bộ người nhận được trả thưởng, mọi lượt mời chịu 0,40 nghìn đồng. Phí vốn dư 25 điểm gồm cả thời gian bị khóa. Phí chuyển nội bộ 60 điểm chỉ áp lên phần chuyển của các khoản phát sinh thêm. Đệm 2% P áp một lần cho tổng thiếu cuối ngày. Kiểm đuôi 10% bằng phân vị cộng mười lần phần vượt trung bình, đối chiếu cách lấy 25 đường và 0,6 đường kế tiếp.

[replay.py](replay.py) so 22 chỉ tiêu trên 750 dòng, sổ đổi kỳ tự nhiên về 6 tháng, 120 dòng ba mức và đối chứng, 120 dòng phụ phí và 30 tích lũy giữ nguyên. Chênh lớn nhất trong 750 dòng là 7,46 × 10⁻⁹ trở xuống. Tích lũy vốn-ngày dùng dung sai tuyệt đối 10⁻⁶, riêng không mời so công thức nguyên theo độ dài các khoảng với tệp ở 2 × 10⁻⁶, so tổng mô phỏng ở 4 × 10⁻⁶. [stats.py](stats.py) tính lại các hiệu, phân vị, thống kê theo hạt, ngưỡng và đường phụ phí. Tỷ lệ vượt đệm hoặc ngày thiếu càng thấp càng tốt. Bộ đếm `wins` của các trường này trong bảng gốc chỉ đếm hiệu dương.

## Ba điểm yếu tái hiện được

[probes.py](probes.py) gọi trực tiếp hàm tác giả trên bản sao trong bộ nhớ ở hạt 4501. [Bằng chứng thử lỗi](probes.json) ghi giá trị trả về. Không sửa tệp tác giả và không suy diễn rằng một thay đổi đơn lẻ đã qua kiểm toàn bộ tệp.

| Vị trí | Thử nghiệm và kết quả | Đề xuất |
|---|---|---|
| [bridge/cost.py dòng 86–99](../../research/funding_stress/bridge/cost.py#L86) | Thay riêng `base.dated.score_k` từ 50.086,9452 thành 100.000.000. Hàm `one` dựng lại thiếu vốn đúng nhưng chuyển nguyên điểm sai sang bảng đầu ra. | Trước khi định giá lại, tự tính điểm từ lịch hoặc bắt buộc đối chiếu với sổ kinh tế đã kiểm độc lập. |
| [menu/model.py dòng 25](../../research/funding_stress/menu/model.py#L25), [menu/proof.py dòng 10](../../research/funding_stress/menu/proof.py#L10), [menu/batch.py dòng 58](../../research/funding_stress/menu/batch.py#L58) | Thêm riêng `fee = -1` trong dòng mời hoặc `unknown = 42` trong chứng cứ. Cả hai lần `measure` trả nguyên hồ sơ có trường lạ. Các trường này không tác động phép tính. | Kiểm tập khóa chính xác ở từng cấp, từ chối khóa trùng và kiểu logic giả số. |
| [settle.py dòng 26](../../research/funding_stress/settle.py#L26) | Với nhu cầu gốc và lịch không mời, thay đệm hữu hạn bằng +∞ làm đỉnh thiếu sau đệm từ 10.997.745,83 thành 0 mà hàm `bridge` không báo lỗi. | Kiểm đệm hữu hạn, không âm và kiểm nhu cầu hữu hạn không âm. Tách điều kiện riêng cho sổ điều chỉnh có thể âm. |

Lệnh `bridge.cost check` có kiểm dấu tệp đầu vào và đối chiếu đầu ra. Đổi một điểm trong tệp mà giữ nguyên các dấu sẽ bị chặn. Lệnh `menu.batch check` dựng lại lịch từ nguồn, còn `audit` dùng lịch được nộp. Đệm ở luồng gốc là hằng số hữu hạn. Vì vậy đây là các giới hạn khi dùng lại hàm hoặc nhận hồ sơ mới. Trình kiểm riêng đã từ chối cả bốn biến thể nêu trên. Chưa đề xuất thay số liệu khóa.

## Tái lập từ gốc dự án

```powershell
$py = ".venv/Scripts/python.exe"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = $env:VECLIB_MAXIMUM_THREADS = "1"
& $py -B -X utf8 -m quality.funding_review
& $py -B -X utf8 -m quality.funding_review.probes
& $py -B -X utf8 -m pytest quality/funding_review -q -p no:cacheprovider
```

Lệnh đầu kiểm [41 dấu SHA-256 chuẩn hóa LF](sha256.json) trước và sau khi tính, kiểm cả dấu của tác giả rồi đối chiếu [bảng hậu kiểm](evidence.json). Lệnh thứ hai chỉ tái hiện các ca biên, mã 0 nghĩa là tái hiện đúng quan sát đã lưu. Hai lệnh trả 1 nếu sai khác hoặc không kiểm xong. Không tự cập nhật dấu khi có thay đổi. Chỉ xem xét đổi dấu sau khi đọc phần thay đổi và chạy lại kiểm độc lập.

Trên Windows, Python 3.10.7, một luồng tính số, lần đo hàm kiểm toàn bộ mất 12,95 giây, đỉnh bộ nhớ tiến trình khoảng 127 MiB. [23 kiểm thử](test_r133_funding.py) đều qua. Không chạy lại chương trình tìm nghiệm của tác giả. Chưa đo trên nền tảng khác.
