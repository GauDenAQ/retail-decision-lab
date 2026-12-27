# Chọn lịch có bảo vệ điểm so với bản gốc

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Giao thức đã chọn](PROTOCOL.md) · [Thuật toán và chứng minh](ALGORITHM.md) · [Dữ liệu đo](development_isolated.json) · [Bộ lập lịch](solver.py) · [Kiểm độc lập](review.py) · [Kiểm thử](test_portfolio.py)

**Khuyến nghị cho bản thử nghiệm.** Nếu cần thử thuật toán mới và có điều kiện giữ điểm tối thiểu bằng v0, dùng `guard` với `strict=True`. Chỉ dùng `compare` khi cần đối chiếu cả hai lịch hoặc ưu tiên v0 trong mọi trường hợp hòa. Giữ v0 ở sản phẩm hiện hành. Bằng chứng phát triển chưa đủ lý do thay mặc định trên các đợt lớn.

Bộ điều phối chạy v1 trước. Khi chứng minh được tối ưu thì có thể bỏ qua v0. Nếu chưa chứng minh được, thử cách giải nguyên phù hợp với bài chỉ có kênh số và kiểm lại bằng thuật toán độc lập. Nếu vẫn chưa đủ, bắt buộc chạy v0 và giữ lịch tốt hơn. Lấy giá tốt nhất đã kiểm để làm cận chuẩn, không nhất thiết của lịch thắng. Mọi bảo đảm ở đây chỉ áp dụng cho **điểm dự báo của cùng một đề**, với v0 chạy được và hợp lệ hoặc có chứng cứ tối ưu độc lập. Kết quả sau thực hiện, độ xáo trộn khi hai lịch hòa điểm và độ trễ tối đa nằm ngoài bảo đảm đó.

## Đo trên đề sinh từ luồng đề xuất của dự án

Dùng riêng 7201–7205 tại từng quy mô. Mỗi hạt có một đề ban đầu và một đề kết hợp giảm quỹ còn 80%, vắng một người, chặn 6% số khách. Lịch gốc trước biến động luôn do v0 tạo. Bốn phương pháp nhận cùng đầu vào. Đơn vị điểm là đồng dự báo trong 30 ngày.

| Khách / nhân viên | Guard thắng / hòa / thua v0 | Có chứng minh tối ưu | Cần gọi v0 | Guard chậm hơn v0 |
|---|---:|---:|---:|---:|
| 80 / 4 | 0 / 10 / 0 | 10/10 | 0/10 | 0/10 |
| 1.000 / 8 | 1 / 9 / 0 | 8/10 | 2/10 | 4/10 |
| 10.000 / 80 | 2 / 8 / 0 | 6/10 | 4/10 | 5/10 |

Hai chế độ cùng điểm cả 30 đề. Guard hơn v0 2 đồng trên đề 1.000 khách sau thay đổi ở hạt 7205 và 1, 2 đồng trên hai đề 10.000 khách ban đầu ở hạt 7204, 7205. Mức tăng rất nhỏ. Trên nhóm đề này v1 riêng cũng đạt cùng điểm với guard. Sáu lần gọi v0 cung cấp đối chứng khi chưa chứng minh được tối ưu. Không có lần nào dùng bộ giải chuyên biệt kênh số. Cả 30 lịch guard mang nhãn chuẩn `FEASIBLE`, trong đó 24 có thêm chứng minh tối ưu ngoài hợp đồng.

### Thời gian thực đo

| Khách | v0 | v1 | Guard | Compare | Trung vị v0/guard | Kiểm ngoài guard |
|---|---:|---:|---:|---:|---:|---:|
| 80 | 0,0468 | 0,0092 | 0,0134 | 0,0598 | 4,00× | 0,0046 |
| 1.000 | 0,1916 | 0,0688 | 0,1306 | 0,3769 | 1,10× | 0,0585 |
| 10.000 | 2,0048 | 0,7548 | 2,9039 | 4,5469 | 0,99× | 0,9059 |

Thời gian tính bằng giây, lấy trung vị trên mười đề mỗi dòng. Tỷ số tính cho từng cặp trước khi lấy trung vị. Không chia hai trung vị. Ở 10.000 khách, guard nhanh hơn trên 5 đề và chậm hơn trên 5 đề, với tỷ số trung vị gần 1. Mỗi phương pháp đo một lượt sau khi làm nóng và xoay thứ tự gọi. Guard và compare gồm cả kiểm chứng nội bộ, còn v0 và v1 chỉ đo bước lập lịch. Cột cuối đo lại bên ngoài, gồm cả đối soát nguồn và sổ. Không cộng cột này vào thời gian lập lịch.

Chi phí của việc kiểm và giải lại lớn nhất khi cả v1 lẫn bằng chứng chưa khép được khoảng cách. Trên đề 10.000 khách sau biến động, hạt 7205, cùng điểm 14.329.769, v0 mất 2,2847 giây, guard mất 5,9855 giây. Tổng trên 30 đề, guard khoảng 33,45 giây, v0 khoảng 24,66 giây, v1 khoảng 10,71 giây, compare khoảng 50,08 giây. Không suy diễn tốc độ từ năm hạt phát triển thành cam kết thời gian đáp ứng.

## 21 đề đối nghịch có tối ưu biết trước

[Các đề dựng tay và biến thể sinh có hạt](cases.py) chủ động nhắm vào điểm yếu của việc lọc theo giá và giới hạn số khách mở. Không gộp các đề này vào phân bố vận hành hoặc suy tần suất khó trong thực tế.

| Cách giải | Khớp tối ưu thật | Thắng / hòa / thua v0 | Trung vị giây |
|---|---:|---:|---:|
| v0 | 4/21 | 0 / 21 / 0 | 0,0286 |
| v1 | 7/21 | 4 / 16 / 1 | 0,0580 |
| Guard | 19/21 | 15 / 6 / 0 | 0,1295 |
| Compare | 19/21 | 15 / 6 / 0 | 0,1325 |

Guard chậm hơn v0 trong 17/21 đề. Có 12 lần dùng bộ giải chuyên biệt, 18 chứng minh tối ưu và ba lần phải gọi v0. Một lịch đúng tối ưu nhưng chưa chứng minh được bằng cận đang có, ở ca hai cuộc gọi 12 phút và chỉ một nhân viên có 18 phút. Chỉ một cuộc thực hiện được, điểm 40, cận phân số 60. Hai ca khác cho kết quả dưới tối ưu, cả hai đều được đánh dấu `compared`.

**Quỹ 101, ca RDL-82.** Có 151 khách, mỗi khách có một tin nhắn. Mã 0 cần 52 và cho điểm 5.200.000. Mã 1–149 cần 51 và cho 5.100.000 trừ mã. Mã 150 cần 50 và cho 4.975.000. V1 giữ mã 0, quỹ còn 49. Hai lượt khả thi phải gồm mã 150 và một mã từ 1 đến 149. Guard chọn đúng 1 và 150 với tổng 10.074.999, khớp v0 và được kiểm lại bằng quy hoạch động độc lập. Tăng khoản giữ chỗ và quỹ theo cùng hệ số không làm đổi tập lịch khả thi. Vài biến thể cộng thêm một đồng vào đúng khoản giữ chỗ nhỏ nhất và vào quỹ để thử quỹ sau chia ước chung vẫn rất lớn.

**Phản ví dụ làm khó cả v0 và v1.** Gọi $k$ là hạn mức gửi tin. Mỗi người có một tin nhắn trong 801 khách. Các mã 0 đến $k-2$ dùng 34.000.001, các mã còn lại đến 799 dùng 34.000.000. Điểm mỗi lượt này bằng 3.400.000 trừ mã. Mã 800 dùng 33.000.002 và cho 3.290.000 điểm. Quỹ đúng bằng $(k-1)\times34\,000\,000+33\,000\,002$.

Mọi lịch đủ $k$ lượt đều phải chọn mã 800, vì $k$ lượt thông thường vượt quỹ. Cùng mã 800, không thể chọn dù chỉ một lượt đắt thêm một đồng. Vì vậy lịch đủ $k$ lượt tốt nhất chọn thêm các mã $k-1$ đến $2k-3$. Lịch ngắn hơn có điểm tối đa bằng tổng $k-1$ điểm đầu, thấp hơn lịch này trong cả họ thử. Hiệu là $3\,290\,000-(k-1)^2>0$.

- Với $k=3$, cả v0 và v1 đạt 6.799.999. Bộ điều phối chọn các mã 2, 3 và 800, đạt 10.089.995 bằng quy hoạch động thưa.
- Với $k=48$, guard giữ 159.798.919, trong khi tối ưu là 163.086.710. Với $k=64$, guard giữ 214.198.047 thay vì 217.484.078. Tìm kiếm thưa vượt giới hạn. So với v0 vẫn bảo vệ được điểm, nhưng hai chiến lược cùng bỏ lỡ lượt cuối có chi phí thấp.

Những ca đồng tỷ số còn lại có hai khách dùng 99, những người khác dùng 100 và quỹ 198. Điểm bằng khoản giữ chỗ nên 198 là cận đạt được. Ca quỹ 0 chỉ đủ hạn mức cho 8 tin miễn phí trị giá 100 mỗi tin. Ca quỹ một tỷ mua riêng được từng đề xuất nhưng thiếu một đồng để mua cả hai, nên chọn lượt có điểm cao hơn.

## Lỗi đầu vào dùng chung và mốc đo lại

[Phản biện RDL-90](../../quality/portfolio_review/) đã giả lập một bộ giải thay đổi hạn mức cuộc gọi từ 2 xuống 0 trước khi báo lỗi. Đề gốc có một người 18 phút và hai cuộc 12 phút, điểm đúng là 40. Nếu bộ giải tiếp theo nhận đề đã bị sửa, nó có thể trả lịch trống 0 điểm và chứng minh đúng cho **nhầm đề**. Không thấy bộ giải gốc tự thay đổi dữ liệu trong các lượt đo, nhưng đường dự phòng lúc đó không đủ an toàn.

Bản sửa tạo bản sao sâu riêng cho v1, v0 và bộ giải chuyên biệt. Khi thành công phải qua cả so sánh cấu trúc và so sánh JSON chuẩn với ảnh chụp ban đầu. Khi có lỗi, bỏ bản sao. Đã thử thay đổi rồi báo `RuntimeError`, `TimeoutError`, thay đổi rồi trả kết quả, và thay 0 bằng `False`. Trường hợp v0 hỏng khi chưa chứng minh tối ưu trả `degraded` hoặc dừng theo `strict=True`.

- [Mốc trước sửa](development.json) được giữ nguyên cùng [nguồn đối chiếu trước sửa](pre_isolation.json). Đó là dữ liệu văn bản dùng kiểm dấu SHA-256 cũ, không nhập làm mã chạy.
- [Mốc đã cô lập đầu vào](development_isolated.json) dùng cho mọi số đo chính trong tài liệu này. Hai mốc dùng cùng 51 đề. Đã so tất cả trường từng đề sau khi bỏ thời gian, bao gồm điểm, dấu kiểm đầu vào và đầu ra, bằng chứng, cách lựa chọn. Các trường này trùng khớp ở cả 51 đề.
- Trên 30 đề sinh từ luồng của dự án, trước sửa thời gian tổng của guard khoảng 28,43 giây và v0 khoảng 26,19 giây. Sau sửa số liệu ghi trong bảng chính. Các lần đo có tải nền khác nhau, không thể quy mọi chênh lệch cho thao tác sao chép.

## Sử dụng

Dữ liệu đầu vào, điểm, cận giá và sáu trường kết quả giữ nguyên [hợp đồng điều phối](../../dispatch/CONTRACT.md). Chạy từ thư mục gốc. Môi trường đo là Windows, Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3.

```python
from dispatch.market import eligible, revise, change_set
from dispatch.optimizer import solve as reference
from dispatch.audit import audit
from research.portfolio_solver.solver import run
from research.portfolio_solver.review import verify

p, _ = eligible(7022, "smoke")
prior = reference(p)
audit(p, prior)
q = revise(p, prior["rows"], **change_set("combined", p["n"], 7022))

result, record = run(q, mode="guard", strict=True)
audit(q, result)

# Tái lập riêng v0 để đối chiếu nguồn gốc trong bước kiểm.
checked = verify(q, result, record, reference=reference(q))
assert checked["reference_checked"]
```

Khi chỉ cần đúng sáu trường, gọi `research.portfolio_solver.solve(q, strict=True)`. Khi cần ký nhận nội bộ, giữ cả `record` để còn kiểm được phương án đã xét, giá nào được giữ và chứng cứ bổ sung. Sổ có thể chứa nhiều lịch. Chỉ sử dụng dữ liệu giả lập của dự án.

| Chế độ | Khi nào gọi v0 | Khi điểm hòa |
|---|---|---|
| `guard` | Khi chưa chứng minh tối ưu hoặc v1 lỗi | Giữ v0 nếu đã gọi và hợp lệ |
| `compare` | Mọi đề | Giữ v0 nếu hợp lệ |

`strict=True` dừng nếu v0 không hợp lệ và không có chứng cứ tối ưu. Với mặc định `strict=False`, trường hợp đó chỉ trả lịch có nhãn `degraded`. Khi cả hai bộ giải lỗi và không giải được bằng phương pháp chuyên biệt, phương án khẩn cấp là lịch trống. Không dùng lịch suy giảm để tuyên bố bảo vệ điểm.

## Tái lập kết quả phát triển

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv/Scripts/python.exe -B -m pytest research/portfolio_solver -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m research.portfolio_solver.benchmark --replay
```

Tùy chọn `--replay` dựng lại dữ liệu, quyết định, dấu kiểm của từng lịch và sổ, cận và kết luận. Không yêu cầu thời gian lặp lại bằng nhau. Bỏ cờ để đo lại mà không ghi đè dữ liệu. Lần đầu dùng `--record` chỉ tạo tệp mới. Lệnh đo ghép cặp chạy một luồng, đọc mã và sinh đầu vào mới theo [giao thức](PROTOCOL.md). Không đọc bộ đánh giá đã khóa của dự án.
