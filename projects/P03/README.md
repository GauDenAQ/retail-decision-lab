# P03 • Khi nào nên trả thêm lãi để giữ tiền gửi đáo hạn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy `.\.venv\Scripts\python.exe lab.py run P03 --profile small --seed 42` tại thư mục gốc.

**[Bài tự chấm · Định giá tái tục](../../training/labs/p03/README.md)**

## Kiến thức cần biết

Nhóm quản trị nguồn vốn chọn chính sách trước khi sổ đáo hạn trong 30 ngày tới. Mỗi nhóm có thể giữ nguyên hoặc nhận một đề xuất về kỳ hạn và số điểm cơ bản cộng thêm. Một điểm cơ bản bằng 0,01 điểm phần trăm mỗi năm. Tối đa hóa giá trị nguồn vốn tăng thêm sau chi phí, đơn vị nghìn đồng trong toàn kỳ hạn của từng đề xuất. Quỹ cam kết và lượng gốc có thể nhận theo kỳ hạn là giới hạn cứng. So sánh với ưu đãi đồng loạt trong phạm vi quỹ, ưu tiên nhóm số dư lớn và ưu tiên giá trị biên trên quỹ.

Ví dụ một sổ 100 triệu đồng, kỳ hạn 90 ngày, ACT/365 cố định. Nếu tăng 10 điểm cơ bản và xác suất tái tục tăng từ 50% lên 60%, sản phẩm giữ thêm 10 triệu đồng theo kỳ vọng. Trong đó 2 triệu là tiền dịch chuyển nội bộ, ngân hàng chỉ giữ thêm 8 triệu. Biên giá trị vốn 200 điểm cơ bản cho lợi ích 8.000 × 0,02 × 90 / 365 ≈ 39,45 nghìn đồng. Ưu đãi phải trả cho cả 60% dự kiến tái tục, tốn 100.000 × 0,60 × 0,001 × 90 / 365 ≈ 14,79 nghìn đồng. Giá trị ròng xấp xỉ 24,66 nghìn đồng, cần giữ quỹ 24,66 nghìn nếu mọi người đều nhận. Hai giá trị trùng nhau chỉ do ví dụ này. Nếu khách chắc chắn tự tái tục, khoản trả thêm chỉ làm tăng chi phí.

## Đề bài giao cho kỹ sư

Với khách i có số dư A, xác suất tái tục khi giữ nguyên p₀ và khi ưu đãi p₁, gọi Δ = A(p₁ − p₀). Khoản tiền thay thế nội bộ I không quá số dư tài khoản khác và không quá phần tăng thêm dương. Cho biên giá trị vốn s, mức ưu đãi b đều theo điểm cơ bản năm, số ngày thực D và quy ước Y ngày/năm.

* Giá trị v = ((Δ − I)s − A p₁ b)D / (10.000Y). Chi phí cam kết r = A b D / (10.000Y). Giá trị bỏ qua phần gốc đã ở lại khi không can thiệp. s là biên sau lãi suất gốc trên vốn tăng thêm.
* Cộng từng khách theo nhóm g, kỳ hạn t, bậc b được V, R, A. Chọn x[g,t,b] nhị phân, tối đa hóa Σ Vx. Mỗi nhóm có tổng x ≤ 1, Σ Rx ≤ B, tổng Ax theo kỳ hạn không quá nhu cầu tối đa đã chốt. Nếu không chọn thì giữ nguyên, lợi ích tăng thêm bằng 0.
* Tách riêng quỹ chi trả, tiền giữ thêm ở sản phẩm, tiền thay thế nội bộ và tiền ròng mới cho ngân hàng. Nộp các bộ ba nhóm, số tháng, điểm cơ bản cùng tổng dự báo. Đối chiếu với vét cạn và xác minh độc lập mọi ràng buộc. Dữ liệu hợp lệ luôn có thể chọn giữ nguyên. Không áp dụng ngưỡng pháp lý thật.

## Bài giải tham khảo

[Cách tính và dữ liệu](funding.py) • [Bộ giải](model.py) • [Kiểm tra tệp quyết định](audit.py) • [Ví dụ và kiểm thử](test_p03.py)


Phân tối đa 12 nhóm theo ba phân khúc, hai mức hoạt động và hai nửa tháng đáo hạn. Chỉ xét hồ sơ có tiền gửi, đồng ý nhận thông tin và chưa đủ hai lượt liên hệ. Ngày đáo hạn theo lịch tổng hợp của bảng tiền gửi. Lịch trả lãi cộng số tháng rồi điều chỉnh ngày về cuối tháng đích khi cần. Ví dụ từ 31/01/2024 đến 29/02/2024 là 29 ngày. ACT/365 cố định dùng mẫu 365 kể cả khi có ngày nhuận, ACT/360 đổi mẫu thành 360. Cả hai đều dùng lãi đơn.

* Mặc định kỳ hạn 3, 6, 12 tháng với biên vốn 165, 190, 215 điểm cơ bản năm. Hạn mức cam kết gốc tương ứng 42%, 60%, 40% tổng gốc đủ điều kiện. Cộng thêm 10, 20 hoặc 30 điểm cơ bản mỗi năm. Quỹ tổng 5 điểm cơ bản nhân số dư đủ điều kiện là hạn mức chi cả chương trình, không phải một mức lãi suất năm nữa.
* Xác suất sau tác động bằng p₀ + (1 − p₀)(1 − exp(−bλ)). Hệ số λ phụ thuộc độ quen thuộc kênh số, kỳ hạn, mức nhạy và cú sốc thị trường. Người có hoạt động trên 0,82 được mô phỏng là tự tái tục chắc chắn. Tỷ lệ dịch chuyển bằng 21% phần tăng, giới hạn bởi số dư có sẵn. Đây là giả định huấn luyện. Bộ chấm riêng làm lệch p₀ và λ theo nhu cầu, độ nhạy ẩn, giữ nguyên quy tắc ngày và ngân sách.
* Đối chứng đồng loạt áp một mức 10 điểm cơ bản ở 6 tháng, duyệt theo mã nhóm đến khi hết giới hạn. Đối chứng số dư xét nhóm lớn trước, rồi lấy phương án có giá trị cao nhất còn khả thi. Đối chứng biên xét tỷ lệ V/R, hòa thì lấy V cao hơn, sau đó mã nhóm. Mọi chính sách có quyền giữ nguyên thay vì chấp nhận V ≤ 0.
* Bộ giải loại lựa chọn vượt giới hạn ngay cả khi đứng riêng rồi tối ưu đồng thời phần còn lại bằng HiGHS. Không làm tròn giá trị thành số nguyên. Kiểm lại giới hạn bằng số tiền ban đầu sau tối ưu. Hòa điểm dùng thứ tự cột ổn định của bộ giải. Hết thời gian chưa có nghiệm thì dùng đối chứng biên và ghi rõ trạng thái. Nếu có G nhóm, T kỳ, L bậc, vét cạn có (1 + TL)^G chính sách. Tính trước các hệ số mất O(nTL), sau đó bài nguyên chỉ có tối đa GTL biến nhưng vẫn có thể tốn thời gian hàm mũ.
* Adapter `candidates` tạo một phương án trên mỗi hồ sơ thuộc nhóm đã được chọn. Dùng 30 ngày đầu kể từ lúc tái tục, hoặc toàn bộ kỳ nếu ngắn hơn, chia tuyến tính theo ngày. Trường `cost` là lãi cộng thêm kỳ vọng đã trừ một lần trong `value`. Chưa trừ phí tiếp cận. Kế hoạch độc lập vẫn kiểm quỹ trên toàn kỳ với giả định mọi người nhận. Không cộng tiền của hai báo cáo.

### Khi tối ưu làm kết quả tệ hơn

[Thí nghiệm phát triển](experiment.py) có [30 phép đo](study.csv) cho 1.000 hồ sơ trên ba seed 17, 42, 59. Tái tạo bằng `$env:PYTHONPATH="src"`, sau đó chạy `.\.venv\Scripts\python.exe -m projects.P03.experiment`. Ba phép bỏ thành phần chỉ thay cách dự báo. Quỹ, giới hạn và quy tắc chấm vẫn giữ nguyên, nên bảng ghi giá trị đã định giá lại. Các ca thay đổi thị trường chịu cùng kịch bản giữa các chính sách.

| Kịch bản ở seed 17 | Dự báo | Chấm ẩn | Đồng loạt khi chấm ẩn |
|---|---:|---:|---:|
| Quỹ 2,5 điểm | 4.974,91 | 3.498,46 | 2.787,11 |
| Quỹ 5 điểm | 8.178,81 | 5.082,34 | 2.787,11 |
| Quỹ 10 điểm | 12.678,30 | 8.359,92 | 2.787,11 |
| Biên vốn kỳ giữa 65 điểm | 159,75 | −371,23 | 0,00 |

Ở biên vốn thấp, điểm dự báo dương vẫn có thể gây lỗ. Bỏ chi phí cho người vốn đã tái tục đôi khi thay đổi phương án và cải thiện điểm ẩn dù giảm dự báo đã định giá lại. Bỏ dịch chuyển không làm thay đổi quyết định trên ba seed này. Khi kiểm thử, cần phân biệt một lựa chọn giữ nguyên hợp lệ với lỗi thiếu đầu ra. Các ca cố tình lặp nhóm và thay đổi tiền được dùng để kiểm bộ kiểm định.

## Thí nghiệm tự làm

* Thử `--set curve_bp=-80`, `--set sensitivity=0` và `--set budget_bp=0` riêng trên lệnh chạy ở đầu bài. Giải thích tiền giữ ròng, quỹ đặt trước và chi phí kỳ vọng trong từng ca. Tìm lỗi nếu lập trình viên dùng 10% thay cho 10 điểm cơ bản.
* Thử tăng số nhóm theo kỳ đáo hạn, đo riêng chi phí lập bảng và thời gian giải. Kiểm tra tại sao giá trị tối ưu dự báo không được giảm khi chỉ nới quỹ. Trình bày cách bảo vệ quyết định trước khi nhóm quản trị vốn yêu cầu tăng tỷ lệ tái tục bằng mọi giá.
* Chạy `.\.venv\Scripts\python.exe -m pytest projects/P03 -q`. Chấm 25 điểm lịch và đơn vị, 25 điểm sổ tiền, 30 điểm đối chiếu vét cạn và 20 điểm phân tích độ nhạy. Vượt ngân sách, tính trùng tiền nội bộ hoặc coi p₀ bằng 0 cho mọi khách đều chưa đạt.

## Thực tế triển khai

Phải kiểm chứng lãi suất gốc và điều kiện áp dụng theo thời điểm, dữ liệu tái tục một phần, rút trước hạn, đường cong giá chuyển vốn theo kỳ, tiền dịch chuyển giữa tài khoản và lịch sử liên hệ. Cần nhóm đối chứng cùng điều kiện đủ, đo số dư cả ngân hàng qua đủ kỳ. Rủi ro lớn là chi thêm cho khách vốn đã ở lại. Dừng nếu không truy được nguồn tiền, có sai lệch tính lãi hoặc vượt quỹ. Duy trì biểu đang áp dụng cho đến khi bộ phận được ủy quyền phê duyệt thử nghiệm.
