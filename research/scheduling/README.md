# Lập lại lịch bằng giá tài nguyên và ghép hai nửa

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Quy tắc bài toán](../../dispatch/CONTRACT.md) · [Giao thức phát triển](PROTOCOL.md) · [Mô hình, thuật toán và chứng minh](ALGORITHM.md) · [Số liệu 30 cặp](development.json) · [Kiểm thử](test_scheduler.py)

**Kết luận kỹ thuật.** Bản thử nghiệm v1 có thời gian lập lịch thấp hơn v0 trên 28/30 đề phát triển. Điểm dự báo tốt hơn trên 6 đề, bằng trên 23 và kém trên 1. Một ca dựng tay bên ngoài bảng đo còn cho thấy v1 có thể bỏ lỡ gần nửa điểm tối ưu. Giữ nguyên bộ lập lịch gốc. Chỉ cân nhắc v1 khi có cơ chế kiểm chứng và phương án bổ trợ.

## Tái lập

Từ gốc dự án, dùng Python trong môi trường đã cài. Trong PowerShell, giới hạn các thư viện số về một luồng.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv/Scripts/python.exe -B -m pytest research/scheduling -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m research.scheduling.checks
.venv/Scripts/python.exe -B -m research.scheduling.benchmark --replay
```

Lệnh cuối đối chiếu dấu kiểm mã, tái tạo dữ liệu phát triển, giải lại và đối soát kết quả cùng chứng nhận từng đề. Thời gian được bỏ qua lúc so khớp. Để đo lại mà không thay tệp, bỏ cờ `--replay`. Lần ghi ban đầu dùng `--record`, chỉ tạo `development.json` nếu tệp chưa tồn tại. Đã chạy trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. 28 phép thử pytest và ba lệnh trên đều có mã thoát 0.

### Cách gọi

```python
from dispatch.audit import validate, audit
from dispatch.market import eligible, revise, change_set
from dispatch.optimizer import solve as original
from research.scheduling import solve
from research.scheduling import certificate, solver

p, _ = eligible(7021, "small")
old = original(p)
audit(p, old)
q = revise(p, old["rows"], **change_set("combined", p["n"], 7021))
validate(q)
x = solve(q)
audit(q, x)

# Nếu cần chứng cứ chia nhánh, thu cùng lúc với lần giải này.
trace = {}
y = solver.run(q, stats=trace)
assert x == y
tree = solver.witness(y, trace)
extra = certificate.verify(q, y, tree)
```

Đầu vào phải được kiểm trước khi lập lịch. `solve` và `run` trả cùng sáu trường. Các nhãn `lp`, `split`, `patterns`, `joint`, `fill`, `menu_mip` lần lượt chỉ lịch dựng từ trọng số LP, ghép hai nửa, mẫu nhân viên, bài nguyên chung, bổ sung cuối và gộp nhóm. Tiền tố `tree_` đánh dấu lịch lấy từ một nhánh, `v0_` là đường dự phòng. Phần sau `__staff_` và `_mip_` ghi trạng thái tìm phân công và tìm lịch chung khi có chạy. `done` chỉ cho biết bộ giải hoàn tất bài con. `extra["proved"]` là kết luận của phép kiểm phụ, nằm ngoài `status` chuẩn.

## Bằng chứng phát triển

Mỗi quy mô có năm hạt 7101–7105 và hai đề trên mỗi hạt. Cả hai cách nhận cùng đầu vào. Biến động kết hợp dùng lịch trước biến động của **v0**. Đo hai lần theo hai thứ tự sau khi làm nóng, lấy trung bình mỗi phương pháp cho từng đề rồi mới lấy trung vị. Cột tỷ số là trung vị của các tỷ số v0/v1 từng đề. Thời gian chỉ đo bước lập lịch, đơn vị giây. Đơn vị điểm là đồng dự báo trong kỳ 30 ngày. Chứng nhận phụ chạy sau khi chốt kết quả.

| Khách / nhân viên | v0 | v1 | Tỷ số | Thắng / hòa / thua điểm | V1 chậm hơn | Chứng minh phụ | Giây kiểm phụ |
|---|---:|---:|---:|---:|---:|---:|---:|
| 80 / 4 | 0,0637 | 0,0069 | 4,29× | 0 / 10 / 0 | 2 | 9/10 | 0,0015 |
| 1.000 / 8 | 0,5074 | 0,0715 | 5,18× | 1 / 8 / 1 | 0 | 8/10 | 0,0248 |
| 10.000 / 80 | 2,0960 | 0,7653 | 2,85× | 5 / 5 / 0 | 0 | 7/10 | 0,2643 |

Cả 30 cặp khớp cận chuẩn giữa hai phiên bản, tất cả đầu ra gắn `FEASIBLE`. Trung vị khoảng cách tới cận v0 và v1 lần lượt bằng 234 và 234, 52 và 52, 7,5 và 7 đồng. Cây chia nhánh hạ cận phụ trên 9 đề. Sau khi thêm kiểm bằng liệt kê có giới hạn, 24/30 lịch v1 có điểm được chứng minh tối ưu. Sáu đề còn mở gồm ba lần vượt số trạng thái, một lần vượt bề rộng, một lần vượt số lượt ghép và một lần bài nới lỏng vẫn cho phép điểm cao hơn. Không có lần nào phải chạy lại bằng đường dự phòng v0.

- **Thắng và thua trên cùng hạt.** Ở 1.000 khách, hạt 7101, đề đầu tăng từ 1.689.514 lên 1.689.866 đồng. Sau biến động, v1 đạt 1.426.465, thấp hơn v0 160 đồng. Cận phụ còn ở 1.430.371 và phép kiểm chạm giới hạn 400 khách tự do.
- **Điểm tốt hơn có chứng cứ.** Ở 10.000 khách, hạt 7101, đề đầu tăng từ 16.332.442 lên 16.332.543 đồng. Cận chuẩn 16.332.696, nhưng mọi lá trong cây có cận nhiều nhất 16.332.543 nên chứng nhận phụ khép khoảng cách.
- **Chạy chậm hơn.** Hai đề 80 khách ở hạt 7103 mất 0,3523 và 0,0379 giây cho v1 so với 0,1533 và 0,0080 giây cho v0. Chi phí chia nhánh và giải lại có thể lấn hết lợi ích ở quy mô nhỏ.

Mỗi đề được đối soát theo cả `dispatch.audit` và `market.source_check`. Kiểm sự lặp lại toàn bộ kết quả và cây chứng cứ giữa hai lượt. Sau khi ghi, đã tái lập riêng 30 cặp bằng `--replay`. Chỉ mô tả số đo của năm hạt phát triển, không quy 30 cặp thành 30 quan sát độc lập. Dữ liệu tổng hợp không chứng minh lợi ích kinh doanh sau thực hiện.

## Phép thử bỏ từng thành phần

[checks.py](checks.py) dùng hạt thăm dò riêng trước khi so sánh. Bảng sau là một lượt trên đề ban đầu 10.000 khách, hạt 7021. Cột LP đếm biến lựa chọn ở lần giải LP đầu của v1, chưa gồm biến phân công và các nhánh sau. Phép thử này không dùng để kết luận tốc độ trung bình.

| Phương án | Điểm | Giây | Cột LP |
|---|---:|---:|---:|
| v0 | 16.485.543 | 3,0344 | — |
| v1, giải LP đầy đủ ở bài chính và các nhánh | 16.485.919 | 3,7499 | 18.083 |
| v1, không chia nhánh đề xuất lớn | 16.479.398 | 0,4639 | 2.384 |
| v1, không ghép hai nửa | 16.485.918 | 1,3568 | 2.384 |
| v1, bỏ kiểm mẫu và tìm nguyên chung | 16.485.919 | 1,2651 | 2.384 |
| v1 mặc định | 16.485.919 | 1,2469 | 2.384 |

Cận chuẩn cùng bằng 16.486.030. Với v1 mặc định, cận sau chia nhánh là 16.485.921, rồi kiểm phụ cho 16.485.919. Trên hạt này, bỏ chia nhánh tiết kiệm thời gian nhưng mất 6.521 đồng. Ngược lại, ở 1.000 khách hạt 7025, bỏ kiểm mẫu và tìm nguyên chung cho cùng 1.621.359 điểm trong 0,1300 giây so với 0,2513 giây. Không có chứng cứ cho thấy mọi thành phần luôn cần thiết trên mọi đề.

## Phản ví dụ và giới hạn

**Cùng tỷ số làm mất cơ hội đổi.** Trong 510 khách chỉ có tin nhắn, quỹ 198, mọi đề xuất có điểm bằng khoản giữ chỗ 100, riêng mã 480 và 481 cùng bằng 99. Tất cả tổn thất sau giá có thể hòa. V0 chỉ mở 480 khách đầu trong lân cận, chọn một lượt được 100. V1 gộp thành hai nhóm, chọn hai lượt 99, chạm cận 198. Trường hợp này phụ thuộc cách phá hòa của thư viện.

**Lấp quỹ thừa.** Trong ca 151 khách chỉ có tin nhắn, quỹ 3, khách 0–149 dùng 2 đồng và cho điểm 200.000 trừ mã khách. Người cuối dùng 1 đồng và cho 99.500. Phiên bản đang phát triển trước khi đo bỏ sót người cuối vì lân cận quá hẹp. V1 đã đo có lượt rà cuối và đạt 299.500. Ca này nằm trong kiểm thử hồi quy.

**Cần thay một lượt bằng hai lượt.** [Phản biện độc lập](../../quality/scheduling_review/) dựng đề 151 khách, quỹ 101. Khách 0 cần 52, cho 5.200.000 điểm. Mã 1–149 cần 51, cho 5.100.000 trừ mã. Mã 150 cần 50, cho 4.975.000. V1 giữ khách 0 và còn 49 đồng, không lấp được. V0 chọn 1 và 150 đạt **10.074.999**, tối ưu vì không thể chọn ba lượt và một cặp khả thi buộc phải có mã 150. Tôi đã chạy lại hai bộ giải và phép kiểm phụ. Cả hai có cận chuẩn 10.099.999. Phép kiểm phụ chứng minh điểm của v0, để mở v1. Kết quả này giữ nguyên sau khi đo. Không có bảo đảm v1 luôn đạt hoặc vượt v0.

**Kiểm vét cạn.** Trong 2.500 đề nhỏ có nhiều kênh, 2.500 điểm khớp tối ưu. Cận chuẩn khớp 1.989, kiểm phụ khớp 2.479. Trong 700 đề kênh số chứa các khoản giữ chỗ lệch nhau, 700 khớp tối ưu, 471 chạm cận chuẩn, 700 có chứng nhận phụ. Mỗi đề còn được thay bằng lịch trống để kiểm bộ chứng nhận không hạ cận dưới tối ưu thật. Các ca nhỏ này không loại được phản ví dụ lớn hơn.

Giới hạn thực hành quan trọng là kích thước hàng đợi, số khách mở, số lần chia nhánh, dung sai số thực và hiệu ứng đồng hạng. Khi chưa chứng minh được tối ưu, nên đối chiếu thêm lịch từ thuật toán khác trên cùng điểm kế hoạch trước khi chọn.
