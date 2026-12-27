# P02 · Cùng tỷ lệ trả phí, vì sao mở gói có thể lỗ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Điểm yếu lớn nhất tìm được là không biết phần lãi của những người nằm ngoài mẫu thử.** Có thể đo đúng tỷ lệ cân nhắc gói, giữ đúng tỷ trọng ba phân khúc và thấy cùng phân phối số người trả phí trong thử nghiệm mà quyết định vẫn đổi từ lãi sang lỗ. Đếm thêm nhiều phản hồi từ cùng nhóm tham gia không giải quyết được sai lệch này.

Kết quả dưới đây thuộc nghiên cứu phát triển RDL-109. Mọi số tiền là **nghìn đồng lãi kỳ vọng tăng thêm trong 12 tháng trên cả 1.000 hồ sơ** so với chỉ giữ các dịch vụ cũ. Mọi mức phí, phản ứng và độ phủ đều là giả định D. Chưa có bằng chứng về khách hàng, chi phí hay hiệu quả ngoài mô phỏng.

## Phản ví dụ mở đầu · Hậu kiểm

Trong hạt 4620, xét hai thị trường đều có 70% khối lượng khách cân nhắc gói. Tỷ lệ này đúng cả trong từng phân khúc. Cùng bảng quyết định của [quyền chờ RDL-52](../menu_option/README.md), cùng 144 phản hồi hoàn chỉnh, cùng một tháng chờ và 1.120 tiền thử.

| Ai nằm ngoài mẫu? | Xác suất trả phí khi được hỏi ở cơ sở / bất lợi / đảo chiều | Lãi ròng bình quân ba tình huống |
|---|---:|---:|
| Mỗi kiểu hồ sơ có 30% không cân nhắc | 4,7661% / 1,4163% / 8,0225% | +4.793,99 |
| Nhóm bị thiếu tập trung vào hồ sơ có đóng góp lớn, vẫn cân bằng mẫu | 4,7661% / 1,4163% / 8,0225% | −803,46 |

Cả hai thế giới cho cùng luật nhị thức với mọi cỡ thử. Ngay cả khi biết độ phủ, chỉ từ những thống kê này vẫn không phân biệt được hai thế giới. Đây là phản ví dụ xây dựng sau khi xem kết quả chính. Đối thủ biết các dòng tiền ẩn để tìm giới hạn bất lợi. Người chọn gói không được biết chúng. Chưa có căn cứ gán xác suất cho cách thiếu mẫu này.

[Thiết kế hậu kiểm](EXTENSION.md) · [Nghiệm và nhân tử đối ngẫu](witnesses.json) · [Cách tính lại ví dụ](counterexample.py) · [Chứng minh và nguồn](METHODS.md)

## Nghiên cứu chính đã chốt trước đo

**Câu hỏi quyết định.** Nếu chưa biết bao nhiêu người sẽ cân nhắc, có cách giảm mức bỏ lỡ lớn nhất khi chọn biểu chung, với cùng thời gian và chi phí thử không?

- [P02 gốc](../../projects/P02/README.md) duyệt 1.872 biểu hai hoặc ba bậc. Mỗi người được chọn nhiều nhất một gói, vẫn có quyền giữ gói cũ, dùng lẻ hoặc ngừng dùng. [Báo cáo đã công bố](../../adaptive/REPORT.md) cho thấy chính sách giảm hối tiếc buộc mở ở nghiên cứu trước **thua 594,38** bình quân so với tối ưu danh nghĩa. Kết quả này dùng bài toán khác, không gộp vào so sánh dưới đây.
- [Kiểm chéo](../../quality/menu/README.md) chỉ ra việc buộc mở có thể lỗ ngay cả khi đã biết thị trường. [Kiểm quyền chờ](../../quality/research_review/README.md) cho thấy thử rồi quyết định có lợi trong một thiết kế, nhưng mất lợi thế khi đo sai. Lần này nhãn trả phí được ghi **đúng**, người không cân nhắc không vào tập hỏi.
- [Giao thức](PROTOCOL.md) giữ dãy phát triển 4601–4618 để học, 4619–4630 để đánh giá. Từng hạt có ba tình huống cùng thông tin ban đầu, mỗi tình huống nặng 1/3. Cả dãy đã được dùng trong nghiên cứu cũ. Không có xác nhận trên dữ liệu mới.
- Gọi q là tỷ lệ cân nhắc, bằng nhau trong mọi kiểu hồ sơ ở thí nghiệm chính. Người không cân nhắc chỉ dùng các lựa chọn ngoài. Số người có trả phí của biểu 676 trong tập thử chỉ phản ánh hành vi **có điều kiện đã cân nhắc**. Chi phí vận hành vẫn tính trên cả thị trường. Có thể không mở, mở ngay hoặc hỏi 16, 48 hay 144 lượt rồi chọn biểu hoặc bỏ. Mọi quyết định được [lưu trước khi chấm](decisions.json).
- Cận biết trước là lãi cao nhất nếu biết cả thị trường và q, được mở ngay hoặc bỏ. Trừ lãi của quy tắc khỏi cận để tính **mức bỏ lỡ**. Trong mỗi hạt, lấy trung bình ba tình huống ở từng q, rồi lấy mức bỏ lỡ lớn nhất từ 25% tới 100%. Cuối cùng lấy trung bình 12 hạt. **Lãi càng cao càng tốt, mức bỏ lỡ càng thấp càng tốt.**

### Cùng thông tin về trả phí

| Quy tắc | q = 25% | q = 50% | q = 62,5% | q = 75% | q = 100% | Bỏ lỡ lớn nhất bình quân |
|---|---:|---:|---:|---:|---:|---:|
| Không mở · none | 0 | 0 | 0 | 0 | 0 | 40.943,82 |
| Mở ngay biểu 676 · fixed | −14.764,51 | −9.129,01 | −6.311,27 | −3.493,52 | 2.141,97 | 38.801,85 |
| Tối ưu danh nghĩa · nominal | −13.620,85 | 808,29 | 8.022,86 | 15.237,44 | 29.666,58 | 15.996,91 |
| Quyết định ngay theo lịch sử · immediate | −14.821,94 | 956,12 | 8.845,15 | 16.734,18 | 32.512,24 | 15.604,78 |
| Quyền chờ cũ · option | −6.651,00 | 7.220,53 | 14.156,29 | 21.092,06 | 34.963,58 | 7.433,83 |
| Giả định độ phủ thấp nhất · floor | 0 | 0 | 0 | 0 | 0 | 40.943,82 |
| Giả định điểm giữa · mid | −4.685,21 | 8.312,35 | 14.811,13 | 21.309,91 | 34.307,47 | 6.636,35 |
| Chọn một bảng tất định · pure | −5.428,10 | 7.983,21 | 14.688,87 | 21.394,52 | 34.805,84 | 6.465,79 |
| **Cân bằng hai biên · robust** | **−5.417,56** | **7.988,26** | **14.691,17** | **21.394,08** | **34.799,90** | **6.462,34** |

[Bảng đủ 3.456 dòng](scores.csv) · [Tổng hợp và hiệu ghép cặp](summary.json). Quy tắc `robust` tối ưu phân phối trên hai kế hoạch, rút một lần cho cả thị trường trước khi thử. Mô phỏng tính đúng kỳ vọng của phân phối này. `pure` giữ thành phần có mức bỏ lỡ dự báo nhỏ hơn. Không chọn phí riêng cho từng người. `floor` bỏ ngay cả 12 lần. Các phương án có quyền chờ còn lại trong bảng đều thử 144 lần ở cả 12 hạt.

| Hiệu ghép cặp, dấu dương có lợi cho robust | Trung bình | Khoảng t 95% mô tả | Thắng / hòa / thua |
|---|---:|---:|---:|
| Giảm mức bỏ lỡ so với option, chỉ tiêu chính | +971,49 | [813,71 đến 1.129,27] | 12 / 0 / 0 |
| Giảm mức bỏ lỡ so với mid | +174,01 | [15,61 đến 332,41] | 10 / 0 / 2 |
| Giảm mức bỏ lỡ so với pure | +3,45 | [−33,00 đến 39,89] | 6 / 0 / 6 |
| Lãi của robust trừ option khi q = 100% | −163,68 | [−382,04 đến 54,68] | 5 / 0 / 7 |

Hiệu chính có trung vị 1.025,28, độ lệch chuẩn mẫu 248,33, nhỏ nhất +452,54 tại 4623. Có tín hiệu cải thiện theo chỉ tiêu đã chốt, nhưng phần lớn lợi ích so với quy tắc cũ cũng đạt được bằng giả định đơn giản ở điểm giữa. So với `mid`, phương án mới thua tại 4622 và 4629, nặng nhất 254,99. Chưa có căn cứ thực nghiệm để buộc dùng phép rút ngẫu nhiên thay cho một bảng cố định.

**Tránh hiểu sai.** Khi q = 25%, lãi `robust` vẫn âm và thấp hơn `mid`. Xác suất mở giảm từ 72,13% của `option` xuống 66,41% nhưng xác suất lỗ ròng hầu như giữ nguyên, lần lượt 83,42% và 83,40%. Hủy sau thử vẫn mất tiền. Cả ba tình huống đều âm nếu xét lãi trung bình của `option` ở độ phủ này. Tại 30 trong 36 thị trường, cận khi cho phép bỏ bằng 0.

Khi giữ nguyên `option`, lãi bình quân hòa vốn ở q khoảng **36,99%**. Đây là nghiệm của đường lãi bình quân dưới giả định đồng nhất. Nếu q chỉ 10% ngoài miền thiết kế, `option` lỗ 14.973,91 và `robust` lỗ 13.461,05. Nếu q = 25% nhưng chi vận hành cùng giảm theo độ phủ, kết quả lại dương 7.900,90 và 7.859,98. Kết luận phụ thuộc cả cách tính chi phí cố định.

## Nếu mua thêm thông tin về người không vào mẫu

Giảm số phản hồi trả phí xuống 120. Dùng 24 lượt còn lại đo trực tiếp trạng thái cân nhắc trên toàn thị trường. Cùng phí 1.120 và cùng một tháng chờ. `blind120` bỏ qua số dương J, dùng q = 62,5%. `plugin` dùng J/24. `probe` dùng (J+1)/26. Giả định phép đo mới chính xác và rẻ như mỗi phản hồi cũ cần bằng chứng riêng trước khi xem xét ứng dụng.

| Quy tắc | Lãi q = 25% | Lãi q = 100% | Bỏ lỡ lớn nhất trên 5 điểm | Lãi q = 25% khi 50% người không cân nhắc bị ghi dương |
|---|---:|---:|---:|---:|
| blind120 | −4.673,13 | 33.855,81 | 7.088,01 | −4.673,13 |
| plugin | −1.306,27 | 34.703,34 | 6.240,48 | −4.694,37 |
| probe | −1.342,90 | 34.699,23 | 6.244,59 | −4.646,70 |

So với bỏ qua J, `probe` giảm mức bỏ lỡ trung bình trên lưới 843,42, khoảng mô tả từ 342,04 đến 1.344,80, 10 thắng và 2 thua. Có thông tin mới giúp ích trong giả định này. Tuy nhiên, `probe` còn kém `plugin` 4,10 theo cùng tiêu chí. Tại q = 25%, `probe` lỗ ròng với xác suất 90,85% do thường hủy sau khi đã trả phí. Ghi nhầm dương làm gần hết lợi ích. Không suy cận trên toàn đoạn từ năm điểm vì phân phối J đổi theo q.

## Từ độ phủ chung đến nhóm bị thiếu · Hậu kiểm

Với cùng một nhóm bị thiếu qua cả ba tình huống trong từng hạt, tìm tỷ trọng nhỏ nhất đủ làm lãi `option` về 0. Giữ tỷ trọng từng phân khúc và luật K. Kết quả là **41,82%** bình quân, thấp nhất 26,20% ở 4620, cao nhất 49,01% ở 4625. Nếu loại đồng đều mọi kiểu hồ sơ, ngưỡng bình quân theo hạt là 61,81%. Trung bình các nghiệm theo hạt khác nghiệm của lãi bình quân 1 − 36,99%.

- Nếu chỉ cho thiếu đúng 25%, đối thủ làm lãi `option` giảm từ 21.092,06 xuống 11.626,73, vẫn dương trên cả 12 hạt. Trên đúng thành phần khách đó, `robust` đạt 12.287,26, thấp hơn `mid` đạt 12.537,58. Đối thủ tối ưu riêng để làm khó `option`. Các số còn lại không phải cận tệ nhất của từng chính sách.
- Sau khi có nghiệm ngưỡng, giữ lại cùng tỷ lệ của từng phần còn cân nhắc để đạt q = 50%. Lãi `option` bình quân chuyển từ +7.220,53 khi thiếu đều xuống −2.533,99. 11/12 hạt đổi từ dương sang âm. Hạt 4620 vốn đã âm ở q này. Đây là ví dụ khả thi, chưa khẳng định đạt đáy ở q = 50%. Cách dựng cũng cho cặp thị trường mở đầu.
- Kết quả chỉ áp dụng cho thống kê tổng hợp đã nêu. Nếu quan sát phản hồi theo hồ sơ, lý do không tham gia, tỷ lệ miễn, mức dùng quyền lợi hay biên lãi, hai thị trường có thể phân biệt được. Cần thẩm định riêng mẫu ngoài nhóm tự nguyện và tính chất chi phí vận hành. Khi chưa làm được, giữ quyền không triển khai vẫn quan trọng hơn việc chỉ tối ưu biểu trong mô hình.

## Chạy lại

Từ gốc với môi trường dự án, UTF-8 và một luồng. Các lệnh sau chỉ đọc bằng chứng và trả mã 0 nếu thành công.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$py = '.venv/Scripts/python.exe'
& $py -B -m research.menu_stress.experiment --check
& $py -B -m research.menu_stress.witness
& $py -B -m research.menu_stress.counterexample
& $py -B -m pytest research/menu_stress -q -p no:cacheprovider
```

`--check` đối soát từng quyết định và dòng điểm từ các tệp đã lưu. `witness` kiểm nghiệm và đối ngẫu mà không gọi lại bộ giải. `counterexample` dựng lại cặp thị trường. Kiểm thử có bước tái tạo toàn bộ bảng quyết định, ví dụ nhỏ duyệt hết quy tắc và các ca sửa hỏng. Trong một bản sao chỉ có mã nguồn của thư mục này và đủ phụ thuộc của dự án, chạy `-m research.menu_stress.experiment --build` rồi `-m research.menu_stress.adversary` để tạo bộ bằng chứng mới. Cả hai từ chối ghi đè. Nghiệm đồng hạng có thể thay đổi theo môi trường.

[Chi tiết toán và bài tập](METHODS.md) · [Bàn giao](HANDOFF.md) · [Dấu nguồn chính](sources.json)
