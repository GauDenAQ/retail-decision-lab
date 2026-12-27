# RDL-21 · Nên chừa bao nhiêu vốn khi mức sử dụng có thể tăng?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chưa đủ căn cứ thay đệm cố định 5%.** Trên 30 danh mục phát triển, cách chọn đệm động tăng điểm bình quân 66,02 nghìn đồng ở kịch bản gốc nhưng khoảng t 95% chứa 0. Khi mức sử dụng tăng 10%, điểm giảm 151,74 nghìn đồng và số danh mục vượt trần tổng tăng từ 10 lên 15. Đây là bài tập tối ưu danh mục, không dùng để tư vấn hay quyết định tín dụng.

[Đường đánh đổi và ca thua](RESULTS.md) · [Quy ước trước thực nghiệm](PROTOCOL.md) · [Cận và phản ví dụ](MATH.md) · [Bàn giao](HANDOFF.md)

## Chạy từ gốc kho

Dùng môi trường của dự án. Các lệnh bên dưới chạy ngoại tuyến. Hai lệnh cuối tính lại kết quả ra màn hình, giữ nguyên bằng chứng đã lưu.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTEST_ADDOPTS = "-p no:cacheprovider"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m pytest studies/capital -q
.\.venv\Scripts\python.exe -c "import lab, json; from studies.capital.api import run, audit; r=run(3301,'base'); print(r['disclaimer'],r['methods']['candidate'],audit(json.loads(json.dumps(r,allow_nan=False))))"
.\.venv\Scripts\python.exe -m studies.capital.experiment
.\.venv\Scripts\python.exe -m studies.capital.checks.approximation
```

## Kiến thức cần biết

Cuối tháng, hội đồng giả lập chốt một lần cho 12 tháng. Chọn tối đa một hành động mỗi hồ sơ đủ điều kiện, gồm tăng thấp, tăng cao, chuyển xem xét hoặc giữ nguyên. Chuyển xem xét chỉ mua thông tin và không ngầm cấp thêm vốn. Giữ nguyên tất cả luôn khả thi. Tình huống này kế thừa [P04](../../projects/P04/README.md), [kiểm toán P04](../../research/p04_audit/README.md) và [thử đệm cố định](../../research/p04_buffer/README.md) của v1.1.0. Mọi thông số là giả định D.

Dữ liệu từ [bộ sinh gốc](../../src/retail_lab/world.py) với 3.000 hồ sơ mỗi seed. Vùng hư cấu dùng để chặn tập trung. Phân khúc không quyết định điều kiện đủ. [P04.generate](../../projects/P04/model.py) yêu cầu hạn mức cũ dương, thu nhập trừ chi tiêu ít nhất 2.200 nghìn đồng và xác suất vỡ nợ dự báo (PD) không quá 6,6%. Mức tăng 20% hoặc 55% làm tròn xuống bội 100 nghìn đồng, tối đa bằng số nhỏ hơn giữa phần còn lại tới 2,6 lần thu nhập và 1,5 lần thu nhập dư. Chỉ đo phần tăng thêm.

Với mức tăng Δ, xác suất dùng u và tỷ lệ rút khi dùng q, đặt D = u q Δ. Dư nợ quy ước khi vỡ nợ EAD = 0,31Δ + 0,69D. Vốn K = 0,12 EAD. Tổn thất kỳ vọng EL = PD × LGD × EAD, với LGD là tỷ lệ tổn thất khi vỡ nợ. Thu ròng G cho một khoản tăng bằng 0,083D − 0,10K − 9 − EL. Giá trị xem xét bằng giá trị thông tin trừ 12. Mọi khoản tiền tính bằng nghìn đồng.

### Đề bài giao cho kỹ sư

Cho bảng đề xuất tại thời điểm chốt. Giới hạn cứng là tổng vốn C = 165.000, mỗi vùng R = 51.150, tổng EL = 15.000 và 60 lượt xem xét. Cấm chọn trùng người hoặc chọn ngoài bảng. Nộp danh sách chỉ số đề xuất tăng dần, bắt đầu từ 0. Bỏ qua chỉ số có nghĩa là không lấy đề xuất ấy. Một hồ sơ không có chỉ số được chọn thì giữ nguyên.

Dùng cùng một danh mục cho cả hai kịch bản. Khi chấm `base`, dùng nguyên P04. Khi chấm `shift`, thay xác suất dùng bằng min(1, u × nhu cầu ẩn × 1,10). Tăng 10% là nhân hệ số, không cộng 10 điểm phần trăm. Các yếu tố ẩn còn lại không đổi giữa hai lần chấm. Vốn, thu và EL sau biến động là kỳ vọng có điều kiện trong mô phỏng, không phải tiền đã thu hay sự kiện vỡ nợ đã quan sát.

Gọi H là phần trần tổng chưa phân bổ theo dự báo, kể cả phần lẻ. Với vốn sau biến động theo vùng y và [a]₊ = max(0,a), đặt

**E(y) = max([Σ yᵣ − C]₊, Σ [yᵣ − R]₊). Điểm S = G − 0,02H − E(y).**

Một đơn vị bù vốn tại vùng thiếu cũng bù được một đơn vị thiếu toàn danh mục. Vì vậy dùng số lớn hơn, tránh phạt trùng. Hai hệ số 0,02 và 1 là lựa chọn để thử chi phí sẵn sàng và mức ưu tiên an toàn. Phí giữ chỗ tính trên vốn chưa dùng lúc chốt, khác chi phí vốn chủ sở hữu tính trên K sau biến động. Chênh lệch thu do bỏ cơ hội đã phản ánh trong G. Không trừ lại EL hay chênh lệch thu. Vượt EL sau biến động được báo riêng.

### Bài giải tham khảo

| Khóa | Quyết định trước chấm |
|---|---|
| `baseline` | Gọi trực tiếp P04.solve v1.1.0 với toàn bộ trần. Đây là bộ giải danh mục gốc. |
| `reference` | Cùng bộ giải, siết còn 95% trần tổng và từng vùng. Vẫn chấm theo trần gốc. |
| `tier` | P04.baseline dùng bảng bậc theo PD. Giữ để tránh nhầm hai nghĩa của từ baseline. |
| `candidate` | Giải chương trình tuyến tính theo kịch bản, sửa nghiệm, so lại với các đối chứng theo mục tiêu dự báo. Dự phòng là phần còn lại do quyết định sinh ra. |

[Thuật toán](policy.py) lập một danh mục dùng chung cho năm trạng thái nhu cầu, cho phép từng trạng thái có mức thiếu vốn riêng. [Chứng minh và ví dụ](MATH.md) giải thích phép gần đúng, xử lý hòa, thời hạn và chi phí tính toán. [API](api.py) chỉ truyền bảng và trần vào `plan(data)`. Bộ giải không nhận seed, nhãn chấm hoặc nhiễu ẩn. Việc nhân hệ số diễn ra sau khi chốt. Đệm động ở đây thay đổi giữa các danh mục, không điều chỉnh sau khi biết nhu cầu.

[Kiểm tra riêng](verify.py) dùng hai hàm khôi phục luồng ngẫu nhiên của [kiểm toán cũ](../../research/p04_audit/audit.py), tự lập bảng đủ điều kiện, tính dòng tiền, giới hạn, điểm và cận từ chỉ số đã lưu. `audit(record)` trả `[]` nếu khớp. [Kiểm thử sửa sai](test_api.py) còn tính lại checksum sau khi sửa nghiệm và điểm. Bộ kiểm không nhận diện được nguồn gốc thuật toán chỉ từ một nghiệm hợp lệ, không chứng minh đã chạy đúng mã nếu thay cả bản ghi và tham chiếu.

### Đọc bản ghi

- `input_hash` băm SHA-256 các cột vùng, phân khúc, thu nhập, chi tiêu, hạn mức cũ, hoạt động và rủi ro theo thứ tự id dưới dạng float64 little-endian, kèm phiên bản quy ước. Chúng xác định bảng P04 với cấu hình cố định. `checksum` băm phần còn lại của bản ghi, không phải chữ ký xác thực. `decisions` chứa chỉ số vào danh sách `offers` của P04, không chứa hồ sơ thô.
- Tiền có hậu tố `_k` tính bằng nghìn đồng. `score` cũng dùng đơn vị này cho kỳ 12 tháng. `plan_capital_k`, `plan_region_max_k`, `plan_el_k`, `plan_net_k` là dự toán. `plan_score_k` chấm mọi nghiệm theo cùng mục tiêu kịch bản để so trước biến động. `certificate.plan_bound_k` chỉ chặn trên mục tiêu này. `prices` có 7 hệ số cứng và 5 hệ số cho mỗi trạng thái.
- `headroom_k`, `reserve_pct`, `fee_k` lần lượt là vốn để trống, tỷ lệ % và phí. `net_k` là G, `net_delta_k` là G trừ G của P04 gốc cùng lượt. `capital_k`, `el_k` là vốn và EL sau biến động. `excess_k`, `region_excess_k`, `el_excess_k` là phần vượt tổng, tổng phần vượt vùng và vượt EL. `shortfall_k` là E, `penalty_k` là tiền phạt.
- `reviews_count`, `increases_count` đếm lượt xem xét và tăng. `over_count` là cờ vượt tổng 0/1, `regions_over_count` đếm vùng vượt. `violations` chỉ đếm lỗi cứng lúc lập kế hoạch. `status` là trạng thái bộ giải. Lỗi đầu vào hoặc nghiệm không khả thi phải dừng chấm. Dung sai số tiền khi đối chiếu là 1e−7 tuyệt đối hoặc 1e−11 tương đối.

## Thực hành và bảo vệ

1. **Tìm lỗi, 30 điểm.** Đổi một chỉ số thành đề xuất của cùng người, tính lại checksum và chứng minh kiểm tra từ chối. Tạo ca chỉ vượt vùng sau biến động. Đạt khi kiểm đúng cả hai và không cộng trùng vào vi phạm kế hoạch. Chạy `python -m pytest studies/capital/test_api.py -q`.
2. **Mô hình, 40 điểm.** Trên bài tự tạo hai vùng, cho nhiễu riêng cùng chiều trong một vùng. Liệt kê mọi trạng thái, tính lại phương sai có hiệp phương sai và so với cận độc lập. Giải thích cận nào còn đúng. Chạy `python -m pytest studies/capital/checks -q` để giữ các chuẩn cũ.
3. **Quy mô, 30 điểm.** Dùng ba cỡ của [thực nghiệm](experiment.py), so lưới 3, 5, 9 điểm trên cùng dữ liệu. Báo số biến, số quyết định đổi, thời gian và cận. Nộp cả một trường hợp lưới thô thua. Không chấp nhận nghiệm vi phạm hoặc đưa dữ liệu chấm vào bộ chọn dù tổng điểm cao.

Khi bảo vệ, giải thích vì sao có thể thắng nhiều lượt nhưng thua trung bình, vì sao siết vốn thay đổi thu trước phạt, vì sao cận LP nhỏ không chứng minh an toàn và vì sao không được cộng EL lần thứ hai. Dùng [ca 3317](RESULTS.md), [phản ví dụ](MATH.md) và mã kiểm thử để đối chiếu.

## Nguồn và giới hạn

Tra cứu công khai ngày 27/12/2026. Không nhập dữ liệu hoặc mã từ các tài liệu bên ngoài.

- **C, bối cảnh quốc tế.** [Managing Credit Lines and Prices for Bank One Credit Cards, Interfaces 33(5), 2003](https://ideas.repec.org/a/inm/orinte/v33y2003i5p4-21.html), mục Abstract, đoạn 1–2. Chỉ đọc tóm tắt về sự đánh đổi giữa sử dụng, thu và rủi ro khi thay hạn mức. Công trình dùng mô hình Markov khác bài này.
- **C, phương pháp.** [NEOS Guide, Stochastic Programming](https://neos-guide.org/guide/types/stochastic/), các mục Formulating a Stochastic Linear Program, Deterministic Equivalent và Comparisons with Other Formulations. Áp dụng nguyên tắc quyết định chung trước khi biết trạng thái và biến bù riêng cho từng trạng thái. Nguồn không cung cấp phân phối hay giá phạt cho P04.
- **Kỹ thuật.** [SciPy 1.15.3, linprog highs-ds](https://docs.scipy.org/doc/scipy-1.15.3/reference/optimize.linprog-highs-ds.html), Returns → ineqlin.marginals, Options → time_limit và Notes về quy ước dấu. Hệ số đối ngẫu được kiểm lại bằng bất đẳng thức riêng.
- **D, toàn bộ tham số và kết quả.** Không suy ra ngưỡng pháp lý, hiệu chỉnh xác suất, tính công bằng hay quy trình tại tổ chức thật. Nếu nghiên cứu tiếp, cần dữ liệu đủ kỳ, quyền sử dụng hợp lệ, kiểm định lệch chọn mẫu, tương quan, chi phí vốn, khả năng chi trả và giám sát con người. Khi dữ liệu lỗi, giữ nguyên và chuyển rà soát thủ công. Không tự động cấp hạn mức.

## Kiểm lại bằng chứng

Chạy `python -m studies.capital.checks.reproduce` trong môi trường trên để so JSON trên cùng phiên bản thư viện và nền tảng. Lệnh không ghi đè bằng chứng. Nó đối chiếu từng trường ngoài bảng hiệu năng, kiểm riêng kích thước bản ghi lớn nhất và so đủ các cận bổ sung. Sai khác làm lệnh trả mã lỗi. Tốc độ và bộ nhớ có thể dao động. Khác nền tảng hoặc thư viện có thể làm thay đổi số thực, cách phá hòa và mã băm nên đối chiếu riêng nhật ký trước khi kết luận.
