# 16 bài toán, từ quyết định đến điểm chấm

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

So với đối chứng có điểm trung bình cao nhất trong từng bài, **11 đề xuất có điểm trung bình cao hơn, 2 bằng nhau và 3 thấp hơn**. Ba bài thấp hơn là P08, P09 và P13. Đối chứng được chọn sau khi xem các lượt chấm. Đây là mô tả trên dữ liệu giả lập, chưa đủ để chọn chính sách cho một đơn vị thực tế.

Có 100 cặp bài–hạt và 335 phương án được chấm, gồm cả đối chứng. Tại lúc lập phương án ghi nhận 0 vi phạm. Ở P04, mức vốn cần dùng sau đó vượt trần trong **6/10 lượt**, cao nhất 20.908,09 nghìn đồng. Tính khả thi lúc chốt và rủi ro phát sinh sau đó cần được đọc riêng.

[Chỉ mục máy đọc](index.json) · [Bảng 16 bài](../../runs/summary.csv) · [Bảng bốn bài mở rộng](../../reports/extended/summary.csv) · [Đợt gốc](../../FINAL.md) · [Nhật ký hiệu chỉnh](../../research/ERRATA.md)

## Mỗi bài được đo bằng gì?

Mốc là quy tắc ban đầu (`baseline`). Đối chứng là một chính sách cố định theo bài, chọn trong các phương án ngoài `solve`, có thể trùng với mốc. Đề xuất là điểm `solve` sau khi chấm trên kịch bản ẩn. Δ bằng đề xuất trừ đối chứng. Điểm cao hơn tốt hơn. Không cộng các cột giữa những đơn vị hoặc kỳ hạn khác nhau.

| Bài | Đơn vị | Mốc | Đối chứng | Đề xuất | Δ |
|---|---|---:|---:|---:|---:|
| [P01](../../projects/P01/README.md) Phân bổ sản phẩm và kênh tiếp cận | nghìn đồng / kỳ | 9.699,71 | `greedy` 14.534,38 | 17.116,97 | +2.582,59 |
| [P02](../../projects/P02/README.md) Thiết kế gói dịch vụ và phí | nghìn đồng/12 tháng | 9.438,72 | `coordinate` 324.216,38 | 324.216,38 | 0,00 |
| [P03](../../projects/P03/README.md) Tái tục tiền gửi đáo hạn | nghìn đồng / toàn kỳ hạn | 45.122,90 | `marginal` 65.775,71 | 88.909,17 | +23.133,46 |
| [P04](../../projects/P04/README.md) Mô phỏng chính sách hạn mức | nghìn đồng / 12 tháng | 93.013,46 | `density` 123.770,85 | 124.392,48 | +621,63 |
| [P05](../../projects/P05/README.md) Hoàn tất hành trình số | lượt / 7 ngày | 51,74 | `per_minute` 88,88 | 89,13 | +0,25 |
| [P06](../../projects/P06/README.md) Thiết kế chương trình hoàn tiền thẻ | nghìn đồng / kỳ | −110.687,76 | `best_flat` 49.976,93 | 49.976,93 | 0,00 |
| [P07](../../projects/P07/README.md) Phân công chuyên viên | nghìn đồng / ca | 92.023,81 | `greedy` 107.404,59 | 109.303,46 | +1.898,87 |
| [P08](../../projects/P08/README.md) Phân bổ vốn theo rủi ro đuôi | triệu đồng quy đổi / năm | 205,03 | `baseline` 205,03 | 204,26 | −0,77 |
| [P09](../../projects/P09/README.md) Hàng đợi và bố trí ca thẩm định | hồ sơ / ngày | 524,00 | `roster_edf` 703,60 | 688,20 | −15,40 |
| [P10](../../projects/P10/README.md) Giữ chân khách giảm hoạt động | nghìn đồng/90 ngày | −8.359,31 | `response` 23.143,92 | 25.661,40 | +2.517,48 |
| [P11](../../projects/P11/README.md) Dịch vụ thanh toán cho hộ kinh doanh | nghìn đồng/90 ngày | 47.075,67 | `greedy` 127.487,40 | 161.205,94 | +33.718,54 |
| [P12](../../projects/P12/README.md) Phân bổ ngân sách thử nghiệm sản phẩm | nghìn đồng/90 ngày | 12.879,04 | `neyman` 13.845,14 | 14.446,75 | +601,61 |
| [P13](../../projects/P13/README.md) Tồn quỹ và tiếp quỹ trên mạng ATM hư cấu | nghìn đồng / kỳ | −55.268,60 | `buffered` −49.062,40 | −50.885,20 | −1.822,80 |
| [P14](../../projects/P14/README.md) Quy hoạch điểm phục vụ trên bản đồ giả lập | khách / ngày | 93,40 | `baseline` 93,40 | 94,20 | +0,80 |
| [P15](../../projects/P15/README.md) Cảnh báo sớm thiếu hụt số dư tuần tới | điểm cảnh báo / 7 ngày | −5,52 | `planned` 133,16 | 155,12 | +21,96 |
| [P16](../../projects/P16/README.md) Lập lịch đầu tư sáng kiến số | triệu đồng / 6 quý | 1.457,64 | `baseline` 1.457,64 | 1.552,55 | +94,91 |

## Biến động giữa các lượt

Mỗi hạt dùng chung đầu vào và kết quả tiềm ẩn giữa các phương án. Từng dòng bên dưới cho biết quy mô đầu vào của một lượt và số lượt ghép cặp. P01–P04 dùng mười hạt, P05–P16 dùng lại năm hạt đầu. Không coi 100 cặp là 100 mẫu độc lập của cùng một vấn đề. Bốn bài mở rộng xuất hiện ở cả hai CSV và chỉ tính một lần.

| Bài | n trong một lượt | Cặp | Khoảng t 95% của Δ | Thắng / hòa / thua | Kết quả gốc | Bộ giải |
|---|---|---:|---:|---:|---|---|
| [P01](../../reports/evaluation.json) | 10.000 khách đầu vào | 10 | 2.359,80 đến 2.805,38 | 10 / 0 / 0 | BETTER | FEASIBLE |
| [P02](../../reports/evaluation.json) | 10.000 hồ sơ đầu vào | 10 | 0,00 đến 0,00 | 0 / 10 / 0 | NO_GAIN | OPTIMAL |
| [P03](../../reports/evaluation.json) | 10.000 hồ sơ đầu vào | 10 | 18.391,96 đến 27.874,97 | 10 / 0 / 0 | BETTER | OPTIMAL |
| [P04](../../reports/evaluation.json) | 10.000 hồ sơ đầu vào | 10 | 325,24 đến 918,02 | 9 / 0 / 1 | MIXED | FEASIBLE |
| [P05](../../reports/evaluation.json) | 1.600 hồ sơ đầu vào | 5 | −0,05 đến 0,55 | 4 / 0 / 1 | MIXED | OPTIMAL |
| [P06](../../reports/evaluation.json) | 7.500 hồ sơ đầu vào | 5 | 0,00 đến 0,00 | 0 / 5 / 0 | NO_GAIN | OPTIMAL |
| [P07](../../reports/evaluation.json) | 1.800 việc cần giao | 5 | 1.191,24 đến 2.606,50 | 5 / 0 / 0 | BETTER | FEASIBLE |
| [P08](../../reports/evaluation.json) | 800 kịch bản huấn luyện | 5 | −4,44 đến 2,90 | 1 / 0 / 4 | MIXED | OPTIMAL |
| [P09](../../reports/evaluation.json) | 750 hồ sơ đầu vào | 5 | −20,41 đến −10,39 | 0 / 0 / 5 | WORSE | FEASIBLE |
| [P10](../../reports/evaluation.json) | 10.000 hồ sơ hiện tại | 5 | 1.752,19 đến 3.282,78 | 5 / 0 / 0 | BETTER | OPTIMAL |
| [P11](../../reports/evaluation.json) | 10.000 hồ sơ, hai hồ sơ mỗi hộ | 5 | 27.299,51 đến 40.137,57 | 5 / 0 / 0 | BETTER | OPTIMAL |
| [P12](../../reports/evaluation.json) | 10.000 hồ sơ ước lượng lưu lượng | 5 | −318,65 đến 1.521,88 | 4 / 0 / 1 | MIXED | OPTIMAL |
| [P13](../../reports/extended/P13.json) | 180 máy | 5 | −2.736,92 đến −908,68 | 0 / 0 / 5 | WORSE | OPTIMAL |
| [P14](../../reports/extended/P14.json) | 180 khách tiềm năng | 5 | −1,24 đến 2,84 | 2 / 2 / 1 | MIXED | OPTIMAL |
| [P15](../../reports/extended/P15.json) | 600 tài khoản | 5 | 2,68 đến 41,24 | 4 / 0 / 1 | MIXED | OPTIMAL |
| [P16](../../reports/extended/P16.json) | 36 sáng kiến | 5 | −23,96 đến 213,77 | 5 / 0 / 0 | BETTER | OPTIMAL |

Tính trên chênh lệch cùng hạt, khoảng t bằng trung bình ± phân vị t mức 97,5% với số bậc tự do bằng số cặp trừ một, nhân độ lệch chuẩn mẫu và chia căn số cặp. Khoảng này mô tả độ phân tán của ước lượng mô phỏng, chưa hiệu chỉnh cho việc chọn đối chứng hay so sánh nhiều bài. Chênh lệch tuyệt đối tối đa 10⁻⁸ được tính là hòa. Nếu điểm trung bình đối chứng không dương thì chỉ mục để `delta_pct` là `null`.

`BETTER` yêu cầu thắng mọi đối chứng ở mọi hạt. `WORSE` và `NO_GAIN` lần lượt là thua hết hoặc hòa hết trước đối chứng mạnh nhất theo trung bình. Các trường hợp còn lại là `MIXED`. Nhãn `OPTIMAL` chỉ áp cho mục tiêu của mô hình khi lập phương án. `FEASIBLE` chỉ cho biết đã có phương án khả thi.

## Kiểm tay một lượt

Trong [báo cáo P01](../../reports/evaluation.json), tra `projects.P01.runs[0]`, hạt 3127. Điểm đề xuất 17.076,1799 trừ `greedy` 14.573,5996 cho Δ xấp xỉ +2.502,58 nghìn đồng / kỳ. Nếu trừ mốc 9.833,9646, kết quả sẽ là +7.242,22. Hai phép trừ trả lời hai câu hỏi khác nhau.

Trong gói dữ liệu, mở thư mục sau để so các tệp `input.json`, `solve.json`, `greedy.json`, `metrics.json` và `validator.json`. Đọc `kpi` của mỗi phương án trong `metrics.json`. Trường `objective` dùng dự báo trước quyết định.

`runs/20261226T190136Z_holdout_P01_79c1bdaf/3127/P01/`

## Mã nguồn và mức kiểm

- **S** đối chiếu bảng với từng hạt, dấu mã nguồn và hồ sơ kiểm độc lập trong dự án. Chấm lại 53 quyết định mẫu nhỏ, kiểm mỗi hồ sơ có một phương án sai bị từ chối. Các nhật ký của 16 bài ghi nhận 144 lượt kiểm đạt. Con số này lấy từ nhật ký đã lưu.
- **S+R** thêm [bảng tính lại 85 điểm](../../reports/reconciliation.json) từ [công thức riêng](../../tools/reconcile.py) của P01, P03 và P07. Phải có ZIP mới có thể cộng lại từ từng dòng quyết định của lượt gốc.
- **ZIP** bổ sung dữ liệu hàng gốc cho cả 16 bài. Tùy chọn này được báo riêng trong đầu ra CLI. Không suy từ mã băm hay quyết định mẫu nhỏ rằng đã chấm lại cả tập ngoại kiểm.

| Bài và mã | Kết quả | Kiểm độc lập | Mức | Lệnh tái tạo một lượt ở gốc kho |
|---|---|---|---|---|
| [P01](../../projects/P01/model.py) | [điểm](../../reports/evaluation.json) | [21 lượt](../../reports/reviews/P01/review.json) | S+R | `python lab.py run P01 --profile standard --seed 3127` |
| [P02](../../projects/P02/model.py) | [điểm](../../reports/evaluation.json) | [7 lượt](../../reports/reviews/P02/review.json) | S | `python lab.py run P02 --profile standard --seed 3127` |
| [P03](../../projects/P03/model.py) | [điểm](../../reports/evaluation.json) | [17 lượt](../../reports/reviews/P03/review.json) | S+R | `python lab.py run P03 --profile standard --seed 3127` |
| [P04](../../projects/P04/model.py) | [điểm](../../reports/evaluation.json) | [6 lượt](../../reports/reviews/P04/review.json) | S | `python lab.py run P04 --profile standard --seed 3127` |
| [P05](../../projects/P05/model.py) | [điểm](../../reports/evaluation.json) | [4 lượt](../../reports/reviews/P05/review.json) | S | `python lab.py run P05 --profile standard --seed 3127` |
| [P06](../../projects/P06/model.py) | [điểm](../../reports/evaluation.json) | [9 lượt](../../reports/reviews/P06/review.json) | S | `python lab.py run P06 --profile standard --seed 3127` |
| [P07](../../projects/P07/model.py) | [điểm](../../reports/evaluation.json) | [5 lượt](../../reports/reviews/P07/review.json) | S+R | `python lab.py run P07 --profile standard --seed 3127` |
| [P08](../../projects/P08/model.py) | [điểm](../../reports/evaluation.json) | [7 lượt](../../reports/reviews/P08/review.json) | S | `python lab.py run P08 --profile standard --seed 3127` |
| [P09](../../projects/P09/model.py) | [điểm](../../reports/evaluation.json) | [11 lượt](../../reports/reviews/P09/review.json) | S | `python lab.py run P09 --profile standard --seed 3127` |
| [P10](../../projects/P10/model.py) | [điểm](../../reports/evaluation.json) | [5 lượt](../../reports/reviews/P10/review.json) | S | `python lab.py run P10 --profile standard --seed 3127` |
| [P11](../../projects/P11/model.py) | [điểm](../../reports/evaluation.json) | [6 lượt](../../reports/reviews/P11/review.json) | S | `python lab.py run P11 --profile standard --seed 3127` |
| [P12](../../projects/P12/model.py) | [điểm](../../reports/evaluation.json) | [12 lượt](../../reports/reviews/P12/review.json) | S | `python lab.py run P12 --profile standard --seed 3127` |
| [P13](../../projects/P13/model.py) | [điểm](../../reports/extended/P13.json) | [10 lượt](../../reports/extended/reviews/P13/review.json) | S | `python extended.py run P13 --profile standard --seed 3127` |
| [P14](../../projects/P14/model.py) | [điểm](../../reports/extended/P14.json) | [9 lượt](../../reports/extended/reviews/P14/review.json) | S | `python extended.py run P14 --profile standard --seed 3127` |
| [P15](../../projects/P15/model.py) | [điểm](../../reports/extended/P15.json) | [6 lượt](../../reports/extended/reviews/P15/review.json) | S | `python extended.py run P15 --profile standard --seed 3127` |
| [P16](../../projects/P16/model.py) | [điểm](../../reports/extended/P16.json) | [9 lượt](../../reports/extended/reviews/P16/review.json) | S | `python extended.py run P16 --profile standard --seed 3127` |

Các lệnh `run` sinh thư mục mới, có thể khác thời gian và lựa chọn khi hòa. Trong [chỉ mục](index.json), đường dẫn bắt đầu từ gốc kho. Mỗi `runs` chứa điểm, hai chênh lệch, dấu đầu vào và dấu quyết định cho từng hạt. Mục `paired` giữ kết quả với mọi đối chứng, gồm cả những phương án không được chọn vào bảng.

## Cách đối chiếu

Chạy từ gốc sau khi cài [môi trường dự án](../../README.md). Các lệnh kiểm chỉ đọc dữ liệu cục bộ. Hai lệnh đầu chạy được ngay với kho nguồn.

~~~sh
python -m publication.evidence --check
python -m pytest publication/evidence -q
~~~

Bản nguồn lưu điểm và dấu quyết định ngoại kiểm cùng các mẫu nhỏ. Nếu thiếu ZIP, `--check` chỉ xác minh bằng chứng trong kho và ghi rõ đã bỏ qua dữ liệu hàng gốc. Báo cáo [so hai lần chạy](../../reports/reproduction.json) lưu số lượt, số phương án và sai khác. Gói sau chỉ chứa lượt gốc, không có dữ liệu hàng của lần chạy thứ hai.

Để kiểm toàn bộ dữ liệu hàng gốc, thay tên `portfolio-100.zip` trong lệnh dưới bằng đường dẫn đến gói. Gói có 1.151 tệp, 72.230.936 byte khi nén và 224.691.381 byte dữ liệu. SHA-256 của toàn gói là `54aa119dfcf9afbc87f5fcee0b666d1553720a3c06de2c1ed200b3eecf8daf6c`.

~~~sh
python -m publication.evidence --check --archive portfolio-100.zip --regenerate
~~~

Lệnh kiểm kích thước và dấu SHA-256 trước khi đọc ZIP trong bộ nhớ, đối chiếu danh mục, mã nguồn, hạt, tham số, nhật ký, các tệp quyết định và kết quả. Sau đó gọi lại `audit.check` và `evaluate` trên dữ liệu đã lưu, chấm lại cả KPI lẫn chỉ số phụ. Ba bài S+R còn được tính lại bằng công thức riêng. Không chạy bộ giải để thay phương án lưu. Dấu băm giúp phát hiện sai khác so với bản tham chiếu. Việc kiểm do các vai trò riêng trong cùng dự án thực hiện.

Cờ `--regenerate` còn đòi dữ liệu sinh từ hạt khớp từng byte. Khác thư viện số hoặc hệ điều hành có thể làm trượt bước này. Môi trường tham chiếu dùng Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Bỏ cờ này để chỉ kiểm các đầu vào đã lưu trong ZIP. Khi so các đại lượng tính lại, dùng sai số tuyệt đối tối đa 10⁻⁸ hoặc sai số tương đối tối đa 10⁻¹⁰. Bảng đối soát bằng công thức riêng đòi sai số tuyệt đối tối đa 10⁻⁷.

Người bảo trì có thể chạy `python -m publication.evidence --write` để dựng lại `index.json` và trang này sau khi đối chiếu bằng chứng trong kho. Mọi kiểm tra dữ liệu hàng gốc phải chỉ rõ đường dẫn ZIP.

## Điều cần đọc trước khi dùng kết quả

Các lưu ý dưới đây tách kết quả gốc với [đính chính và hậu kiểm](../../research/ERRATA.md), [Studio](../../evidence/REPORT.md) và [Adaptive](../../adaptive/REPORT.md). Không dùng lượt đã xem làm xác nhận độc lập mới và không trộn thay đổi ở phiên bản sau vào bảng gốc.

- **[P01](../../projects/P01/README.md)** · Lịch khả thi có cận. Giá trị ròng dự báo và điểm chấm trên thế giới ẩn là hai đại lượng khác nhau.
- **[P02](../../adaptive/REPORT.md)** · Đề xuất hòa coordinate. Trong đợt Adaptive, câu hỏi và đối chứng đã thay đổi.
- **[P03](../../pilots/round1/README.md)** · Đợt Adaptive về sau loại lượt xác nhận P03 đầu tiên sau khi phát hiện đối chứng bị chấm thấp. Không dùng phần chạy dở để tính trung bình.
- **[P04](../../research/p04_audit/README.md)** · Vượt vốn ở 6/10 lượt sau khi chấm. Đếm vi phạm lúc lập phương án không phát hiện rủi ro sau quyết định.
- **[P05](../../research/customer_revision/README.md)** · Hậu kiểm lịch hai lần liên hệ sửa cách đếm liên hệ mới khi lịch trước rỗng. Điểm và lựa chọn của ca sửa giữ nguyên.
- **[P06](../../research/cashback_revision/README.md)** · Hòa biểu hoàn tiền phẳng tốt nhất. Hậu kiểm cho thấy giảm mức hụt ở đuôi phân phối vẫn có thể thua phần lớn lượt.
- **[P07](../../projects/P07/README.md)** · Nghiệm khả thi có thể để việc ở hàng chờ. Đã trừ chi phí đổi người phụ trách.
- **[P08](../../research/p08_followup/README.md)** · Phạt CVaR biểu diễn mức ngại rủi ro. Cách giải tối ưu trên tập huấn luyện vẫn có thể kém chia đều khi chấm.
- **[P09](../../commercial/operations/REPORT.md)** · Đề xuất thua roster_edf ở mọi hạt. Cần kiểm riêng thời điểm đến, đổi ca và quy tắc ưu tiên.
- **[P10](../../research/uplift/README.md)** · Đợt thử hai kênh về sau so hai chính sách khác. Chênh lệch dưới xác suất ẩn và ước lượng từ nhật ký có độ bất định khác nhau.
- **[P11](../../research/customer_revision/rdl94/README.md)** · Hậu kiểm riêng trên các danh mục 320 hộ loại các ô hộ–ngày bị ghép sai. Kết luận thua ở phép so đó giữ nguyên. Bảng gốc ở đây dùng 5.000 hộ mỗi hạt.
- **[P12](../../research/trial_revision/README.md)** · Cỡ mẫu thử do chính sách chọn. Hậu kiểm về sau sửa sai số chuẩn bằng 0 và bỏ khoảng suy biến của các chỉ số hằng.
- **[P13](../../reports/extended/README.md)** · Điểm bằng âm tổng chi phí nên điểm ít âm hơn tốt hơn. Đề xuất thắng lịch cơ sở nhưng thua lịch dự phòng ở cả năm hạt.
- **[P14](../../projects/P14/README.md)** · Giữ chỗ cho vùng xa chưa bảo đảm người có nhu cầu sẽ tới. Đọc thêm số khách vùng xa chưa được phục vụ.
- **[P15](../../projects/P15/README.md)** · Điểm đã tính chi phí làm phiền. Cần đọc cả cảnh báo nhầm và bỏ sót, gồm trường hợp không đủ điều kiện cảnh báo.
- **[P16](../../reports/extended/README.md)** · Thắng cả năm hạt nhưng khoảng t của chênh lệch vẫn chứa 0. Lợi ích trì hoãn đã phản ánh qua số quý còn được hưởng.
