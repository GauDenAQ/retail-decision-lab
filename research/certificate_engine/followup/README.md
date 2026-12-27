# Kiểm cận giá trước khi tìm lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phân tích hậu nghiệm. Cách kiểm được chọn sau khi nhận thấy hai đề ban đầu cỡ lớn vẫn còn hở cận ở [phép đo gốc](../results.json). Các số đo thời gian bên dưới lấy từ lần chạy lại trên cùng 60 lịch đã lưu. Không thay các con số gốc, không dùng thêm hạt mới.

- [Bốn khoảng mở đã kiểm riêng](after.json) dùng cận cũ theo từng lịch. Có hai đề, mỗi đề hai lịch. Kết luận bị giới hạn ở các lịch này.
- [Giao thức tiền kiểm](PROTOCOL.md) khảo sát một quy trình chung cho lịch bất kỳ. [Bảng thời gian](timings.json) và [bằng chứng](quick.jsonl.gz) được lưu riêng khỏi lần đo chính.

## Kết quả và quyết định

**Nên thử tiền kiểm với mức dự phòng 30 giây khi kiểm cả lô hoặc khi cần đóng khoảng tối ưu còn thiếu.** Tổng thời gian của 60 lịch giảm 64,94%, nhưng trung vị gần như không đổi. Tất cả phần tiết kiệm tập trung ở hai đề khó đã biết. Đây là một cách giảm chi phí các ca chậm bất thường, chưa có cơ sở coi nó là lựa chọn mặc định cho mọi lịch.

| Chế độ | Lịch khép cận | Phát hiện tăng điểm | Khoảng hở lớn nhất (đồng) | Tổng giây tạo và kiểm | Trung vị (giây) | Chậm nhất (giây) |
|---|---:|---:|---:|---:|---:|---:|
| Chuẩn, tìm 30 giây | 56/60 | 6 | 3 | 115,124 | 0,27235 | 21,466 |
| Chỉ tiền kiểm | 39/60 | 0 | 923 | 15,849 | 0,11691 | 0,838 |
| Tiền kiểm rồi tìm 1 giây | 53/60 | 2 | 18 | 30,631 | 0,27797 | 1,810 |
| Tiền kiểm rồi tìm 30 giây | 60/60 | 6 | 0 | 40,359 | 0,27323 | 3,773 |

- Lần chạy chuẩn đo lại có đủ 60 dấu chứng thư khớp lần chính. Bước tiền kiểm kết luận ngay 39 lịch, gồm 19 lịch v0 và 20 lịch v3. Khi cho phép tìm dự phòng tối đa 30 giây theo mốc mềm, điểm tốt nhất, đề xuất và danh sách hành động của cả 60 lịch trùng với lần chuẩn. Thời gian tốt hơn ở 32 lịch, chậm hơn ở 28 lịch. Với 21 lịch cần quay về bộ tìm kiếm, tổng tăng từ 27,930 lên 32,213 giây.
- **Kiểm tra độ nhạy với ca chậm.** Bốn lịch gốc còn khoảng mở ở hai đề 7501 và 7503 ban đầu dùng 77,201 giây theo chuẩn, 2,280 giây với tiền kiểm 30 giây. Loại riêng bốn lịch ấy để xem chi phí trên phần còn lại, tổng của 56 lịch tăng từ 37,924 lên 38,079 giây. Giữ cả 60 lịch trong bảng chính.
- Dự phòng 1 giây khép 26 lịch v0 và 27 lịch v3, tìm được hai đề xuất tăng điểm ở ca 7502 sau biến động. Bốn cơ hội còn lại bị bỏ qua. Cả bảy khoảng mở nằm trong nhóm 10.000 khách. Kết quả ở mốc ngắn nhạy với tải máy và vị trí kiểm tra đồng hồ, không nên diễn giải thành bảo đảm thời gian phản hồi.
- Mỗi lịch là một lần kiểm. Cùng một đề sinh hai lịch từ hai bộ lập lịch. Sáu lần phát hiện tăng điểm tương ứng **bốn đề riêng biệt**.

| Nhóm, 20 lịch mỗi cỡ | Tổng chuẩn (giây) | Tiền kiểm và 30 giây (giây) | Lịch nhanh hơn | Khép cận chuẩn → có tiền kiểm |
|---|---:|---:|---:|---:|
| 80 khách | 1,122 | 1,237 | 14 | 20 → 20 |
| 1.000 khách | 6,288 | 5,666 | 10 | 20 → 20 |
| 10.000 khách | 107,714 | 33,456 | 8 | 16 → 20 |

Thời gian tính từ khi nhận lịch có sẵn đến khi tạo và kiểm xong chứng thư. Không cộng tạo lịch, ghi nén hay đọc lại toàn kho. Đỉnh bộ nhớ làm việc của tiến trình ghim một CPU logic là 215,5273 MiB tính chung bốn chế độ, trước khi kiểm lại toàn kho. Tổng CPU theo thứ tự bảng đầu là 107,266 / 14,781 / 27,969 / 37,406 giây. Nguồn và thời gian chi tiết trong [timings.json](timings.json). Phân tích này đo một lượt mỗi chế độ trên từng lịch, có đảo vòng thứ tự. Không suy ra tăng năng suất hoặc lợi nhuận thực.

## Sử dụng với một đề

```powershell
$py = ".venv/Scripts/python.exe"
$d = "research/certificate_engine/example"
& $py -B -m research.certificate_engine.followup.screen prove --problem "$d/problem.json" --schedule "$d/schedule.json" --out "screened.json" --seconds 30
& $py -B -S -m research.certificate_engine.followup.screen verify --problem "$d/problem.json" --schedule "$d/schedule.json" --certificate "screened.json"
```

Đầu vào và các trường lịch, đề xuất, thay đổi theo [bản chính](../README.md). Chứng cứ loại `screen` cần đúng bộ kiểm của thư mục này. Bộ kiểm mới cũng đọc được các loại cũ. Mã thoát 0 xác nhận cận đã kiểm. Đọc `summary.certified_best` và `summary.original_status` để biết cận còn hở và lịch gốc có bị vượt không. CLI từ chối ghi đè.

```python
from research.certificate_engine.api import Limits
from research.certificate_engine.followup.quick import prove, verify

record = prove(problem, schedule, limits=Limits(seconds=30))
summary = verify(problem, schedule, record)
```

Tham số `seconds` từ 0 đến 30 chỉ điều khiển bước tìm kiếm dự phòng, được kiểm ở các mốc ngắt công việc. Mức 0 vẫn chạy phép kiểm cận giá. Nó không sinh đề xuất. Trong API, các trường khác của `Limits` cũng chỉ giới hạn bộ tìm kiếm chính.

## Tại sao có thể kiểm riêng

[Kỹ thuật sinh chứng cứ](../../scheduling/certificate.py) nới ràng buộc thời lượng nhân viên bằng giá nhưng giữ ngân sách và lượt kênh. Xét một đề xuất cần gọi. Lấy lợi ích sau phạt trừ chi phí phút rẻ nhất, có tính ưu đãi cho việc giữ nhân viên cũ. Chọn người hiệu quả nhất riêng rẽ cho từng đề xuất có thể đòi hỏi nhiều phút hơn thực có. Giá không âm bảo đảm cộng lại tổng tiền phút toàn đội theo hạn mức sẽ tạo cận trên. Nếu ngay cả mô hình được nới không thể tăng một đồng, lịch đang nộp tối ưu. Nếu không kết luận được, chạy bộ chính.

[Bộ kiểm](quick.py) dựng lại lãi sau giá từ `Campaign` và `Prices` trên dữ liệu ban đầu, tách trường hợp giữ người và đổi người. Đối chiếu cận giá công khai bằng phép tính nguyên. Lập hai bảng theo bốn lượng dùng chính xác gồm tiền, số cuộc gọi, số tin nhắn và số lượt ứng dụng. Mức hụt của mỗi lựa chọn là chênh lệch với lãi sau giá tốt nhất của khách đó. Nếu nhiều tổ hợp dùng cùng lượng tài nguyên, chỉ giữ tổng mức hụt thấp nhất. Ở nửa phải, trong mỗi nhóm ba lượt kênh, sắp theo tiền $y$ và lưu cực tiểu tiền tố của mức hụt trừ $q_0y$, với $q_0$ là giá tiền. Như vậy kiểm hết tổ hợp vừa trần bằng một lần tra mỗi cặp trạng thái trái và nhóm kênh phải. [Đẳng thức mức hụt](../THEORY.md) chứng minh nếu không có cặp thỏa thì lịch không thể tăng một đơn vị nguyên.

Bộ sinh dùng liệt kê trực tiếp các cách chọn trên từng nửa và cực đại giá trị. Bộ kiểm dùng quy hoạch động gộp theo mức dùng rồi xét cực tiểu mức hụt. Không dùng nhãn thành công, số trạng thái hay lịch sử chạy do bộ sinh báo. Hai đường đều giới hạn 400 khách sau rút gọn, 16.384 trạng thái mỗi nửa và 409.600 cặp tra. Nếu bộ kiểm không tái lập được, hồ sơ bị từ chối. Các chứng thư do bước tìm kiếm dự phòng tạo ra được kiểm lại bằng bộ kiểm chính.

## Tái lập

```powershell
& $py -B -S -m research.certificate_engine.followup --panel
& $py -B -S -m research.certificate_engine.followup.study --check
& $py -B -m research.certificate_engine.followup.study --repeat
```

- `--panel` kiểm lại 60 chứng thư ban đầu và áp dụng phép kiểm bổ sung cho bốn hồ sơ còn mở. `--check` kiểm tất cả chứng thư của bốn chế độ, bao gồm cả những hồ sơ trả về từ bước tiền kiểm, rồi đối chiếu khoảng với chứng thư gốc. Hai lệnh đọc dữ liệu khóa bằng Python chuẩn.
- `--repeat` chạy lại phép đo trong bộ nhớ, không ghi đè. Việc thay đổi tải hệ thống hoặc phiên bản thư viện có thể làm kết quả tại mốc ngắn thay đổi. So sánh giá trị mức cận, điểm và độ trễ theo từng lịch. Đồng hồ được lưu để mô tả lần chạy, không dùng khi kiểm tính đúng đắn của cận. Các tệp đầu tiên được tạo bằng `followup --panel --write` và `followup.study --measure`.
- Mỗi dòng của `quick.jsonl.gz` chứa bốn chứng thư theo khóa `ordinary`, `screen0`, `screen1` và `screen30`. Dòng 1 và 2 tương ứng với lịch v0 và v3 ở dòng đầu của `../certificates.jsonl.gz`, tương tự cho đến dòng 60. Tệp thời gian lưu dấu nguồn chuẩn hóa CRLF về LF.
