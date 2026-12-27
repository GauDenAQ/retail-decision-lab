# Dựng Studio trên Windows x64

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giải nén **mã nguồn** vào thư mục mới có quyền ghi. Đọc mã cài đặt và dùng bản phát hành có nguồn gốc rõ ràng. Gói Studio-offline.zip dùng để xem ngay, không cần chạy các bước bên dưới.

1. Chạy [Setup_Lab.cmd](../../Setup_Lab.cmd) khi có mạng. Cần Windows PowerShell và kết nối HTTPS tới python.org cùng files.pythonhosted.org. Lần đầu tải khoảng 67,4 MB. Không cần cài Python toàn máy hoặc bật script trong cấu hình hệ thống.
2. Chờ thông báo Ready. Lần tiếp theo chạy [Open_Lab.cmd](../../Open_Lab.cmd). Trình duyệt mở tại 127.0.0.1 với cổng tự chọn. Trong mục **Tự đưa ra quyết định**, chọn **Lập lại lịch P01** để dùng bộ giải ngay trên máy. Hoặc mở thẻ Studio, đổi tình huống và nhấn **Chạy và kiểm tra**. Dừng máy chủ bằng Ctrl+C.
3. Dùng dòng lệnh khi muốn xem từng tệp. Luôn chạy tại gốc kho của cùng phiên bản.

```powershell
.\.local\win313\python.exe -X utf8 lab.py doctor
.\.local\win313\python.exe -X utf8 studio.py list
.\.local\win313\python.exe -X utf8 studio.py run inventory --seed 42 --scenario shift
.\.local\win313\python.exe -X utf8 -m workbench.publication verify
```

Bộ cài dùng [CPython 3.13.17 nhúng cho Windows 64-bit](https://www.python.org/downloads/release/python-31317/) và [14 gói đã ghim](runtime.json). Mỗi tệp được đối chiếu SHA-256 trước khi mở. Các gói được đặt cạnh trình thông dịch theo [hướng dẫn phân phối nhúng](https://docs.python.org/3.13/using/windows.html#the-embeddable-package). Không chạy pip trong bản nhúng. Mã nguồn phát hành không chứa Python hoặc các wheel. Xem [phạm vi sử dụng](../../NOTICE.md).

## Lưu kết quả tiếng Việt

Khi lấy kết quả bằng mã lệnh, thêm `-X utf8` vào lệnh Python. Với Windows PowerShell 5.1, thao tác chuyển hướng `>` có thể ghi JSON thành UTF-16LE. Bộ kiểm chờ tệp UTF-8. Người dùng giao diện chỉ cần bấm nút tải JSON. Ví dụ sau lưu một ca giả lập vào thư mục mới và kiểm lại ngay trong PowerShell 5.1.

```powershell
$py = '.\.local\win313\python.exe'
$case = '{"profile":"smoke","scenario":"absence","seed":19701}'
$dir = New-Item -ItemType Directory -Path (Join-Path 'runs' ('test-' + [guid]::NewGuid().ToString('N')))
$path = Join-Path $dir.FullName 'lich.json'
$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $raw = $case | & $py -B -X utf8 -m schedule_web.shift --solve
    if ($LASTEXITCODE) { throw 'Không nhận được lịch hợp lệ' }
    [IO.File]::WriteAllText($path, $raw, [Text.UTF8Encoding]::new($false))
    & $py -B -X utf8 -m schedule_web.shift --audit $path
    if ($LASTEXITCODE) { throw 'Tệp đã ghi không qua kiểm tra' }
} finally {
    [Console]::OutputEncoding = $prior
}
```

Bản nhúng dùng để chạy sản phẩm. Bản này không đi kèm `pip` hoặc `venv`. Dùng Python đầy đủ khi phát triển, dựng báo cáo hoặc chạy lại các thí nghiệm đã khóa môi trường.

## Phạm vi cài đặt

- `.cache/windows-kit` chứa tệp tải và phần có thể còn dở sau khi ngắt. `.local/win313` chứa bản đã chuẩn bị riêng cho dự án. Dữ liệu thử nghiệm mới ở `runs`. Không đưa các thư mục này vào kho công khai.
- Lệnh mở ưu tiên bản nhúng đã cài và qua kiểm tra. Nếu chưa cài bản nhúng thì dùng `.venv`. Nếu bản nhúng báo hỏng, giữ nguyên nó để đối chiếu và thử cài trong bản mã nguồn mới, thư mục khác. Nếu môi trường ảo đã hoạt động thì không cần thêm bản nhúng.
- Khi kết nối gián đoạn, chạy lại bộ cài. Nếu nơi làm việc giới hạn tải thành phần, dùng quy trình kiểm soát phần mềm nội bộ. Không tắt cơ chế kiểm tra tệp.
- Khi cần tái lập cùng phiên bản đã dùng cho tập xác nhận chính, dùng Python 3.10 và [requirements.lock](../../requirements.lock) như hướng dẫn tại gốc. Trình biên tập Word, PowerPoint và Node.js dùng cho phát triển hoặc kiểm thử riêng, không cần để giải mô hình.
