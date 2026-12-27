# Cùng đề, cùng cận, liệu có đúng một lịch?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Lưu lịch để kiểm lại.** Trong một lần chạy, hai hồ sơ 77 và 252 đổi chỗ giữa hai nhân viên. Điểm danh nghĩa và cận giữ nguyên, nhưng chênh lệch tiền khi chấm kịch bản chậm độc lập thay đổi 119.723 đồng. Chỉ giữ hạt và điểm danh nghĩa sẽ không đủ để dựng lại lịch đã dùng.

## Phạm vi thử

Phụ lục kiểm lặp **sau** khi thấy hai ca riêng biệt trong [sổ phát triển](../development/manifest.json) có MIP dừng vì giới hạn. Thử thăm dò hai lần mỗi ca cho thấy có lịch khác ở ca lớn. Các lần thăm dò đó không lưu trọn lịch, không tính vào bảng dưới. Đặt trước năm lần giải mới mỗi ca, lưu toàn bộ lựa chọn và cận của cả mười lần. Cùng máy, một luồng số học, cùng phiên bản, cùng giới hạn giờ và nút. Hai ca này không đủ để suy ra xác suất lặp lại trên máy khác hoặc trên tập mới.

Mỗi lần lập lịch đúng một lần. Chấm cùng quyết định cho `slowdown` và `cluster` sau khi so toàn bộ đầu vào được phép thấy. Đơn vị là đồng mô phỏng. Δ là điểm cả ca của ứng viên trừ cách xếp theo thời lượng danh nghĩa.

| Ca có MIP dừng ở giới hạn | Lần trong phép thử | Tiền tố dấu lịch | Δ khi chậm độc lập | Δ khi chậm chung theo vùng |
|---|---|---|---:|---:|
| 144 hồ sơ, 19724 | Sổ chính và cả 5 lần mới | `b13778be612b` | +89.843 | +84.708 |
| 288 hồ sơ, 19701 | Sổ chính và các lần 1, 2, 3, 5 | `982ee3465778` | −170.704 | +134.657 |
| 288 hồ sơ, 19701 | Lần 4 | `1eabe7438350` | −290.427 | +134.657 |

## Hai hồ sơ đổi người

Trong lịch ứng viên của ca 288 hồ sơ, phần cần giải tiếp của người 3 và 11 như sau. Các mã được sắp từ trái qua phải theo thứ tự dự kiến.

| Người | Sổ chính | Lần thứ tư |
|---|---|---|
| 3 | 45, 131, 151, 225, **252**, 154, 85 | 45, **77**, 131, 151, 225, 154, 85 |
| 11 | **77**, 109, 229, 88, 147 | 109, 229, **252**, 88, 147 |

Lịch tham chiếu cũng đổi đúng hai hồ sơ này. Cả lần gốc và lần 4 có cùng cận 10.038.402, cùng điểm danh nghĩa 9.918.559 của phương án tham chiếu và 9.879.942 của ứng viên cho phần chưa nhận. Khoảng hở 119.843 và 158.460 vẫn dương. Không suy ra cả hai là tối ưu. Kỳ vọng tính cho từng lịch cùng tăng 240 đồng, nên hiệu kỳ vọng của hai chính sách vẫn giữ nguyên.

Khi chậm độc lập, riêng điểm thực hiện của tham chiếu tăng 165.443 đồng, từ 17.403.557 lên 17.569.000. Ứng viên tăng 45.720, từ 17.232.853 lên 17.278.573. Hiệu thay đổi 45.720 − 165.443 = **−119.723**. Khi cả vùng cùng nhiễu, điểm thực hiện của cả hai cách xếp đều giữ nguyên.

Trong cả mười lần, MIP đều báo chạm giới hạn. Cùng tổng số nút được ghi cũng có thể dẫn tới các lịch khác nhau. Nhật ký này không đủ tách tác động chính xác của đồng hồ, số nút hay cơ chế chọn giữa các nghiệm cùng điểm. Không dùng điểm thực hiện để chọn một trong các lần giải. Kết quả ban đầu vẫn được giữ ở [sổ gốc](../development/records.zip).

## Cách kiểm

Từ gốc kho, kiểm lại [chứng cứ](evidence.json) có sẵn mà không gọi bộ giải.

~~~powershell
python -B -m research.shift_assignment.reliability.study
~~~

Mỗi dòng lần lượt ghi cỡ, hạt, lần chạy, trạng thái MIP, số nút, quyết định có trùng sổ gốc không, tiền tố dấu quyết định và hai chênh lệch tiền. Mảng `plans` theo thứ tự `rows` lưu bộ ba quyết định, cận và nhật ký. [Bộ kiểm](study.py) dựng lại thông tin đầu vào của cùng hai ca, chấm cả hai cơ chế, kiểm chéo từng lịch và cận bằng [audit](../audit.py), so lại từng dòng. Dấu nội dung và lần chạy giúp truy vết. Các dấu này không chứng minh đồng hồ hay thứ tự thực tế của các lời gọi thư viện. SHA-256 của JSON lưu kèm, chuẩn hóa LF, là `bb82cc6662cc13b38a693c4da6e7979b30b47090cddb8f324a63b9d7f3a53a7a`.

Để tự đo riêng vào tệp chưa tồn tại, sau đó kiểm lại bằng lệnh thứ hai.

~~~powershell
python -B -m research.shift_assignment.reliability.study --out runs/p07_repeats.json
python -B -m research.shift_assignment.reliability.study --check runs/p07_repeats.json
~~~

Nếu giao diện cần so hai cơ chế nhiễu, hãy dùng [hai bản ghi cùng lịch đã lưu](../CONTRACT.md) hoặc áp dụng cách dùng lại kế hoạch của [trial._show_one](../trial.py). Không gọi `api.run` độc lập hai lần rồi mặc định hai quyết định sẽ trùng. Nếu cần lặp quyết định bằng cách giải mới trên các máy khác nhau thì phải bổ sung chính sách dừng và phá hòa có tính xác định rồi kiểm bằng giao thức mới.

### Ví dụ so hai kịch bản có cùng thông tin khi chốt

Mã dưới đây dùng cỡ nhỏ nhất để minh họa luồng dữ liệu. Chỉ truyền phần quan sát vào hàm chọn lịch. Đọc thời lượng ẩn sau khi lịch đã được chọn và kiểm bằng cùng dấu.

~~~python
from research.shift_assignment import api, market

seed, profile = 19701, "smoke"
first, realized = market.prepare(seed, "slowdown", profile)
frozen = api.decide(first)
second, correlated = market.prepare(seed, "cluster", profile)
if market.encode(first) != market.encode(second):
    raise ValueError("Hai đầu vào phải khớp trước khi dùng chung lịch")
a = api.assemble(seed, "slowdown", profile, first, realized, frozen)
b = api.assemble(seed, "cluster", profile, second, correlated, frozen)
for record in a, b:
    if api.audit(record):
        raise ValueError("Bản ghi có lỗi")
if a["decisions_hash"] != b["decisions_hash"]:
    raise ValueError("Hai kịch bản đã dùng lịch khác nhau")
print(market.NOTICE)
for record in a, b:
    m = record["methods"]
    print(record["scenario"], m["candidate"]["score"] - m["reference"]["score"])
~~~
