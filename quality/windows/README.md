# Kiểm tra ngoại tuyến bộ cài Windows

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

[75 kiểm thử](../../tests/test_windows_layout.py) đã qua trên Windows với Python 3.10 của môi trường phát triển. Ruff đã kiểm mã và định dạng. Bộ thử dùng gói ZIP nhỏ tự tạo, dữ liệu bộ nhớ đệm giả, các tiến trình con giả trong phần kiểm Python và bản sao lệnh CMD chạy trong thư mục tạm. Trên Windows, 11 ca có thực thi CMD hoặc PowerShell. Hai thao tác tải tệp và chạy trình thông dịch nhúng được thay bằng mô phỏng cục bộ. Trên nền tảng khác, 11 ca này được bỏ qua.

```powershell
.venv/Scripts/python.exe -B -m pytest tests/test_windows_layout.py -q -p no:cacheprovider
```

## Lỗi đã tái hiện và cách xử lý

| Trường hợp | Hành vi sau sửa |
|---|---|
| Chỉ có `ready.txt` từng khiến bộ cài báo thành công dù thiếu Python | [Setup_Lab.cmd](../../Setup_Lab.cmd) và [Open_Lab.cmd](../../Open_Lab.cmd) kiểm tệp thực thi và chạy `--check-installed` trước khi công nhận bản đã cài. |
| Cả `.venv` và `.local/win313` cùng tồn tại | Ưu tiên bản nhúng đã kiểm. Nếu chưa có dấu sẵn sàng, dùng `.venv` khi có. Khi có dấu nhưng kiểm thất bại, báo lỗi và giữ nguyên môi trường. |
| Thư mục thử có tiếng Việt, dấu ngoặc vuông và dấu chấm than | Ở lượt thử trước sửa, PowerShell bắt đầu ở một đường dẫn khác và thao tác tạo thư mục bị từ chối. Bộ cài truyền đường dẫn dự án từ CMD, dùng `Set-Location -LiteralPath` rồi đối chiếu lại trước khi ghi. Thử lại thành công trong chính kiểu đường dẫn này. |
| Gói Python tải dở hoặc tệp đệm sai | Ghi vào tên tạm ngẫu nhiên rồi kiểm dấu trước khi đổi tên. Khi tên cũ có nội dung sai, giữ nguyên và tạo tên mới. Ca sai mã băm không được đưa vào thư mục chạy. |
| Dòng khóa trùng tên, sai kiến trúc, sai kích thước hoặc đổi từ HTTPS sang HTTP | [prepare.py](../../tools/windows/prepare.py) từ chối phiên bản trùng, thẻ wheel không thuộc cấu hình đã kiểm, kích thước không nguyên và đổi sang giao thức hoặc máy chủ khác. |
| Thành phần wheel có phần mở rộng khác hoa thường, tên đặc biệt của Windows, trùng tệp hoặc vượt thư mục | Chặn các dạng sai của `.pth` và `.data`, tên thiết bị, đường dẫn bất thường, liên kết tượng trưng và nội dung giải nén quá lớn. Tệp đích được mở ở chế độ tạo mới độc quyền. |
| Một trong ba lệnh kiểm thất bại hoặc thư mục đích xuất hiện giữa chừng | Chỉ tạo dấu sẵn sàng sau cả ba lần kiểm. Chuyển cả thư mục bằng thao tác từ chối gộp vào đích đã có. Ca xung đột giữ nguyên thư mục đích. |

## Ranh giới kiểm tra

- Đã đối chiếu 14 mục trong [runtime.json](../../tools/windows/runtime.json) với [requirements.lock](../../requirements.lock), tổng dung lượng wheel **55.996.764 byte** theo khai báo. Kích thước này chưa bao gồm Python và phần giải nén. Không thay dấu hoặc phiên bản gói thật.
- Ba lệnh khởi động kiểm gồm `lab.py doctor`, `studio.py list` và `-m workbench.publication verify`. Bộ thử xác minh thứ tự, thư mục làm việc, cách truyền lỗi và điều kiện ghi dấu. Lượt này không tải wheel thật, không chạy lại bộ cài thật, không ghi vào bản cài đang dùng hay thay thiết lập hệ thống. Thử nghiệm cài sạch bằng trình thông dịch chính thức là bước riêng của người phụ trách phát hành.
- Kiểm khi mở lại bao gồm bố cục, nội dung hai tệp điều khiển, bản khóa và các phép thử ứng dụng. Không tính lại dấu của mọi tệp đã giải nén. Dấu SHA-256 giúp đối chiếu các gói tải với nguồn đã tin cậy. Nếu đồng thời thay cả mã cài và tệp khóa, phép kiểm cục bộ không chứng minh xuất xứ.
- Khi cài lỗi, bản cũ được giữ nguyên. Các tệp `.partial` hoặc thư mục `.local/setup-*` có thể còn lại để chẩn đoán. Nếu `.local/win313` đã tồn tại mà không qua kiểm, đóng chương trình rồi đổi tên cả thư mục đó sang tên sao lưu chưa dùng trước khi chạy lại. Bộ cài không tự dọn, ghi đè hay phục hồi vào vị trí đã có. Bản cũ chỉ dùng lại được nếu còn nguyên và tương thích với mã hiện hành.

## Kiểm cài sạch có kết nối trên Windows x64

Sau vòng thử giả, người phụ trách phát hành phát hiện thêm lỗi lúc tải tệp vào đường dẫn chứa dấu ngoặc vuông. Tham số `-OutFile` của lệnh tải hiểu một phần đường dẫn là mẫu. Phiên bản đã sửa sao chép luồng phản hồi vào tệp tạo mới bằng đường dẫn đầy đủ. Ca thử CMD giả cũng đã cập nhật để đi qua đường ghi này.

Đã thực chạy bộ cài trong thư mục `[Studio] Việt !` với Python nhúng 3.13.17 cùng các wheel khóa phiên bản. Cài đặt, chẩn đoán, liệt kê sáu nghiên cứu và kiểm 1.200 hàng đều thành công. Khi chạy lần thứ hai, bộ cài xác nhận môi trường sẵn có. Số 1.200 ở đây đo kiểm bảng công bố, chưa bao gồm chấm lại từng phương án trong kho bản ghi.
