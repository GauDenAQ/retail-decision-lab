# Kịch bản trình diễn trong 10 phút

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở PowerShell ở gốc sau khi đã [chuẩn bị môi trường](../README.md). Dùng các lệnh dưới đây ngay trong buổi trình bày. Mở tệp trong đường dẫn mà từng lệnh vừa in ra để tránh nhầm với kết quả cũ.

```powershell
$python = '.\.venv\Scripts\python.exe'
if (Test-Path -LiteralPath '.\.local\win313\ready.txt') {
    $python = '.\.local\win313\python.exe'
    & $python -B -X utf8 tools\windows\prepare.py --check-installed
    if ($LASTEXITCODE) { throw 'Bản cài chưa đạt kiểm tra. Xem tools/windows/README.md' }
}
if (!(Test-Path -LiteralPath $python)) { throw 'Chưa có môi trường. Xem README.md' }
& $python lab.py run P07 --profile small --seed 42
& $python lab.py run P01 --profile small --seed 42
& $python lab.py run P03 --profile small --seed 42
& $python lab.py integrated --profile small --seed 42
& $python lab.py integrated --profile smoke --seed 42 --set staff_pct=0
```

Muốn chạy trọn kịch bản và giữ biên nhận, đặt biến `$python` như trên rồi dùng `& $python -B -X utf8 -m commercial.demo_run`. Lệnh tự tạo năm lượt, kiểm ba hồ sơ và hai sổ quyết toán, in đường dẫn tệp. Có thể [kiểm lại biên nhận](demo_run/README.md) mà không giải lại. Để thử hạt khác và quỹ P01 bằng 1,75 nghìn đồng nhân tổng số hồ sơ đầu vào, thêm `--seed 57 --budget 1.75`. Thay cả hai tham số cùng lúc chỉ để kiểm vận hành. Khi cần đo tác động của ngân sách, giữ nguyên hạt.

Nếu chạy riêng từng lệnh ở trên, thêm `& $python -B -X utf8 -m quality.settlement_review 'runs/<mã_lượt>/integrated' --expect-seed 42` sau mỗi lần liên thông. Thay phần trong dấu ngoặc nhọn bằng đúng mã lượt vừa in. [Giới hạn của bộ kiểm](../quality/settlement_review/README.md).

| Phút | Việc trình bày | Điều cần đối chiếu trên màn hình |
|---|---|---|
| 0–1 | Giới thiệu nguồn giả lập và ba quyết định | Chỉ dùng điểm mô phỏng, tách giá trị theo ca, chiến dịch và kỳ hạn. |
| 1–3 | Chạy P07, chỉ ra một người đã dùng hai kỹ năng khác nhau | Xem hàng chờ, tải cao nhất và giá trị ròng sau đổi chuyên viên. |
| 3–5 | Chạy P01, so xếp theo phản hồi, giá trị và phân bổ chung | Đối chiếu một đề xuất được chọn và một hồ sơ bị lọc trước khi chấm trong `metrics.json` (hạt 42, cỡ small). |
| 5–6 | Chạy P03, giải thích chi phí cho người tự tái tục | So giá trị biên với tối ưu. Nêu điểm khác nhau giữa lợi ích dự báo và quỹ phải dự phòng. |
| 6–8 | Chạy tích hợp | Đếm khách trùng trước xử lý. Chỉ đối chiếu `repaired` với `joint` khi cả hai cùng khả thi. Tách `net` và `simulated_net`. |
| 8–9 | Chạy mô phỏng mất toàn bộ chuyên viên | Kiểm tra tải kênh gọi bằng 0. Không dùng chênh lệch tiền giữa hai kích thước mẫu để đo tác động. |
| 9–10 | Chỉ ra một lần thất bại | Xem [ca nghẽn nhân sự](../docs/INTEGRATION.md) khi thử ba vòng vẫn kém quy tắc sửa. Chốt dữ liệu tối thiểu và một tiêu chí dừng. |

## Mười câu hỏi trước khi lập phạm vi

1. Ai có quyền duyệt quyết định, ai có quyền dừng và ai chịu trách nhiệm khi khách phản đối?
2. Mốc chốt dữ liệu là lúc nào, sự kiện nào có thể đến muộn hoặc bị sửa sau đó?
3. Một khách có nhiều tài khoản, vai trò hoặc liên kết hộ được nhận diện bằng khóa nào?
4. Cơ chế từ chối từng kênh, thời hạn và tần suất tối đa có được lưu theo thời điểm không?
5. Quỹ được tính theo giá trị kỳ vọng, mức cam kết cao nhất hay tiền đã chi?
6. Chỉ tiêu nào thay đổi quyết định đầu tư và mức tác động tối thiểu đáng để thử là bao nhiêu?
7. Có nhóm không liên hệ hoặc lịch sử phân công ngẫu nhiên để đo phần tăng thêm không?
8. Đơn vị nào xác nhận giá vốn, phần dịch chuyển nội bộ, chênh lệch kỳ hạn và quyền lợi thực dùng?
9. Kỹ năng, địa bàn, lịch nghỉ, thời lượng và chi phí bàn giao được cập nhật thế nào khi mất nhân sự?
10. Nếu vượt thời gian giải hoặc kết quả xấu hơn đối chứng, có thể quay về chính sách nào và trong bao lâu?
