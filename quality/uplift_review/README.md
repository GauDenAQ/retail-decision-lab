# RDL-91 · Kiểm chéo RDL-88 trên dữ liệu phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## RDL-99 · Kiểm lại bản sửa RDL-96

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đề nghị chuyển sang bước xác nhận riêng sau khi lưu đúng phiên bản đã kiểm.** Đây là kết luận về điều kiện kỹ thuật của mã và bằng chứng phát triển. Chưa xác nhận hiệu quả R tốt hơn T. Kết quả phát triển vẫn bất lợi cho R với 25/32 lần thua và chênh trung bình −104,08 nghìn đồng mỗi lô trong môi trường chính.

| Phần kiểm | Kết quả trên bản sửa |
|---|---|
| Hai ca tối ưu ở kiểu số hẹp | Điểm 40 và 50 nghìn, quỹ 12, cả int16 và float16 đều cho hành động 2 và 50.000 đồng. [Phép nâng kiểu](../../research/uplift/schema.py#L34) chạy trước đổi đơn vị. |
| Xếp theo lãi trên phí | Với 9 hàng int16 như cũ, cả 9 đều nhận gói 1. Hai thuật toán cùng gọi [to_vnd](../../research/uplift/allocate.py#L34). |
| Mốc ghi nhận nhãn | [Trial.check](../../research/uplift/schema.py#L132) chặn NaN ngay khi kiểm kiểu. Các mốc bool, số thực, chuỗi, vô hạn và thiếu cũng bị bác. |
| Phạm vi khác | Giữ kiểm rò rỉ, điều kiện đủ nhánh, phương sai theo cặp, tính khả thi, nghiệm hòa và đối chiếu từng lịch. Bản sửa gắn quyết định với thứ tự hồ sơ và [kiểm lại lịch phụ cùng cách phá hòa](../../research/uplift/score.py#L86). [Tài liệu](../../research/uplift/METHODS.md) đã nêu rõ điều kiện của công thức AIPW và sự phụ thuộc giữa các môi trường. |

### Chứng cứ phiên bản

- Dấu đầy đủ RDL-91 là `5d80e8ed4ea55d188e5156b750cac2a91f3b8a5f9a277baf30e3d17b269d9b6c`. Đối chiếu với [bảng tệp lưu trước sửa](../../research/uplift/before_rdl96/source.json) và các dấu tệp riêng trong [evidence.json](evidence.json). Giữ nguyên tệp gốc này cùng [coupling.json](coupling.json).
- Dấu đầy đủ RDL-96 là `c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0`. [versions.py](versions.py) tính độc lập SHA-256 trên văn bản LF của từng tệp rồi băm bảng đường dẫn và dấu tệp theo JSON UTF-8 sắp khóa, không khoảng trắng. Chỉ chọn bằng chứng theo đúng một trong hai dấu trên, từ chối phiên bản khác. Không đổi ca thử, ngưỡng, công thức hay dữ liệu gốc.
- [release_rdl96.json](release_rdl96.json) lưu dấu của 25 tệp, danh sách thay đổi so với phiên bản đầu và ba tệp đầu ra phát triển. Đã đối chiếu [giao thức](../../research/uplift/PROTOCOL.md) không đổi. Hai bảng tổng hợp chỉ khác trường `source_sha256`. Nhật ký JSONL và bảng CSV cùng dấu cũ sau chuẩn hóa LF.
- [recheck.py](recheck.py) chỉ gọi API phát triển với 8801–8832. So khớp từng byte LF của cả ba tệp sau khi sinh lại, gồm 32 bản ghi và 480 dòng CSV. Kiểm riêng đủ các bộ ba hạt, môi trường, phương pháp và đối chiếu điểm, phí từng dòng. [evidence_rdl96.json](evidence_rdl96.json) do bộ đối chiếu độc lập tính lại, toàn bộ số khớp chính xác với RDL-91 khi tách dấu nguồn. Phép tính lại hiệp phương sai khớp [bảng cũ](coupling.json).
- Bản sửa không tách được hiệu ứng thời điểm và kênh liên hệ, cũng không biến 3 môi trường thành 3 lần lặp độc lập. Giữ một đối chiếu chính R trừ T trên `future`. Khi mất nhánh, sai phiên bản hoặc lỗi dữ liệu, dừng và báo theo giao thức. Không đổi mẫu vì kết quả bất lợi. Việc xác nhận do nhóm tích hợp thực hiện riêng sau khi đối chiếu dấu trên phiên bản đã lưu. Không dùng bất kỳ danh sách xác nhận nào ở đây.

### Lệnh tái hiện RDL-99

Windows, một luồng. Python 3.10.7 và 3.13.17 đều đạt 55/55, trả mã 0 ở pytest, recheck và review. Đối chiếu lại coupling với tệp cũ trên 3.10.7 cũng đạt. Chạy từ thư mục gốc với môi trường số của dự án. Lệnh pytest gồm 28 ca kiểm chéo và riêng 27 ca số học của tác giả. Chỉ dùng tệp test đã xác định phạm vi phát triển. Các lệnh không ghi lại kết quả nghiên cứu.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -m pytest -p no:cacheprovider -q quality/uplift_review research/uplift/test_numeric.py --tb=short
& $py -B -m quality.uplift_review.recheck
& $py -B -m quality.uplift_review.review
& $py -B -m quality.uplift_review.coupling
```

Với Python nhúng 3.13, cài ngay tại gốc bản nguồn đang kiểm theo [hướng dẫn cho Windows](../../tools/windows/README.md) rồi dùng `.\.local\win313\python.exe` thay cho `python`. Môi trường nhúng trong một bản nguồn khác có thể tìm nhầm mô-đun. Kết quả trên Windows và Linux được kiểm riêng.

## Biên bản RDL-91 trước sửa

Dưới đây là kết quả tại thời điểm kiểm phiên bản cũ. Các lỗi và mã thoát khi đó được ghi lại để so với kết quả mới ở trên.

**Chưa đề nghị nghiệm thu mã.** Các số chính của bản phát triển tái hiện được. Bốn ca biên thất bại thuộc hai nhóm lỗi. Chưa thấy hai lỗi này làm thay đổi kết quả ở đầu vào chuẩn của lượt phát triển.

Phạm vi theo [issue #13](https://github.com/GauDenAQ/retail-decision-lab/issues/13) và [giao thức](../../research/uplift/PROTOCOL.md). Chỉ dùng 32 hạt công khai 8801–8832 và ví dụ nhỏ tự tạo. Không dùng dữ liệu xác nhận, không thay đổi kế hoạch phân tích. Kiểm tra bổ sung về tương quan giữa các môi trường là phân tích sau khi đã thấy kết quả.

## Lỗi cần xử lý

| Nơi kiểm tra | Ca tái hiện | Kết quả và đề nghị |
|---|---|---|
| [allocate.py](../../research/uplift/allocate.py#L46) dòng 43–46 | Một mã 1, quỹ 12, hai lãi ròng 40 và 50 nghìn. Với `int16`, tối ưu trả hành động 0 và 0 đồng. Với `float16`, trả hành động 2 và 49.984 đồng. | Đúng là hành động 2 và 50.000 đồng. Phép nhân 1.000 diễn ra trước khi ép kiểu. Kiểm loại số thực hoặc số nguyên, nâng lên float64 trước cả lấy trị tuyệt đối và đổi đơn vị, hoặc từ chối kiểu chưa hỗ trợ. |
| [allocate.py](../../research/uplift/allocate.py#L93) dòng 93 | Cùng điểm `int16` cho 9 người đủ điều kiện, thừa quỹ. Tỷ số 40/4 cao hơn 50/12. | Quy tắc tỷ số trả 9 số 0 thay cho 9 số 1. Nên dùng chung phép đổi đơn vị có kiểm tra với hàm tối ưu. |
| [schema.py](../../research/uplift/schema.py#L98) dòng 98–101 | Nhật ký ngày 0 đủ 9 ô, nhãn xuất hiện ngày 93. `check(0,92)` bị chặn nhưng `check(0,float("nan"))` lại qua. | `min(95, NaN)` trả 95. Cần kiểm ngày và mốc quan sát nguyên hợp lệ trước phép so, loại cả kiểu bool. Đây là lỗ hổng kiểm đầu vào, chưa thấy nhãn đến muộn lọt qua các mốc chuẩn. |

Giữ ca thất bại trong [test_rdl91.py](test_rdl91.py). Chạy lại sau sửa trên phiên bản được nhận diện mới, giữ bản chứng cứ cũ để so. Không nới điều kiện bằng cách đổi điểm đầu vào hoặc bỏ ca biên.

## Mục tiêu và kiểm soát rò rỉ

- Đơn vị là **tổng nghìn đồng tăng thêm trên một lô** sau phí cho kỳ 90 ngày. Với người i, giá trị đóng góp v bằng min(270, 70 + 0,009 × chi tiêu). Hành động a có phí 0, 4 hoặc 12. Điểm là tổng v × (pₐ − p₀) − phí theo từng người. Đối chiếu chính là R trừ T tại `future`, một cặp trên mỗi hạt. Đây là giá trị kỳ vọng theo xác suất ẩn của bộ sinh. Không suy ra tác động cá nhân ngoài mô phỏng.
- Không liên hệ, hướng dẫn số ngày 1 và hẹn hỗ trợ ngày 7 loại trừ nhau. Bộ sinh dùng một biến nhị phân chung cho việc duy trì hoạt động ở cả ngày 60 và 90 **từ ngày chốt**. Thiết kế gộp thời điểm và kênh, không tách riêng hiệu ứng chờ thêm 6 ngày. Không có mô hình chọn lại sau khi thấy hành vi giữa kỳ.
- Ba lô trước lọc có 32.768, 8.192, 4.096 người, mã tách biệt. Chỉ giữ người đồng ý, hoạt động ≤ 0,65, giảm ≥ 0,08, gần đây dưới 2 lượt. Tỷ lệ khuyết thiết kế lần lượt 8%, 15%, 24%. Điền 0,5 và kèm cờ thiếu. Lô học chốt −240, có nhãn −150 đến −145 khi học tại −120. Lô chọn phạt chốt −120, có nhãn −30 đến −25 khi chọn tại 0. Ở lô đích, nhãn +90 đến +95 chỉ dùng để chấm.
- Nhật ký bốc nhánh theo tầng quen số thấp, cao, thiếu, với các xác suất tương ứng (0,35, 0,15, 0,50), (0,35, 0,50, 0,15), (0,40, 0,30, 0,30). Dòng ngẫu nhiên phân công tách khỏi hồ sơ và kết quả. Chọn nhánh dùng độ quen số **quan sát**, kể cả khi biến thật bị che. Quỹ nhật ký riêng. Quỹ triển khai lấy 0,75 × 4.096 = 3.072 nghìn theo số trước lọc. Không có hạn ngạch riêng từng tầng, không buộc tiêu hết.
- Thử thay phần ẩn đích bằng đối tượng chỉ mở sau khi quyết định xong, đảo thứ tự nhu cầu, số bốc nhánh và số đều tạo kết quả. Lịch và dấu vết đóng quyết định giữ nguyên dù điểm thay đổi. Không phát hiện truy cập sớm trên đường chạy này. Đây là kiểm tra dữ liệu và thứ tự gọi của bản hiện tại, không phải cơ chế cô lập mã tùy ý.
- [oracle.py](oracle.py) chỉ dùng chung bộ sinh quần thể cơ sở. Tự dựng lọc, đặc trưng, lịch, phân công, xác suất và nhãn. Kiểm điều kiện dừng logistic ridge T, tự tính dự báo ngoài từng gấp trong 5 gấp rồi giải bình phương tối thiểu có phạt cho R. Đối chiếu từng mức phạt qua AIPW trên lô giữa và lựa chọn khi hòa. R cộng hai hiệu ứng vào nhánh không liên hệ của T phạt 8, chặn xác suất vào [0,1]. Lựa chọn này không bảo đảm cải thiện giá trị chính sách.
- Tính lại thứ hạng nguy cơ và lãi trên phí, lịch T và R bằng bảng Bellman đủ các lớp và truy vết độc lập. Vét cạn 243 lịch của 5 người ở 14 mức quỹ, đảo thứ tự mã, kiểm phần dư và làm tròn nửa về chẵn. Quy tắc hòa xét mã lớn trước và ưu tiên 0, 1, 2. Với hai hàng (0, 3) và (3, −1) và quỹ 12, lịch (2, 0) và (0, 1) cùng đạt 3.000 đồng. Hàm chọn lịch đầu tốn 12 thay vì 4. Tối đa điểm đã làm tròn không hàm ý chi ít nhất.
- Đọc lại các quyết định và tự tính giá trị ẩn, điểm dự báo, kết quả một lượt, phí, lượt liên hệ, chênh theo tầng, IPW, AIPW, cận biết trước chưa làm tròn, Brier và sai số hiệu chỉnh từng nhánh. Kiểm phương sai và thống kê cặp bằng cách riêng. `api.audit` của nghiên cứu phát lại quy trình. `score.check_allocation` kiểm tối ưu điểm T và R, chưa tự chứng minh đúng cách phá hòa hoặc xếp lịch đối chứng phụ. Vì vậy kiểm chéo dùng bộ đối chiếu riêng.

## Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Các số tiền dưới đây là trung bình nghìn đồng mỗi lô. Khoảng t hai phía 95% dùng độ lệch chuẩn mẫu của 32 hiệu, 31 bậc tự do. Mọi khoảng trong biên bản chỉ để thăm dò.

| Môi trường | Không làm | Nguy cơ | Tỷ số | T | R | R − T và khoảng t | R thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|---|---|
| future | 0 | −1.250,88 | 10.896,55 | 10.916,73 | 10.812,65 | −104,08 [−161,23, −46,93] | 7 / 0 / 25 |
| shock | 0 | −14.613,63 | −6.756,95 | −6.682,60 | −6.798,45 | −115,84 [−285,94, 54,25] | 10 / 0 / 22 |
| null | 0 | −3.072 | −3.072 | −3.072 | −3.072 | 0 [0, 0] | 0 / 32 / 0 |

Ở `future`, độ lệch chuẩn 158,51, trung vị −101,82, phân vị 10% −245,82. Kém nhất ở 8811 với −645,25, tốt nhất ở 8822 với +225,86. Khi có cú sốc, cả T và R đều kém không làm gì về trung bình. Ở `null`, không có hiệu quả và mọi phương pháp có chi đều mất trọn quỹ. Dữ liệu phát triển không ủng hộ tuyên bố R tốt hơn T.

## Xác suất đã biết và giới hạn của tính không chệch

Với chính sách đã chốt, xác suất ẩn p, dự báo q và đặc trưng cố định trước bốc nhánh A, đặt Zₐ = qₐ + 1{A=a}(Y−qₐ)/eₐ. Vì eₐ > 0 đã biết và E[Y | A=a] = pₐ trong thiết kế, E[Zₐ] = pₐ. Lấy hiệu hai hành động, nhân v rồi trừ chênh phí cho AIPW. Đặt q = 0 cho IPW. Dùng chung một nhật ký cho R và T nên hiệu bằng 0 trên hàng cùng hành động. Kết luận không áp dụng cho giá trị cao nhất chọn và báo ngay trên cùng lô, cho tỷ số Hájek hay cho diễn giải sai số trung bình thực nghiệm là độ chệch lý thuyết.

**Điều kiện đủ cả ba nhánh trong mỗi tầng làm thay đổi phân phối.** Ví dụ có ba người mỗi tầng. Nếu chỉ xét nhật ký qua kiểm tra thì trong tầng cao, mỗi người vào nhánh 1 với xác suất 1/3 thay vì 1/2. Chọn liên hệ duy nhất một người có v = 160, Y₁ = 1, Y₀ = 0 và q = 0. Giá trị đúng là 156. Kỳ vọng IPW và AIPW khi buộc đủ nhánh chỉ còn 160/(3 × 0,5) − 4 = 102,67. Đã liệt kê đủ 6 hoán vị. Vì vậy công thức kỳ vọng và phương sai theo thiết kế áp dụng trước điều kiện chọn nhật ký. Phải dừng và báo mất nhánh, không bốc lại đến khi qua.

Ở dữ liệu phát triển, số nhỏ nhất từng ô của lô học, chọn phạt và đích lần lượt 221, 97, 52. Giữ cố định đặc trưng và cộng (1−eₐ) mũ số người trong tầng trên mọi ô, lô và hạt thu được cận trên 1,65 × 10⁻²⁹ cho xác suất mất ít nhất một ô. Ba môi trường dùng chung phân công nên chỉ đếm một lần. Cận này chỉ đúng cho kích thước tầng đang xét.

## Vì sao ba sai số âm chưa chứng minh sai công thức

| Môi trường | IPW R − T | AIPW R − T | AIPW trừ hiệu thật | Độ lệch chuẩn có điều kiện của sai số trung bình | Sai số / độ lệch chuẩn |
|---|---:|---:|---:|---:|---:|
| future | +280,82 | −650,89 | −546,81 | 239,03 | −2,29 |
| shock | +278,45 | −653,26 | −537,41 | 236,01 | −2,28 |
| null | +448,64 | −483,07 | −483,07 | 239,35 | −2,02 |

[Phép tính bổ sung](coupling.py) sử dụng cùng nhánh A và cùng biến đều U trong cả ba môi trường. Với dₐ = 1{R=a} − 1{T=a}, μᵢ = Σₐ dₐ(pᵢₐ−qₐ) theo môi trường i, tích hai nhãn có kỳ vọng min(pᵢₐ,pⱼₐ) khi đã biết nhánh. Hiệp phương sai của phần sai số một người giữa hai môi trường i và j là

```text
v² × [ Σₐ dₐ²/eₐ × (min(pᵢₐ,pⱼₐ) − qₐ(pᵢₐ+pⱼₐ) + qₐ²) − μᵢμⱼ ].
```

Cộng qua người và hạt rồi chia 32². Đã so đường chéo với phương sai từng hạt và tích phân trực tiếp qua các khoảng của U ở hạt 8801. Tương quan sai số trung bình theo thiết kế là 0,912 giữa future và null, 0,780 giữa future và shock, 0,843 giữa shock và null. Sai số future trừ sai số null chỉ còn −63,74 với độ lệch chuẩn 100,18. Ba độ lệch cùng dấu có phụ thuộc mạnh. Chúng không phải ba lần lặp độc lập. Mức dao động này cũng không chứng minh công thức đúng trong mọi thiết kế. Phép ghép U quyết định số cá nhân được lợi và bị mất trong một lượt, hai số này không suy ra chỉ từ xác suất biên.

## Chạy lại tại gốc kho trên Windows

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/uplift_review --tb=short
.\.venv\Scripts\python.exe -B -m quality.uplift_review.review
.\.venv\Scripts\python.exe -B -m quality.uplift_review.coupling
```

- Pytest trả 1 với 24 ca đạt và 4 ca lỗi kể trên. Để tái hiện riêng dùng thêm `-k "narrow or missing_cutoff"`.
- [review.py](review.py) đối chiếu [evidence.json](evidence.json) gồm dấu SHA-256 chuẩn hóa CRLF thành LF, số từng cặp và kết quả gộp. Lệnh không cập nhật bằng chứng. Phiên bản nguồn khác phải được thẩm định lại.
- [coupling.py](coupling.py) tính lại [coupling.json](coupling.json) theo thứ tự future, shock, null và in kết quả ra màn hình. Dùng cùng phiên bản đã kiểm bằng lệnh trước.
