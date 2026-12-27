# Đối soát một chiến dịch trước và sau khi đổi lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bộ kiểm dành cho [hợp đồng điều phối](../../dispatch/CONTRACT.md) và [sáu phương án](../../dispatch/engine.py). Đây là kiểm chéo do nhóm phát triển thực hiện trong cùng kho mã.

## Cách dùng

Gọi `quality.replan.inspect(book, record)` cho từng tình huống. Hàm trả `None` nếu khớp, ném `ValueError` nếu sai. Hàm không ghi tệp, không sửa đối số và không gọi bộ tối ưu.

```python
from dispatch.engine import prepare, run
from dispatch.market import change_set
from quality.replan import inspect

book = prepare(3701, "small")
record = run(book, change_set("combined", 1000, 3701))
inspect(book, record)
```

Trong một phiên đã lưu, dùng `data["book"]` và từng giá trị trong `data["scenarios"]`. Tên tình huống và cam kết tập hạt nằm ngoài hai đối số. [Bộ điều phối](../../dispatch/trial.py) có trách nhiệm kiểm tra chúng và gọi `examine(..., fresh=True, cross=True)` để vừa giải lại vừa đối soát độc lập.

## Kiểm gì

1. [Nguồn](source.py) tái tạo dân số, các đầu vào và mã SHA-256 của P02, P03, P04 theo đúng thứ tự sinh. Nó đọc chính sách đã lưu, kiểm cấu hình, trạng thái, cận, khoảng cách và gọi trình kiểm của từng bài. Để lập lại đề xuất, nó lần lượt so từng gói với các lựa chọn bên ngoài, phân bổ tiền gửi theo tỷ phần tối đa 30 ngày của kỳ hạn và chỉ giữ hành động rà soát hồ sơ. P02 quy về một tháng trung bình. P04 dùng chi phí cố định, chỉ cho gọi điện. Bộ kiểm đối chiếu cả người bị loại, lý do, hạn liên hệ, kênh và các đề xuất không xuất hiện ở lịch cuối.
2. Tính theo **đồng**. Từ biểu diễn thập phân của mỗi khoản nghìn đồng, nhân tử số với 1.000 rồi chia lấy phần nguyên và dư. Tiền giữ chỗ làm tròn lên từng dòng. Các khoản ghi nhận và giá trị dự báo làm tròn đến số nguyên gần nhất, nếu cách đều chọn số chẵn. Mỗi đề xuất chịu một phí kênh. Cộng khoản giữ chỗ để kiểm ngân sách, chỉ trừ phí xáo trộn khỏi giá trị dự báo vốn đã ròng.
3. [Bộ đối soát](review.py) tạo lại hạn mức, danh sách khách rút đồng ý, phút nhân sự và dấu đầu vào của lượt mới. Giao của ba tập theo khách, theo đề xuất và theo cặp đề xuất–người cho biết số giữ nguyên, đổi người, đổi đề xuất. Chỉ những khách có trong lịch cũ nhưng mất quyền liên hệ mới tính là hủy bắt buộc. Họ không chịu phí hủy. Khách mới cũng không chịu phí xáo trộn.
4. [Bộ kiểm lịch](../../dispatch/audit.py) kiểm khả thi, điểm và chứng nhận. Phép tính cận bổ sung duyệt từng người đủ điều kiện cho từng đề xuất. Với mỗi khách, so giá trị đã trừ giá tài nguyên và phí thay đổi với giá trị khi bỏ khách, có thể âm. Cộng các mức tốt nhất và giá của toàn bộ hạn mức, sau cùng chia lấy sàn ở tỷ lệ một triệu. Tính riêng cho lịch gốc, lịch sửa và lịch dựng lại từ đầu. Riêng `rebuild` có chứng nhận trên bài toán xóa lịch cũ, song điểm so sánh vẫn phải trừ phí thay đổi so với lịch cũ.
5. [Bốn quy tắc](rules.py) được chạy lại theo thứ tự `protect`, `value`, `incremental`, `density`. So cả bốn với `rebuild` bằng điểm dự báo, hòa ưu tiên theo thứ tự này. Chỉ chọn `candidate` khi dự báo cao hơn hẳn đối chứng tốt nhất.
6. Sau khi đối chiếu lựa chọn, bộ kiểm lấy nhãn mô phỏng 30 ngày. Một đề xuất dùng chung kết quả cho mọi lịch. Doanh thu gộp bằng giá trị ròng trước phí kênh cộng chi phí kỳ vọng, nhân hệ số nhu cầu. P04 luôn chi đủ. P02 và P03 chi đủ nếu `u < 0,60`, còn lại chỉ chi phí kênh. Chi thực hiện không vượt giữ chỗ từng dòng và cả kỳ. Điểm thực hiện bằng tổng doanh thu đã làm tròn trừ tổng chi đã làm tròn và phí thay đổi.

## Phạm vi xác minh

Tái sử dụng bộ sinh dân số, hàm sinh dữ liệu và trình kiểm P02–P04, `Market.offer` của P02, `quote` của P03 cùng `dispatch.audit`. Không gọi các hàm `candidates`, bộ ghép chiến dịch, trình lập lịch hoặc hàm chấm của hệ thống trong phép đối soát. Lỗi chung ở công thức nền vẫn có thể đi qua cả hai đường. Bộ kiểm chứng minh tính nhất quán với quyết định đã lưu và cận đã cấp. Nó không chứng minh một lịch khả thi có nguồn gốc từ đúng lần chạy, không loại trừ mọi cách đọc trước nhãn trong bộ tối ưu và không xác nhận tối ưu khi còn cách cận. Muốn phát hiện thay toàn bộ lịch cùng sổ điểm cho khớp, cần kiểm thêm dấu đã cam kết và giải lại.

## Kết quả phát triển

- [116 kiểm thử](test_replan.py) đạt. Ví dụ có đổi một đồng, tráo cùng lúc lịch và sổ điểm, chèn thêm nhãn, đổi thành cấp tín dụng, sửa trạng thái hoặc cận, thu phí khách bị buộc hủy, chọn sau khi biết kết quả và làm tròn sau khi cộng. Lệnh xuất mã thoát 0.
- Bốn tình huống trên tám hạt 3701–3708, cỡ 1.000 khách, cho 32 lượt và 192 lịch khớp. Có 29 lượt chọn ứng viên và 3 lượt hòa dự báo nên giữ đối chứng. Trong 10 lượt, kết quả sau biến động của lựa chọn theo dự báo thấp hơn giá trị thực hiện lớn nhất trong sáu lịch. Đây là kiểm tra trên hạt phát triển. Không dùng các lượt này để ước lượng hiệu quả ngoài mẫu.
- Ở cỡ 80 khách, hạt 3701 với ngân sách co lại, dự báo của `candidate` là 95.904 đồng, cao hơn mức 95.039 đồng của `rebuild`. Sau khi mở nhãn hai giá trị tương ứng là 97.250 và 99.625 đồng. Thử thay khuyến nghị thành `rebuild` bị từ chối trước bước chấm. Cả bốn tình huống trên hạt này đã qua kiểm tích hợp và giải lại qua `trial.examine`.
- Một lượt `combined` với 10.000 khách, hạt 3702, đạt trước và sau khi tuần tự hóa JSON. Chưa đo phân phối thời gian ở cỡ này.

Chạy từ thư mục gốc trong PowerShell.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q quality/replan
@'
from collections import Counter
from dispatch.engine import prepare, run
from dispatch.market import change_set
from quality.replan import inspect
tally = Counter()
for seed in range(3701, 3709):
    book = prepare(seed, "small")
    for case in ("absence", "withdrawals", "contraction", "combined"):
        rec = run(book, change_set(case, 1000, seed))
        inspect(book, rec)
        outcomes = rec["methods"]
        choice = rec["policy"]["recommendation"]
        other = rec["policy"]["reference"]
        tally["trials"] += 1
        tally["plans"] += len(outcomes)
        tally["candidate"] += int(choice == "candidate")
        tally["tie"] += int(outcomes[other]["score"] == outcomes["candidate"]["score"])
        best = max(x["realized"] for x in outcomes.values())
        tally["below_hindsight"] += int(outcomes[choice]["realized"] < best)
print(tally)
'@ | .venv/Scripts/python.exe -B -
```
