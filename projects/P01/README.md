# P01 • Liên hệ ai, về sản phẩm nào, bằng kênh nào?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy tại thư mục gốc bằng `.\.venv\Scripts\python.exe lab.py run P01 --profile small --seed 42`.

**[Bài tự chấm · Phân bổ hai kênh](../../training/starter/README.md)**

**[Chấm và lưu đúng bản đã làm](../../training/submission/README.md)**

## Kiến thức cần biết

Trước chiến dịch 30 ngày, người phụ trách tiếp thị chọn tối đa một đề xuất cho mỗi khách. Im lặng là một lựa chọn có giá trị tăng thêm bằng 0. Mục tiêu là **nghìn đồng ròng tăng thêm trong kỳ**, trong giới hạn liên hệ và ngân sách. Đối chứng xếp theo xác suất phản hồi và theo giá trị ròng ở cùng điều kiện. Tất cả con số là giả định đào tạo.

| Khách | Gọi | Nhắn |
|---|---:|---:|
| A | 100 | 95 |
| B | 90 | 10 |
| C | 65 | 40 |

Có một suất gọi, hai suất nhắn. Tham lam chọn gọi A rồi nhắn C, B, được 150. Đổi lượt gọi từ A cho B mất 5 ở A nhưng thêm 80 ở B, tổng đạt 225. Nếu gọi C thì chỉ được 170. Không gọi ai thì tối đa 135. Đó là chứng minh bằng cách xét hết người được gọi.

## Đề bài giao cho kỹ sư

Mỗi hàng j mô tả một đề xuất hợp lệ cho khách i(j), kênh c(j), sản phẩm và ngày thực hiện. Dữ liệu phản ánh thời điểm ra quyết định. Không dùng phản hồi tương lai. Đặt p0 và p1 là xác suất mua khi không gửi và khi gửi. Biên lợi nhuận trước rủi ro là m, chi phí liên hệ f, ưu đãi chỉ trả khi mua h, chi phí dịch chuyển và rủi ro tăng thêm là d và r. Người đã định mua cũng có thể dùng ưu đãi.

* Giá trị dự báo v = (p1 − p0)m − f − p1 h − d − r. Dự phòng cứng b = f + h. Đặt trước tiền không đồng nghĩa đã chi.
* Chọn xⱼ bằng 0 hoặc 1 để tối đa hóa Σ vⱼ xⱼ. Tổng x theo khách không quá 1, theo kênh không quá công suất, Σ bⱼ xⱼ không quá ngân sách. Khách từ chối hoặc đủ tần suất, sản phẩm hay kênh không phù hợp phải bị loại trước xếp hạng.
* Không có chỉ tiêu mềm phải bù. Với ngân sách và công suất không âm, tập rỗng luôn khả thi. Dữ liệu âm vô lý hoặc thiếu khóa là lỗi đầu vào.
* Nộp tệp quyết định gồm hàng đã chọn (id, channel, offer), tổng dự báo, trạng thái, cận và khoảng cách nếu có. Chấm lại trên thế giới mô phỏng ẩn có cùng kỳ hạn, so lợi ích sau chi phí và kiểm tra mọi giới hạn cứng.

## Bài giải tham khảo

Đọc [bộ giải](model.py), [dữ liệu](market.py), [kiểm định](audit.py) và [kiểm thử](test_p01.py).


### Biến đổi và cận chất lượng

Bảng trong [mô phỏng](simulation.py) lưu theo cột để không tạo một đối tượng Python cho mỗi lựa chọn. `from_matrix` nhận ma trận khách × kênh. `from_offers` nhận đề xuất do bộ phận khác định giá sẵn, buộc có `id, channel, value, cost`, tùy chọn `product, day, eligible, response`. Các mã và ngày tính từ 0. `offer` chỉ vào hàng gốc, kể cả khi đã lọc. Bên cung cấp phải xác nhận điều kiện chính sách trước khi ghi giá trị ròng. Đề xuất đã trừ phí trong `value` không bị trừ tiếp khi kiểm tra `cost`.

Mặc định `products=6` loại tiện ích giả định, lần lượt ưu tiên kênh số, tái kích hoạt, chi tiêu, số dư, thanh toán thường xuyên và thu nhập. Hai mốc trong 30 ngày, ba kênh gọi, tin nhắn và ứng dụng. Giới hạn theo kênh lần lượt là 6%, 15%, 22% số hồ sơ, làm tròn xuống. Chi phí liên hệ 5, 0,9 và 0,15 nghìn đồng. Tổng quỹ cam kết bằng 2,5 nghìn đồng nhân số hồ sơ ban đầu. Loại người đã có ít nhất hai lượt liên hệ trong kỳ. Mọi tham số là giả định. Mảng `margin, gift, fees` chứa giá trị mỗi lượt, `risk` là tỷ lệ chiết giảm lợi ích dương theo hồ sơ, `shift_share` là tỷ lệ dịch chuyển 12%. Đây là chiết giảm phục vụ đào tạo, không phải ước lượng tổn thất tín dụng.

1. Lọc chi phí vượt quỹ, kênh đã đóng và giá trị không dương. Xếp theo khách, giá trị giảm dần, kênh, sản phẩm, ngày, hàng gốc để xử lý hòa điểm. Sau đó có thể cắt còn k lựa chọn mỗi khách. Bộ đối chứng vẫn thấy toàn bộ tập hợp lệ.
2. Với tối đa 6.500 biến dùng quy hoạch nguyên 0–1 HiGHS, ma trận thưa mỗi cột có tối đa ba hệ số khác 0. Trường hợp xấu nhất có thể phải xét số nút tăng theo hàm mũ. Thời hạn mặc định 3 giây. Nếu hết giờ chưa có nghiệm thì dùng tham lam khả thi. Nếu hòa điểm, nhận nghiệm bộ giải chọn theo thứ tự cột ổn định. Cận và trạng thái tối ưu chỉ có ý nghĩa với mục tiêu dự báo cùng dung sai số.
3. Trên bảng lớn, định giá từng suất kênh bằng λ và mỗi đơn vị ngân sách bằng μ, tất cả không âm. Điểm sau trừ giá là tⱼ = vⱼ − λ[c(j)] − μ bⱼ. Khi đó **cận trên** là Σ λ[c] C[c] + μ B + Σᵢ max(0, maxⱼ thuộc i tⱼ). Thật vậy, cộng giá tài nguyên tối đa vào phần giá trị đã trừ giá không thể thấp hơn giá trị một nghiệm khả thi. Bỏ ràng buộc tài nguyên khiến mỗi khách chỉ cần chọn một đề xuất tốt nhất, tăng tiếp cận trên. Tối thiểu hóa gần đúng cận bằng L-BFGS-B, dùng hướng dưới vi phân là tài nguyên còn dư. Hàm lồi gấp khúc nên không cam kết hội tụ của thủ tục này. Cận vẫn đúng tại mọi vector giá không âm.
4. Chọn theo điểm sau trừ giá trong giới hạn thật rồi giữ phương án dự báo cao hơn giữa nó và tham lam thường. Tính lại cận trên toàn bộ tập trước khi cắt k. Với E đề xuất, T lần tính hàm đối ngẫu, thời gian xấp xỉ O(E log E + TE), bộ nhớ O(E + n). Báo FEASIBLE cho cách gần đúng kể cả khi sát cận. Mã không làm tròn điểm thành số nguyên trước khi tối ưu.

Bộ chấm dùng `demand` để biến đổi xác suất tự mua, `sensitivity` để biến đổi hiệu ứng cùng nhiễu theo nhu cầu và `default` để đổi độ lớn rủi ro. Giá trị báo cáo là kỳ vọng có điều kiện trên thế giới ẩn, không phải tiền đã thu. Đây là điểm dự báo giả định, chưa học mô hình từ dữ liệu thật.

### Đo trên tập phát triển

Tái tạo bằng PowerShell tại gốc. Có thể cài đặt đường dẫn import riêng cho lần chạy này.

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m projects.P01.experiment
.\.venv\Scripts\python.exe -m pytest projects/P01 -q
```

[33 phép đo](study.csv) trong [thí nghiệm](experiment.py), mỗi cấu hình 250 khách trên ba seed 17, 42, 59. Không trộn vào đánh giá xác nhận cuối. Mỗi lần chạy tạo thư mục mới dưới `runs/solver_P01_*`. Dưới đây là lát cắt seed 42. Thời gian bao gồm lọc, tối ưu và tạo quyết định trên máy phát triển, không gồm sinh hồ sơ hay kiểm định.

| Phương án | Biến | Giây | Dự báo | Chấm ẩn |
|---|---:|---:|---:|---:|
| MILP đầy đủ | 2.493 | 0,422 | 428,72 | 431,03 |
| Chỉ giữ 1 | 168 | 0,094 | 390,02 | 407,01 |
| Giữ 3 | 500 | 0,024 | 425,79 | 420,84 |
| Định giá và sửa | 2.493 | 0,008 | 428,45 | 432,20 |
| Bỏ định giá | 2.493 | 0,002 | 363,41 | 402,54 |

Giữ một đề xuất làm mất 9,0% mục tiêu dự báo ở seed 42. Giữ ba mất 0,68%. Do nhánh cận phụ thuộc cấu trúc, ít biến hơn chưa chắc nhanh hơn. Phương án gần đúng thua dự báo nhưng thắng khi chấm ẩn ở hai trong ba seed. Bỏ rủi ro hay dịch chuyển khi lập kế hoạch vẫn phải tính đủ khi chấm. Đôi lúc bỏ một thành phần tăng điểm ẩn, cho thấy chưa thể suy ra lợi ích thực tế chỉ từ tối ưu chính xác. Khi hiệu ứng chỉ còn 60%, ở seed 42 chính sách dùng định giá còn 168,35 nghìn đồng trên bộ chấm.

Lỗi đã sửa gồm ngày quá kỳ, chỉ mục kênh 8 bit khi cộng số khách lớn, thiếu cột điều kiện và nghiệm vượt quỹ nhỏ do dung sai. Dùng dung sai khả thi chặt hơn và kiểm lại tổng bằng phép cộng chính xác cao. Nếu phải sửa nghiệm, bỏ nhãn tối ưu. Các ca kiểm thử cố tình thay đổi kết quả đã lưu để chứng minh bộ kiểm tra phát hiện sai.

## Thí nghiệm tự làm

* Tìm lỗi khi cho người từ chối vào danh sách, hoặc cho chi phí 0,5 và 0,5000009 tranh quỹ 1. Chứng minh bộ kiểm định bác bỏ quyết định sai.
* Giảm số suất gọi rồi so k bằng 1, 3 và toàn bộ trên cùng thế giới. Giải thích tại sao mất một lựa chọn thứ hai có thể gây thiệt hại lớn. Hãy bảo vệ việc định giá tài nguyên ngay cả khi bộ giải chính xác đạt điểm dự báo cao hơn.
* Đo 1.000 rồi 10.000 khách, dự tính số biến và RAM trước khi tăng lên 100.000. Không coi giải từng khối là tối ưu toàn bộ. Sửa bộ sinh để thêm ngày liên hệ nhưng vẫn giới hạn chung theo kênh và quỹ.
* Chấm 30 điểm cho kiểm định điều kiện, 30 điểm cho đối chiếu vét cạn, 20 điểm cho số đo cùng seed và 20 điểm cho giải thích dự báo so với chấm ẩn. Trượt nếu dùng tương lai, chọn sai người hoặc vượt quỹ.

## Thực tế triển khai

Cần nhật ký quyền liên hệ theo kênh và thời điểm, lịch sử gửi kể cả từ chối, chi phí đã đối soát, doanh thu nền, nhóm đối chứng ngẫu nhiên và theo dõi khiếu nại. Chạy ở chế độ quan sát trước, so phễu chuyển đổi và chi phí tăng thêm qua đủ kỳ. Nếu dữ liệu quyền liên hệ thiếu, không đưa khách vào danh sách. Khi nguồn giá hay công suất sai, dừng chiến dịch, kiểm tra bằng người và chỉ phục hồi chính sách cũ sau khi kiểm lại giới hạn. Không có thao tác gửi thật trong mô phỏng.


## Mở rộng theo khối với danh mục 50 bậc

[Chương trình xử lý theo khối](stream.py) có [kiểm thử](test_stream.py) riêng. Chạy từ thư mục gốc. Thử cỡ nhỏ trước để đo tài nguyên và không chạy nhiều lượt tải lớn cùng lúc.

```powershell
$env:PYTHONPATH = "src"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m projects.P01.stream --n 1000 --block 1000 --exact
.\.venv\Scripts\python.exe -m projects.P01.stream --n 1000 --block 250 --exact
.\.venv\Scripts\python.exe -m projects.P01.stream --n 50000 --block 10000 --products 50 --seed 42
```

Đây là danh mục thưa gồm 50 bậc giá của sáu họ sản phẩm. Hai họ đầu có chín bậc, bốn họ còn lại có tám. Mỗi người chỉ đủ điều kiện một bậc trên mỗi họ hợp lệ. Gọi x là chi tiêu tháng tính bằng nghìn đồng, riêng họ 2 dùng x = chi tiêu − 4.000 vì ngưỡng đủ điều kiện đã là 4.000. Chỉ số bậc từ 0 bằng phần nguyên của số bậc nhân x/(x+6.200). Bậc cao có biên lợi nhuận và ưu đãi cao hơn. Không có 50 lựa chọn độc lập cho từng người. Tối đa 36 hàng mỗi khách sau khi xét hai mốc và ba kênh.

Cứ 1.000 hồ sơ dùng một luồng giả lập riêng, gắn với seed gốc và chỉ số cụm. Kích thước khối giải không làm đổi quần thể. Mã toàn cục bằng vị trí đầu khối cộng mã cục bộ. Với k khách đầu tiên, giới hạn lũy kế là 6%, 15%, 22% số hồ sơ theo kênh, làm tròn xuống, cộng 2.500k đồng quỹ. Lấy giới hạn lũy kế trừ số đã dùng để ra quyền chi khối mới. Không mượn trước, không bỏ số dư. Từng chính sách có sổ riêng trên cùng dữ liệu. Báo cận toàn cục bằng cùng một bộ giá đối ngẫu của khối đầu áp cho tất cả đề xuất, kể cả khi khối sau hết quỹ. Nếu giá bằng 0, cận có thể rất lỏng.

Cùng 1.000 khách, seed 42, 17.712 đề xuất đủ điều kiện và 9.933 biến dương. MILP toàn bộ đạt 1.763,20 nghìn đồng dự báo. Bốn khối MILP 250 khách đạt 1.756,44, giảm 0,38% dù từng khối tối ưu. Chấm ẩn tương ứng 1.703,19 và 1.677,85. Với 50.000 khách, 5 khối 10.000, lượt thí điểm dùng 169 MiB RAM đỉnh và 1,80 giây trên máy phát triển. Đo lại trên máy đích trước khi tăng tải.

Mỗi lần chạy ghi một thư mục mới `runs/solver_stream_.../P01`, gồm chỉ số, cấu hình, trạng thái, bảng tổng hợp theo khối và dấu vân tay đầu vào, quyết định. Kiểm định từng khối trên dữ liệu đã tuần tự hóa rồi đọc lại, sau đó chỉ giữ bằng chứng gọn và cách tái tạo. Dùng `--replay runs/solver_stream_... --index 0` để tạo lại một khối và kiểm sổ tổng. Dùng `--resume runs/solver_stream_...` cho lượt gián đoạn có sổ và checkpoint khớp nhau. Không nối vào kết quả đã hoàn tất hay khác phiên bản mã.
