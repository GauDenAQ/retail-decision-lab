# RDL-22 · Khi hồ sơ đến sớm, có nên đổi ca và ưu tiên người đã chờ lâu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận phát triển.** Khi đỉnh đến sớm hai giờ, đổi ca giúp nhiều hơn đổi cách chọn việc. Trên lịch thích nghi, bảo vệ hồ sơ chờ từ 90 phút giúp giảm số chờ trên 120 phút nhưng phải đánh đổi số đúng hạn. Ngày thường, lịch P09 kết hợp EDF đạt kết quả tốt hơn phương án mới ở cả số đúng hạn và p95 chờ. Một ngưỡng đếm đơn giản gần như tái tạo kết quả của dự báo phức tạp. Xem [bảng kết quả và ngày thua](RESULTS.md).

Chạy tại gốc dự án với môi trường của v1.1.0.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest studies/queueing -q -p no:cacheprovider
.\.venv\Scripts\python.exe -c "import json; from studies.queueing.api import run, audit; r=json.loads(json.dumps(run(3401,'shift'),allow_nan=False)); print(r['disclaimer']); print(r['methods']['candidate']); print(audit(r))"
.\.venv\Scripts\python.exe -m studies.queueing.evidence
~~~

Lệnh cuối chạy trọn dãy phát triển, kiểm các tệp đã ghi rồi đối chiếu [khóa](lock.json). Mỗi lần có thư mục riêng dưới `.cache/queueing/`. Không cần mạng. [Giao thức](PROTOCOL.md) tách dãy phát triển khỏi xác nhận mới.

## 1. Điều cần biết

Trưởng ca phải chọn giờ bắt đầu của từng nhân viên trước ngày, quyết định có điều chuyển ở phút 30 và chọn hồ sơ cho người rảnh. Có thể giữ nguyên ca, để người rảnh nếu không có việc phù hợp và chuyển tồn sang sổ cuối kỳ. Mô phỏng dừng ở phút 600.

- Dùng trực tiếp [bộ sinh P09](../../projects/P09/model.py) và [quần thể chung](../../src/retail_lab/world.py). Mỗi ngày có 750 hồ sơ, 68 người. Nhân viên thuộc nhóm chuyên môn 0, 1, 2 hoặc đa kỹ năng 3. Thời lượng mỗi việc được biết lúc hồ sơ đến. Không chia việc, không vượt ca, không giao sai kỹ năng.
- Cấu hình gốc có hai ca [0,360) và [240,600). Lịch cố định có 34 người mỗi ca. Lịch tối ưu tải lịch sử P09 có 17 người ca sớm và 51 người ca muộn. Phương án điều động thêm quyền chuyển một số người chưa vào ca sang [60,420) với 30 phút báo trước. Luôn giữ 24.480 phút công danh nghĩa. Quyền này đòi hỏi trực dự phòng hoặc thỏa thuận riêng, chưa biết chi phí.
- Xác suất giả định phải sửa là 16%. Chỉ khi lượt đầu hoàn tất mới biết cờ sửa. Sau 12 phút, hồ sơ cần kỹ năng kế tiếp theo vòng 0, 1, 2 và một nửa thời lượng làm tròn lên. Hạn ban đầu giữ nguyên. Kết thúc đúng phút hạn được tính đúng. Tồn gồm cả hồ sơ đang đợi trả lại, kể cả khi lần sửa sẵn sàng sau phút 600.
- Tình huống **base** giữ giờ gốc. Với **shift**, thay giờ $h$ bởi $\max(0,h-2)$, giữ phút lẻ, tính lại hạn từ lúc đến và chặn ở phút 600. Hạn danh nghĩa thuộc 60, 90, 120, 180 phút. Cả hai tình huống dùng cùng hạt cho cùng loại hồ sơ, mức khẩn và cờ sửa. Đến sớm cũng thay đổi ảnh hưởng của giờ đóng cửa.
- Điểm chính $Y=\sum_i 1\{C_i\le d_i\}$, trong đó $C_i$ là phút hoàn tất lần bắt buộc cuối cùng, bằng vô cùng nếu tồn. Tỷ lệ đúng hạn bằng $100Y/750$. Số đúng hạn cộng số hoàn tất muộn và số tồn luôn bằng 750. Đơn vị so sánh là ngày.

**Ví dụ tính tay.** Một người, hai hồ sơ đến cùng lúc, cần 30 và 10 phút, hạn ở phút 20 và 25. Ưu tiên hạn gần nhất (EDF) cho cả hai trễ. Nhận việc còn kịp trước được một đúng hạn. Ngược lại, nếu một hồ sơ đã trễ và chờ đủ 90 phút, nhận nó trước có thể khiến hồ sơ vừa tới mất hạn. [Bộ kiểm](test_queueing.py) có cả hai chiều.

## 2. Bài giao kỹ sư

[Đề bài, cách nộp và thang điểm](EXERCISE.md) yêu cầu xử lý báo động nhầm mà không được đọc phần còn lại của ngày. Xem [P09 gốc](../../projects/P09/README.md) và [phân tích tách lịch khỏi thứ tự](../../research/p09_followup/README.md) để hiểu nguyên nhân chọn đối chứng.

## 3. Bài giải tham khảo

### Lịch gốc và chứng nhận

Lịch sử có tải $H_{kh}$ theo kỹ năng và giờ. Vận hành dùng lại lịch đã tính một lần trên cấu hình chuẩn, giữ thứ tự người của v1.1.0. Kiểm thử và chương trình tái lập gọi lại HiGHS của P09 để xác nhận nghiệm trùng. Hàm `audit` kiểm tra lịch đã khóa độc lập với HiGHS. Nếu đổi dự báo hoặc nhân sự, cần tính lại lịch.

Có thể kiểm bằng tay. Với $x$ người vào ca sớm, bỏ ràng buộc kỹ năng cho cận trên
$U(x)=\sum_h\min(\sum_k H_{kh},60n_h)$, với $n_h=x$ ở bốn giờ đầu, $68$ ở hai giờ giữa và $68-x$ ở bốn giờ cuối. Duyệt $x=0,\ldots,68$ cho cực đại 18.188,64 phút tại 17 và 18. P09 chọn 17, gồm 4, 4, 4, 5 người theo từng nhóm. Tại từng giờ, lấy tải trừ phần nhân sự chuyên môn phục vụ được, cộng phần dư dương rồi trừ công suất đa kỹ năng, chặn dưới bởi 0. Lấy tổng tải trừ tổng dư cuối cùng đạt đúng cận. Chứng nhận này chỉ áp dụng cho độ phủ tải.

### Dự báo và duyệt bảy lựa chọn

[Quy tắc quyết định](policy.py) chỉ nhận hồ sơ sẵn sàng, thông tin người rảnh hoặc số đếm $z$ các lượt đến đầu tiên có phút đến **nhỏ hơn 30** và bảng lịch sử. [Môi trường](events.py) quản lý riêng lịch đến, cờ sửa và đồng hồ. [Bộ nối](inputs.py) giữ hạt và nhãn tình huống bên ngoài chính sách.

Xét giả thuyết $s=0,1,2,3$ giờ đến sớm. Dịch tải lịch sử theo từng giả thuyết, gộp mọi giờ âm vào giờ đầu. Dùng trung bình lịch sử $a=29{,}376$ phút công mỗi hồ sơ, gồm sửa dự kiến theo công thức P09. Chia tải giờ đầu cho $2a$ được bốn kỳ vọng $\lambda_s$ lần lượt bằng 11,25 · 30 · 56,25 · 97,5 hồ sơ. Cập nhật trọng số

$$
 w_s\propto \pi_s\exp\left[\tfrac12(z\log\lambda_s-\lambda_s)\right],
 \qquad \pi=(0{,}55,0{,}20,0{,}15,0{,}10).
$$

Đây là xấp xỉ Poisson giảm độ nhạy bằng số mũ 1/2. Bộ sinh cố định tổng ngày nên phân phối đếm thực trong mô phỏng là nhị thức. Trọng số chưa được hiệu chỉnh xác suất. Dùng $D_{s0}=a(z+\lambda_s)$, các giờ còn lại giữ tải lịch sử đã dịch. Tổng dự báo có thể khác tổng thực tế. Không trừ lùi số chưa đến dựa trên tương lai.

Đặt $m\in\{0,4,8,12,16,20,24\}$ là số người chuyển, mỗi tổ gồm đủ bốn nhóm kỹ năng, theo thứ tự người ca muộn. Lấy 92% công suất danh nghĩa để dự phòng mất thời gian khi ghép việc. Gọi $n_h(m)$ là số người trong ca ở giờ $h$. Từ $B_{s,-1}=0$ tính

$$
 B_{sh}=\max(0,B_{s,h-1}+D_{sh}-55{,}2n_h(m)),\qquad
 L_s(m)=\sum_{h=0}^9 B_{sh}+4B_{s9}.
$$

Chọn $m$ nhỏ nhất trong số phương án tối thiểu hóa
$0{,}9\sum_s w_s L_s(m)+0{,}1\max_s L_s(m)+15m$ sau làm tròn sáu chữ số thập phân. Hai phần rủi ro tương đương xét phân phối $0{,}9w+0{,}1q$ với $q$ bất kỳ trên bốn giả thuyết, vì trung bình theo $q$ cực đại khi dồn khối lượng lên kịch bản xấu nhất. Hệ số 15 là chi phí quy đổi trong hàm phạt, không phải phút làm thêm hoặc giá tiền. Toàn bộ hệ số là giả định mức D. Duyệt đủ bảy phương án cho nghiệm đúng của mô hình xấp xỉ này. Mô hình gộp kỹ năng và không mô tả từng hạn, nên lịch và luồng quyết định thực được ghi **FEASIBLE**, chưa có cận tối ưu cho $Y$.

### Chọn việc và bảo vệ chờ

Tại mỗi mốc, thu nhận hết hồ sơ đã mở và xử lý xong. Xét chuyên môn hẹp trước đa kỹ năng, ca kết thúc sớm trước, sau đó mã người. Loại việc không đủ kỹ năng hoặc không thể xử lý liên tục trong phần ca còn lại. Nếu có việc phù hợp, luôn nhận việc.

1. Nếu đã chờ cộng dồn ít nhất 90 phút, ưu tiên lâu nhất rồi hạn gần.
2. Trong số còn lại, ưu tiên việc còn kịp hoàn tất lượt hiện tại, hạn gần rồi thời lượng ngắn.
3. Với việc chắc chắn muộn ở lượt này, ưu tiên chờ lâu rồi hạn gần. Khi hòa dùng phút sẵn sàng rồi mã hồ sơ.

Thời gian chờ cộng cả hai lượt, loại thời gian xử lý và 12 phút chuẩn bị sửa. Một hồ sơ đủ điều kiện đã qua ngưỡng không thể bị hồ sơ mới chưa qua ngưỡng chen trước. Điều này không bảo đảm ai cũng được phục vụ, vì kỹ năng, độ dài ca và những việc chờ lâu hơn có thể ngăn nhận việc. Với hồ sơ tồn, chỉ đo đến phút 600. Phân vị nội suy tuyến tính trên tất cả hồ sơ đã đến.

Chi phí tính lịch là $O(7\cdot4\cdot10)$. Với $E$ sự kiện, $T$ mốc, $S$ nhân viên, $Q$ kích thước hàng chờ lớn nhất, mô phỏng dùng $O(E\log E+TS(\log S+Q))$ cùng mười lần sắp phân vị $O(N\log N)$ mỗi lần. Bộ nhớ tuyến tính theo số hồ sơ, nhân viên và hành động. Không huấn luyện mô hình.

### Giao diện, dữ liệu và kiểm toán

[API](api.py) cung cấp `run(seed: int, scenario: str) -> dict` và `audit(record: dict) -> list[str]`. Kết quả JSON có thông báo, giải thích, số hồ sơ, đơn vị, hạt, tình huống, SHA-256 của dữ liệu và cờ sửa, số đo và quyết định từng phương pháp. Cờ sửa không xuất ra trước quyết định. [] nghĩa là kiểm toán khớp.

| Trường quyết định | Cách đọc |
|---|---|
| starts | Phút bắt đầu ca thực tế theo chỉ số người. Ca ban đầu xác định theo tên phương pháp |
| review | Rỗng nếu không đổi lịch trong ngày. Tại phút 30 ghi số đã thấy, số chuyển và nếu dùng dự báo thì có bốn trọng số cùng bảy mức phạt theo thứ tự tăng dần |
| actions | Từng dòng [phút bắt đầu, mã người, mã hồ sơ]. Lần xuất hiện thứ hai là lượt sửa. Thời lượng suy ra từ bản ghi gốc |
| queue, rework | Mã còn tồn và mã đã lộ cần sửa, hai tập có thể giao nhau |
| hourly | [phút, đã tới, chưa đóng, đang xếp hàng, đã xong muộn, đúng hạn, p95 chờ]. Tính sau sự kiện cùng phút. Chưa đóng gồm cả đang làm và đợi trả lại |

Hậu tố min chỉ phút, pct chỉ phần trăm. long_wait_count đếm số chờ trên 120 phút, excess_wait_min cộng phần chờ vượt 120. long_jobs chỉ hồ sơ có thời lượng gốc trên 30 phút. paid_min là tổng thời lượng ca. utilization_pct là tỷ lệ phút thực xử lý trên tổng ca. on_time_per_100h tính số đúng hạn trên 100 giờ công danh nghĩa. repeat_required chỉ tính khi đã quan sát kết quả lần đầu.

[Bộ kiểm phút](check.py) dựng lại đầu vào, tự kiểm bảy mức phạt bằng tổng đoạn cuối lớn nhất của chuỗi tải trừ công suất. Công thức này suy ra bằng khai triển truy hồi tồn và cho phép đoạn rỗng. Bộ kiểm đi qua 601 mốc, đọc hành động theo thứ tự, kiểm cả người đủ điều kiện bị bỏ qua, tự cộng một phút chờ cho mỗi hồ sơ đang đợi, tính lại toàn bộ số đo và dấu vân tay. Bộ kiểm không gọi API chạy, bộ giải hay hàm chấm điểm. [Chương trình bằng chứng](evidence.py) còn đối chiếu mọi hành động của bốn đối chứng gốc với bộ mô phỏng v1.1.0 và lưu sổ từng phút cho 3401 ở cả hai tình huống. Muốn xuất sổ cho phương pháp khác, gọi `check.replay(name, data, repeat, decision, metrics, ledger=rows)` với danh sách trống và đầu vào của cùng ngày.

## 4. Thử nghiệm và nguồn

- [Bài tập báo động nhầm](EXERCISE.md), [kết quả](RESULTS.md), [dữ liệu từng ngày](days.csv), [tổng hợp](summary.json) và [thời gian đo](measurement.json).
- B, bối cảnh nghiệp vụ. [Nhân Dân, 05/05/2025](https://nhandan.vn/giai-ngan-online-cua-vietinbank-dat-giai-thuong-sao-khue-nam-2025-post877382.html), đoạn đầu sau ảnh và đoạn về các bước trên ứng dụng, mô tả giải ngân trực tuyến và nhận kết quả. Không có bằng chứng về lịch thẩm định hoặc nhân sự.
- C, dự báo. [Winter Simulation Conference 2012, On the Modeling and Forecasting of Call Center Arrivals](https://business.gwu.edu/sites/g/files/zaxdzs5326/files/downloads/wsc12arrivals.pdf#page=2), trang PDF 2, phần nhiều kỹ năng, thay đổi lịch trong ngày và dự báo có điều kiện. Ngữ cảnh tổng đài có thể có bỏ hàng.
- C, bất định. [Optimization Online, Distributionally robust workforce scheduling in call centers with uncertain arrival rates, 05/2011](https://optimization-online.org/wp-content/uploads/2011/05/3039.pdf#page=1), tóm tắt trang 1 về rủi ro sai dự báo và giới hạn đổi ca. Hàm phạt và tập kịch bản ở đây do nghiên cứu tự đặt.
- C, ý tưởng bảo vệ thời gian chờ. [University of Illinois Chicago, CPU Scheduling](https://www.cs.uic.edu/~jbell/CourseNotes/OperatingSystems/6_CPU_Scheduling.html), mục 6.3.3 về ưu tiên theo thời gian đợi. Chuyển ý tưởng sang hồ sơ là giả định D. Cơ chế bảo vệ một ngưỡng khác ưu tiên tăng dần.

Truy cập các vị trí nêu trên ngày 27/12/2026. Chỉ tham khảo phương pháp và bối cảnh, không lấy dữ liệu hoặc phần mềm bên ngoài.

## 5. Giới hạn vận hành

Cần biết khả năng báo trước, thời gian nghỉ, vắng mặt, độ tin cậy của thời lượng dự kiến, tồn chuyển ngày, lịch sử theo kỹ năng và giá của việc chuyển ca. Nếu thiếu số đếm đầu ngày, không nên mặc nhiên xem là không có hồ sơ. Dừng điều động tự động và chuyển trưởng ca quyết định. Trước thử nghiệm, chốt trần chờ, mức tổn hại cho việc dài, quy tắc quay lại lịch hiện có và quyền từ chối đổi ca. Chưa có kiểm chứng thực địa.
