# P01 · Chấm đúng bản mình vừa viết

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bài tập hai kênh chỉ xét công suất gọi và nhắn. Người học tự viết một hàm Python, thêm ca thử do mình tính tay, chấm vào thư mục mới và giữ bản đã chấm. Người khác có thể kiểm dữ liệu trong hồ sơ bằng kho tin cậy của họ. Xem [đề gốc](../starter/README.md) và [thang chấm bốn tuần](../README.md#chấm-trên-100-điểm).

**Chỉ dùng `grade --own-code` khi chính bạn viết và tin cậy toàn bộ mã đang chọn.** Lệnh chạy Python thật với quyền trên máy của bạn. Tiến trình con tách phần nạp hàm và có giới hạn đợi 15 giây, nhưng vẫn có thể đọc, ghi tệp. Không dùng lệnh này để chấm mã gửi đến. Nếu nhận bài, chuyển thẳng đến [kiểm bản đã nhận](#kiểm-bản-đã-nhận).

## Tạo đúng bản

Windows PowerShell 5.1 có thể đọc sai dấu tiếng Việt khi chuyển kết quả Python qua `ConvertFrom-Json`. Hai khối tạo bài và chấm bài dùng UTF-8 trong lúc nhận JSON rồi khôi phục bảng mã ban đầu, kể cả khi có lỗi. Chạy trọn khối. Mã bài và dấu biên nhận vẫn do bộ chấm gốc tạo.

Chạy PowerShell từ gốc kho đã cài. Với bộ cài nhúng Windows, dùng `$py = ".\.local\win313\python.exe"`. Trên hệ điều hành khác, dùng Python của môi trường dự án thay `& $py`, truyền đường dẫn và mã bài dạng chuỗi.

```powershell
$py = ".\.venv\Scripts\python.exe"
$work = "Bài tự làm/P01"
$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $job = & $py -B -X utf8 -m training.submission new $work | ConvertFrom-Json -ErrorAction Stop
    if ($LASTEXITCODE -ne 0) { throw "Chưa tạo được bài mới" }
    if (!(Test-Path -LiteralPath $job.edit) -or !(Test-Path -LiteralPath $job.tests)) {
        throw "Không tìm thấy hai tệp của bài vừa tạo"
    }
} finally {
    [Console]::OutputEncoding = $prior
}
$job | Format-List
```

Kiểm `edit` và `tests` trên màn hình. Đó là hai tệp được phép sửa, cùng một thư mục. Giữ riêng giá trị `id` ngay khi tạo bài. Hai người cùng đặt tên thư mục là P01 vẫn có hai mã khác nhau. Khi tạo một bài độc lập, gọi `new` lần nữa với đích khác. Sao chép cả thư mục sẽ sao chép luôn mã bài.

- `student.py` chứa `assign(values, capacities)` của bạn. Giữ đúng giao diện [đề gốc](../starter/README.md), chỉ dùng thư viện chuẩn, không dùng mô-đun cạnh bài làm. Xóa các dòng thử nghiệm ở ngoài hàm trước khi chấm.
- `tests.json` giữ các ca của bạn. Ba tệp còn lại gồm `exercise.md` lưu đề, `cases.json` ghi 30 ca cố định và `submission.json` chứa mã bài cùng dấu nguồn của đề và bộ chấm. Không đặt tệp phụ trong thư mục này.

## Tự viết ca thử

Đổi mảng rỗng trong `tests.json` thành mảng từ 1 đến 20 ca. Mỗi ca gồm 1–7 khách, mỗi hàng ghi lợi ích khi gọi và nhắn bằng nghìn đồng, số nguyên từ −1.000.000 đến 1.000.000. Hai công suất nguyên từ 0 đến 7 theo cùng thứ tự. `expected` là tổng ròng tối đa **tính bằng tay**, chấp nhận nhiều lịch hòa điểm. Ví dụ về cấu trúc sau có một suất gọi và không có tin nhắn.

```json
[
  {"values": [[3, 12], [8, 2]], "capacities": [1, 0], "expected": 8}
]
```

Hãy tự thay số và bối cảnh. Bộ kiểm loại ca trùng, kể cả khi chỉ đổi thứ tự khách hoặc hoán đổi hai kênh kèm công suất. Một ca tốt nên làm sai ít nhất một quy tắc nghe có vẻ hợp lý. Ghi trước quy tắc bị phản bác và giải thích vì sao không còn lịch nào tốt hơn đáp số tính tay.

## Chấm và giữ biên nhận

```powershell
$proof = "Hồ sơ nộp/P01 lần 1"
$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $r = & $py -B -X utf8 -m training.submission grade $work --id $job.id --own-code --out $proof | ConvertFrom-Json -ErrorAction Stop
    $code = $LASTEXITCODE
    if ($code -notin 0,1) { throw "Chưa tạo được biên nhận" }
    if ($r.graded -ne $job.edit -or !(Test-Path -LiteralPath $r.packet -PathType Container)) {
        throw "Kiểm lại bài đã chấm và thư mục biên nhận"
    }
} finally {
    [Console]::OutputEncoding = $prior
}
$r | Format-List
& $py -B -X utf8 -m training.submission check $proof --id $job.id --seal $r.seal --source $work
```

Đọc đường dẫn `graded` và `student_sha256`. Mở tệp biên nhận trong thư mục `packet`. Giữ riêng hai chuỗi `$job.id` và `$r.seal` cùng phiên bản kho. Khi mở phiên khác, thay hai biến này trong lệnh bằng giá trị đã giữ từ lúc tạo và chấm. Không lấy dấu mới từ hồ sơ đang cần kiểm. Đường dẫn tuyệt đối chỉ hiện trong thông báo cục bộ. Không chép thông báo đó vào hồ sơ công khai.

| Trường trong `receipt.json` | Cách đọc |
|---|---|
| `panel_passed`, `panel_total` | Số ca cố định đạt trên 30, cùng đầu vào với [bộ chấm gốc](../starter/grade.py). |
| `custom_passed`, `custom_total` | Ca tự tạo cần đúng cả đáp số dự kiến lẫn kết quả hàm. |
| `rows` | Số thứ tự từ 1. Ca 31 trở đi theo thứ tự trong `tests.json`. Xem lựa chọn, tổng đạt được, tối ưu vét cạn và lỗi. |
| `complete` | Tất cả ca cố định và tự viết đều qua. |
| `portfolio_points` | Luôn là `null`. Người phản biện chấm theo sáu mục của hồ sơ 100 điểm. |

Mã thoát 0 khi kiểm đạt, 1 khi hồ sơ nhất quán nhưng còn ca sai, 2 khi sai đường dẫn, sai dấu, thiếu tệp, lỗi nạp hàm hoặc dữ liệu không hợp lệ. `grade` lưu cả lần có ca sai. Nếu không thể nạp hàm thì chưa có biên nhận. Sau khi sửa, đổi `$proof` sang tên mới rồi chấm lại để giữ cả hai lần.

Bảng lỗi phân biệt việc thay đầu vào (`mutation`), sai dạng kết quả (`format`), lỗi khi gọi hàm (`exception`), vượt công suất (`capacity`), có phương án tốt hơn (`suboptimal`) và đáp số tự ghi sai (`expected`). Chọn mã −1 để bỏ qua khách. Không thể thay mã 0 hoặc 1 bằng boolean.

## Gửi bản có thể kiểm lại

Đầu tiên dùng `check --source` như trên để chắc chắn bản đã chấm khớp hai tệp hiện tại. Thử sửa riêng một giá trị `expected` trong **bản sao** của thư mục làm việc và chạy lại `check` với `--source` trỏ vào bản sao. Lệnh phải trả 2. Nếu sửa số đạt ngay trong bản sao của `receipt.json`, lệnh `check` với dấu đã giữ cũng phải trả 2.

- **Chia sẻ qua Git.** Đưa chính sáu tệp văn bản ở `Hồ sơ nộp/P01 lần 1/` lên nhánh học tập nếu muốn. Thư mục này nằm ngoài `runs/`. Đặt bản giải thích bên cạnh. Chỉ đưa thông tin đã rà soát, tránh dữ liệu thật, tên máy, đường dẫn riêng và bí mật trong mã. Không sửa `.gitignore` hay ép đưa ZIP vào kho.
- **Chia sẻ tệp rời.** Tạo ZIP để chuyển riêng. ZIP chỉ chứa sáu tệp của bản chụp. Mã bài và dấu biên nhận cần giữ ở kênh độc lập, chẳng hạn ghi chú theo phiên bản bài đã nộp. Quá trình đóng gói không tự đăng hoặc gửi tệp.

```powershell
$zip = "Bản gửi/P01 lần 1.zip"
& $py -B -X utf8 -m training.submission pack $proof --id $job.id --seal $r.seal --source $work --out $zip
& $py -B -X utf8 -m training.submission check $zip --id $job.id --seal $r.seal
```

## Kiểm bản đã nhận

Từ gốc **bản kho tin cậy đã có sẵn** cùng phiên bản, truyền đường dẫn ZIP hoặc thư mục bản chụp. Không chạy lệnh từ thư mục vừa nhận. Thay hai chuỗi dưới đây bằng mã bài và dấu do người nộp cung cấp riêng. Dùng dấu `seal` của biên nhận cho cả thư mục lẫn ZIP.

```powershell
& $py -B -X utf8 -m training.submission check "Bản gửi/P01 lần 1.zip" --id "MA_BAI_DA_LUU" --seal "DAU_BIEN_NHAN_DA_LUU"
```

Lệnh chỉ đọc dữ liệu, không giải nén ra đĩa, không nhập hoặc chạy `student.py`. Bộ kiểm tính lại tối ưu bằng cách xét tối đa 3⁷ lịch mỗi ca, kiểm công suất, tính lại tổng điểm từ từng lựa chọn đã lưu, kiểm lại dấu đầu vào và đối chiếu toàn bộ biên nhận. Tệp văn bản dùng UTF-8, quy CRLF về LF để có thể chuyển giữa các máy. ZIP chỉ nhận đúng định dạng lệnh `pack` tạo.

Một dấu SHA-256 giữ độc lập giúp phát hiện bản đã đổi sau chấm. Nó không chứng minh danh tính, quyền tác giả hoặc việc chính mã trong hồ sơ sinh ra mọi quyết định. Bộ chấm loại bản trắng và bản mẫu trùng cấu trúc nhưng không nhận diện mọi cách sao chép. Các lỗi lúc gọi hàm và việc sửa đầu vào là ghi nhận của lần chạy cục bộ. Kết quả 30/30 cũng chưa phải chứng minh đúng với mọi kích thước. Khi bảo vệ, yêu cầu giải thích quy nạp, sửa một quy tắc rồi tự chấm lại trên máy người học.

## Tạo lỗi trên bản sao P01

Bài này dùng [mô phỏng P01](../../projects/P01/README.md) nhiều sản phẩm, tách khỏi bài hai kênh. Chạy một lần hoặc dùng lại kết quả tuần 1. Chọn **đúng thư mục con P01** từ đường dẫn lệnh vừa in. Nếu dùng lại kết quả, gán `$clean` bằng đường dẫn đó và bỏ qua năm dòng đầu.

```powershell
$lines = & $py -B -X utf8 lab.py run P01 --profile small --seed 42
$ok = $LASTEXITCODE
$runs = @($lines | Where-Object { $_ -match '^runs[\\/][^\\/]+$' })
if ($ok -ne 0 -or $runs.Count -ne 1) { throw "Chưa xác định được lượt chạy" }
$clean = Join-Path $runs[0] "P01"
& $py -B -X utf8 lab.py audit $clean
if ($LASTEXITCODE -ne 0) { throw "Lượt gốc chưa qua kiểm tra" }
$bad = "runs/Thử lặp khách 01/P01"
& $py -B -X utf8 -m training.submission duplicate $clean --out $bad
if ($LASTEXITCODE -ne 0) { throw "Hãy dùng thư mục đích mới" }
& $py -B -X utf8 lab.py audit $bad
if ($LASTEXITCODE -ne 1) { throw "Bản lỗi chưa bị từ chối đúng cách" }
& $py -B -X utf8 lab.py audit $clean
```

Bản sao thêm đúng một lần lựa chọn đầu tiên vào `solve.json`, giữ nguyên hồ sơ gốc. Tìm `duplicate customer` và `decision fingerprint`. Có thể thấy thêm lỗi ngân sách hoặc tổng điểm. Lệnh cuối phải trở lại mã 0. `lab.py verify` sinh lượt khác nên không dùng để kiểm bản vừa sửa.

## Đối chứng dành cho người dạy

[Bộ kiểm đường dẫn](test_powershell.py) xác nhận hai hướng dẫn dùng cùng khối lệnh và Python xuất đúng JSON tiếng Việt. Trên Windows, bộ kiểm chạy thêm trong PowerShell 5.1 với bốn bảng mã 437, 850, 1252 và 65001. Nó tự tạo bài sai, kiểm lại mã bài, thư mục, dấu của lần chưa đạt và việc khôi phục bảng mã ban đầu.

Chạy sau khi học viên đã nộp. Đây là kiểm thử công cụ và hai bài giả lập, tách biệt với biên nhận của học viên.

```powershell
& $py -B -X utf8 -m pytest -q -p no:cacheprovider training/submission/test_powershell.py tests/test_submission.py tests/test_training.py tests/independent/test_p01.py
```

Trong [ca hai thư mục cùng tên](../../tests/test_submission.py), chương trình tự viết dùng quy hoạch động tiến qua từng khách đạt 30/30 và 5/5 ca thêm. Quy tắc gọi trước chỉ đạt 15/30 nhưng vẫn qua bốn ca tự viết đầu tiên. Ca thứ năm buộc nó chỉ đạt 13 thay vì 21. Bài học cần rút ra là một bộ thử tự chọn có thể bỏ sót đúng kiểu sai mà ta đang tìm. Cùng bộ thử kiểm lại dấu sau sửa, trộn mã bài, tệp thừa, tráo biên nhận và chạy `lab.py audit` trên bản sao lỗi.
