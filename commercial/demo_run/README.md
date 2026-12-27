# Chạy và kiểm lại buổi trình diễn 10 phút

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở thư mục gốc chứa [lab.py](../../lab.py) sau khi [chuẩn bị môi trường](../../README.md). Dùng Python của dự án. Một lệnh chạy đủ năm lượt của [kịch bản](../DEMO.md), kiểm từng lượt và in đường dẫn tới số liệu. Mười phút là thời lượng trình bày. Chương trình không chờ hết mười phút và không gửi liên hệ ra ngoài.

~~~shell
python -B -X utf8 -m commercial.demo_run
~~~

Trên PowerShell, nếu chưa kích hoạt môi trường, dùng trực tiếp trình thông dịch đã cài. Chọn **một** trong hai lệnh phù hợp với bản đang mở.

~~~powershell
& .\.venv\Scripts\python.exe -B -X utf8 -m commercial.demo_run
& .\.local\win313\python.exe -B -X utf8 -m commercial.demo_run
~~~

## Đọc kết quả theo thứ tự

Cùng một hạt tạo ra những bài toán có quần thể, đơn vị và thời hạn khác nhau. **Không cộng tiền của năm lượt.** Mỗi lượt có một mã riêng, một thư mục và một tệp `metrics.json`. Các chênh lệch dùng số trước khi làm tròn.

| Phút | Lượt | Cách đọc |
|---|---|---|
| 0–3 | P07, 350 hồ sơ | So sánh cách chia đều số hồ sơ, ưu tiên giá trị/phút và phân công có ràng buộc. Xem số còn chờ, tải cao nhất, số lần đổi người và giá trị ròng tính bằng nghìn đồng/ca. Khi tìm được một người dùng hai kỹ năng khác nhau, chương trình trích đúng hai hồ sơ đã giao và in đủ kỹ năng của người ấy. |
| 3–5 | P01, 1.000 hồ sơ | So sánh cách xếp theo phản hồi, xếp theo giá trị riêng và phân bổ chung. Tìm một đề xuất được chọn và lý do loại hồ sơ, sau đó kiểm quỹ cam kết cùng tải ba kênh trong 30 ngày. Quỹ bằng 0 có thể dẫn đến lịch trống. |
| 5–6 | P03, 1.000 hồ sơ | So sánh ưu đãi đồng loạt, ưu tiên số dư gốc lớn, ưu tiên giá trị biên trên quỹ và chọn chung kỳ hạn với mức cộng. Phân biệt lợi ích toàn kỳ hạn, tiền phải dự phòng và chi kỳ vọng cho phần tiền gửi vẫn sẽ tái tục nếu không ưu đãi. Chi cho người chắc chắn tự tái tục nằm trong khoản cuối, không cộng thêm lần nữa. |
| 6–8 | Chiến dịch liên thông, 1.000 hồ sơ | Đếm khách trùng trước khi gỡ. Chỉ so hai lịch khả thi, đã gỡ trùng và phối hợp chung. Chọn theo ròng dự báo trước khi mở số chấm. Tiền tính bằng nghìn đồng cho chiến dịch 30 ngày theo quy ước [liên thông](../../docs/INTEGRATION.md). |
| 8–9 | Liên thông khi rút hết nhân sự, 80 hồ sơ | Cả hai lịch phải có tải gọi bằng 0. Tin nhắn và ứng dụng vẫn có thể hoạt động. Hai lượt liên thông khác cỡ mẫu nên không trừ điểm giữa chúng để ước lượng tác động của thiếu người. |
| 9–10 | [Phản ví dụ có sẵn](../../reports/reviews/integrated/staff_bottleneck.json) | Trong bốn khách giả lập, ba vòng phối hợp chỉ đạt 10, lịch sửa đạt 11 nghìn đồng. Xem vì sao phải giữ phương án dự phòng. Tệp này được kiểm riêng, không đưa vào năm lần chạy mới. |

Với ba bài đầu, `objective` là điểm dự báo, `kpi` là điểm chấm sau khi đã chọn, `solve_minus` là điểm chấm của phương án giải trừ từng đối chứng. Điểm có thể âm. Trạng thái tối ưu nếu có chỉ gắn với mô hình dự báo. Với liên thông, `independent` chỉ dùng để phát hiện xung đột. `delta` là `joint.net − repaired.net`, còn `simulated_delta` lấy hiệu tương ứng trên `simulated_net`. Nếu dự báo bằng nhau, quy tắc chọn `joint`.

## Thử đổi hạt và quỹ

~~~shell
python -B -X utf8 -m commercial.demo_run --seed 77 --budget 1.75
python -B -X utf8 -m commercial.demo_run --seed 17 --budget 0
~~~

- `--seed` mặc định 42, nhận số nguyên từ 0 đến 2⁶⁴ − 1.
- `--budget` chỉ đặt `cash_per_client` của [P01](../../projects/P01/model.py), từ 0 đến 20 **nghìn đồng trên mỗi hồ sơ**, mặc định 2,5. Đây là hệ số nhân tổng số hồ sơ để tính ngân sách chung. Mỗi lượt có thể dự phòng nhiều hơn hệ số này. Nhập phần lẻ với dấu chấm. Quỹ 1.75 nhân 1.000 hồ sơ bằng 1.750 nghìn đồng. Giao diện dòng lệnh P01 dùng số tiền, không có tham số phần trăm quỹ. Quỹ P03 và hai lượt liên thông giữ nguyên cấu hình riêng.
- Nếu muốn phân tích chênh lệch do thay quỹ, giữ nguyên hạt và so cùng một phương án của P01. Mỗi lệnh trên tạo một phiên thí nghiệm riêng.

## Biên nhận và kiểm lại

Chỉ khi cả năm lượt vượt qua kiểm tra, lệnh ghi `runs/<mã phiên>/{receipt.json,receipt.sha256}`. **Sao chép dòng lệnh cuối** để kiểm lại đúng phiên. Dòng này chứa mã phiên và SHA-256 của bản gốc. Nếu dùng Python đóng gói, thay từ `python` bằng đường dẫn trình thông dịch phù hợp ở trên.

~~~shell
python -B -X utf8 -m commercial.demo_run --verify "runs/<mã phiên>/receipt.json"
~~~

Thay phần trong ngoặc nhọn bằng tên thật. Có thể thêm `--seed` hoặc `--budget` để đối chiếu với giá trị mong đợi. Việc kiểm lại không tạo phiên mới, không dò thư mục mới nhất và không chạy lại bộ giải. Tham số `--sha256` cho phép so với dấu 64 ký tự hex thường đã lưu riêng. Giữ dấu ở ngoài thư mục phiên nếu cần phát hiện cả việc sửa biên nhận lẫn tệp dấu cạnh nó.

1. Nhận mã lượt từ đầu ra tiến trình vừa chạy. Năm tiến trình tạo dữ liệu và năm tiến trình kiểm đều dùng trình thông dịch hiện tại, chạy nối tiếp với cấu hình một luồng. Đường dẫn trong biên nhận là đường dẫn tương đối.
2. Với từng bài đơn, gọi `lab.py audit` trên đúng thư mục con. Sinh lại dữ liệu theo hạt và cấu hình, chấm lại tất cả quyết định đã ghi, kiểm điểm, đơn vị, trạng thái, ví dụ và từng đối chứng. Phần chấm dùng chính hàm đánh giá của bài để phát hiện sai khác với số đã ghi.
3. Với cả hai lượt liên thông, gọi [quality.settlement_review](../../quality/settlement_review/README.md) kèm `--expect-seed`. Kiểm đủ sổ trước gỡ trùng, hai lịch sau xử lý, quyết toán và quy tắc chọn lịch dự báo. Đọc riêng tình huống mất nhân sự để kiểm cả hai tải gọi.
4. Kiểm mã phiên, tham số, tên phương án, mã băm từng tệp, phiên bản bộ đọc cùng các con số trong biên nhận. Chương trình tự lập danh sách lệnh từ kịch bản cố định, không chạy chuỗi lệnh lấy từ biên nhận.

Mã thoát 0 báo đã đối chiếu đủ. Khi báo lỗi, xem dòng kiểm cuối và thông báo trên luồng lỗi. Mã 1 cho lỗi kiểm hoặc vận hành, 2 cho tham số sai, 130 khi chương trình chính nhận lệnh ngắt bàn phím. Phiên dừng giữa chừng có thể còn các thư mục con và `failure.json`. Không lấy từng thư mục con thành công để thay cho biên nhận cả phiên. Sửa nguyên nhân rồi chạy phiên mới.

**Giới hạn.** Đây là kiểm tra tính nhất quán cục bộ. Dấu SHA-256 không xác thực danh tính người lập. Dùng cùng phiên bản nguồn, bộ đọc, thư viện và môi trường số khi kiểm lại. Nếu khác mã hoặc khác số do môi trường, lệnh dừng để điều tra. Muốn chuyển phiên sang một thư mục dự án khác cùng phiên bản, sao chép thư mục biên nhận và **đủ năm thư mục lượt** vào `runs/`, giữ tên và cấu trúc. Không cần đổi quy tắc bỏ qua tệp của Git.

## Kiểm thử

~~~shell
python -B -X utf8 -m pytest -q -p no:cacheprovider tests/test_demo_run.py
~~~

[Kiểm thử](../../tests/test_demo_run.py) dùng bản sao nguồn trong thư mục tạm có dấu và khoảng trắng. Tạo hai phiên liên tiếp rồi kiểm lại phiên trước. Thử đổi điểm P07 kể cả khi tính lại dấu các tệp, tráo đơn vị, đường dẫn, đối chứng, sửa đồng thời số quyết toán ở lịch và bảng tổng hợp, thay quỹ và ngắt giữa chừng. Lần kiểm trên Windows với Python 3.10.7 trong môi trường dự án đạt 32/32.
