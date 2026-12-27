# Retail Decision Lab v2.7.0 · Học ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Mở và học

Giải nén **toàn bộ** `Lab-offline-v2.7.0.zip` rồi mở `index.html` bằng trình duyệt hiện đại có JavaScript. Không cần máy chủ, tài khoản, Python hay Node để học. Không nhập thông tin khách thật. Nhấn biểu trưng ở đầu mỗi phần để về trang học. Lưu bài trước khi rời trang.

| Điểm vào trong ZIP | Câu hỏi thực hành |
|---|---|
| `catalog/index.html` | Trong 16 đề tài của v2.4.1, tìm P09. Vì sao đổi đối chứng khiến chênh lệch trung bình đổi dấu? |
| `scheduling/index.html#open` | Lấy 1.401.095 trừ 1.400.954. Khoảng 141 đồng cho biết gì về phần dự báo còn có thể cải thiện? Thử giảm quỹ về 0 rồi kiểm tra lịch đang xem. |
| `stress/index.html` | Giữ tỷ lệ trả phí, đổi nhóm khách ở P02. Kiểm phí bù vốn ở P03. Đổi mục tiêu theo bó ở P13. So với `stress/summary.json`. |
| `practice/index.html` | Làm P05–P16, kiểm 62 ô tính. P08, P09, P10, P13 yêu cầu khóa quyết định trước khi mở dữ kiện mới. Lưu từng bài dưới dạng văn bản UTF-8. |

P01 chỉ xem ba hồ sơ mẫu, thử sức chứa và tác động của việc đổi một khách. Gói không chạy bộ giải. Các lệnh minh họa đòi hỏi bản mã nguồn có môi trường riêng. Nghiên cứu độ nhạy sử dụng mẫu phát triển ở P02, P03 và mẫu đánh giá riêng ở P13. Chỉ so sánh trong cùng bài, cùng kỳ và đơn vị. Đáp án nằm sẵn trong mã trang để học tại chỗ. Lập luận do người học tự đối chiếu.

## Dựng và kiểm từ thư mục gốc kho mã

Yêu cầu Python 3.10 trở lên và Node.js có ICU tiếng Việt để kiểm thử. Không cần thư viện bên ngoài. Dùng ổ đĩa hỗ trợ liên kết cứng để tạo ZIP bằng thao tác không ghi đè. Thư mục đích nằm ngoài `docs/`. Khi tệp đích đã có, trình dựng chỉ kiểm và giữ nguyên. Cờ `--check` cũng từ chối nếu tệp chưa tồn tại.

```powershell
$env:PYTHON = (Resolve-Path .venv/Scripts/python.exe).Path
$zip = ".cache/Lab-offline-v2.7.0.zip"
& $env:PYTHON -B -S -m tools.portable_course --out $zip
& $env:PYTHON -B -S -m tools.portable_course --out $zip --check
& $env:PYTHON -B -S -m unittest -v tools.portable_course.test_course
$env:RDL_COURSE_ZIP = (Resolve-Path $zip).Path
node --test tools/portable_course/test_zip.cjs
```

Dùng cùng `--check` và biến `RDL_COURSE_ZIP` trỏ tới bản đã tải để đối chiếu gói từ nơi khác. Có thể dùng `PYTHON=python3 RDL_COURSE_ZIP=.cache/Lab-offline-v2.7.0.zip node --test tools/portable_course/test_zip.cjs` trên Linux và macOS. Khi thiếu biến ZIP, Node dùng bản dựng trong bộ nhớ. Bộ thử chỉ thực thi JavaScript sau khi so toàn bộ byte ZIP với bản dựng từ nguồn đã khóa. Không chạy mã từ gói chưa xác định nguồn.

## Cách kiểm và tái lập

- [source.py](source.py) kiểm dấu các trang và dữ liệu nguồn sau khi chuẩn hóa CRLF sang LF. Đặc biệt, dữ liệu nhúng của phần độ nhạy phải trùng [bảng đã đối chiếu](../../quality/stress_release/summary.json). Trang đầu lấy điểm, cận và chênh lệch từ chính mẫu P01 có mốc tìm bằng 0.
- [build.py](build.py) gọi [trình dựng 2.4.1](../portable_catalog/README.md) rồi kiểm dấu bảng kê cũ `10efa14f7b97205735657f0b1d67f80d7d28eadce70d7543837ddd7d2a80a832`. Trong `catalog/` giữ 74 tệp nguyên vẹn, gồm `portfolio.csv` có BOM và 336 dòng CRLF tính cả dòng tên cột. Chỉ liên kết biểu trưng ở `catalog/index.html` và `catalog/SHA256SUMS.txt` thay đổi. Đảo thay đổi đó phải phục hồi đúng bảng kê cũ. Gói cũ trên đĩa được giữ nguyên.
- [pages.py](pages.py) nhúng CSS, dữ liệu, biểu tượng và mã đã duyệt vào từng trang mới. Loại cả thao tác gọi dịch vụ và nút chạy máy ở P01. Liên kết nguồn học được đổi thành đường dẫn tra cứu dạng chữ. Không đóng gói toàn bộ mã dự án, hồ sơ quyết định thô, Word hay slide. Các liên kết cục bộ phải trỏ đúng tệp và đích. CSP chặn kết nối và chỉ cho phép khối JavaScript khớp SHA-256.
- [test_course.py](test_course.py) thử thay nguồn, dữ liệu, phiên bản, CSP, URL, tệp nén và tình huống có tiến trình khác vừa tạo tệp đích. [test_zip.cjs](test_zip.cjs) đọc lại mã và dữ liệu từ ZIP, kiểm bảng kê, liên kết, hoạt động bốn phần và nội dung bài lưu. Bộ thử dùng DOM mô phỏng. Cần kiểm bố cục, quyền sao chép và lưu tệp bằng trình duyệt thực khi đổi giao diện.

## Dấu bản dựng tham chiếu

Bản dựng Python 3.10.7 trên Windows có 83 tệp, gồm 12 trang HTML, tổng ZIP 1.917.231 byte. SHA-256 của ZIP là `3e98176210c877f269572461632d28ce45682766d2a777d00557cd2f277f62ba`. SHA-256 của tệp `SHA256SUMS.txt` ở gốc là `78ff4347c40a8cdce0982d853780a9425c2dd988d83840a144fd4e1f73892885`. Bảng này liệt kê từng tệp còn lại. Bảng trong `catalog/` chỉ áp dụng cho phần danh mục. Cần đối chiếu thêm dấu ZIP với kênh phát hành tin cậy.

Trình dựng cố định thứ tự, mốc thời gian, quyền tệp và mức nén. Thư viện nén khác có thể tạo byte khác dù dữ liệu sau giải nén trùng. Cờ `--check` kiểm cả byte nén và siêu dữ liệu. Nếu nguồn thay đổi, cần đọc thay đổi, đối chiếu số liệu và điều hướng, kiểm lại nội dung trước khi cập nhật riêng các dấu. Không tự động chấp nhận tệp lạ hoặc thay bảng kê ngay trong lần kiểm.
