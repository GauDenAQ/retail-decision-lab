# Retail Decision Lab v2.7.0 · Học ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Mở và học

Giải nén **toàn bộ** `Lab-offline-v2.7.0.zip` rồi mở `index.html` bằng trình duyệt hiện đại có JavaScript. Không cần máy chủ, tài khoản, Python hay Node để học. Không nhập thông tin khách thật. Nhấn biểu trưng ở đầu mỗi phần để về trang học. Lưu bài trước khi rời trang.

| Điểm vào trong ZIP | Câu hỏi thực hành |
|---|---|
| `catalog/index.html` | Trong 16 đề tài, tìm P09. Vì sao đổi đối chứng khiến chênh lệch trung bình đổi dấu? |
| `catalog/index.html#lab` | So sánh đề xuất với quy tắc gốc và cách khác tốt nhất của từng lượt. Những bài nào đổi dấu? |
| `catalog/index.html#P04` | Thử tăng vốn và hệ số PD khi chấm. Vì sao lúc chốt không vi phạm mà sau đó vẫn có thể vượt trần? |
| `scheduling/index.html#open` | Lấy 1.401.095 trừ 1.400.954. Khoảng 141 đồng cho biết gì về phần dự báo còn có thể cải thiện? Thử giảm quỹ về 0 rồi kiểm tra lịch đang xem. |
| `stress/index.html` | Giữ tỷ lệ trả phí, đổi nhóm khách ở P02. Kiểm phí bù vốn ở P03. Đổi mục tiêu theo bó ở P13. So với `stress/summary.json`. |
| `practice/index.html` | Làm P05–P16, kiểm 62 ô tính. P08, P09, P10, P13 yêu cầu khóa quyết định trước khi mở dữ kiện mới. Lưu từng bài dưới dạng văn bản UTF-8. |

P01 chỉ xem ba hồ sơ mẫu, thử sức chứa và tác động của việc đổi một khách. Gói không chạy bộ giải. Các lệnh minh họa đòi hỏi bản mã nguồn có môi trường riêng. Nghiên cứu độ nhạy sử dụng mẫu phát triển ở P02, P03 và mẫu đánh giá riêng ở P13. Chỉ so sánh trong cùng bài, cùng kỳ và đơn vị. Đáp án nằm sẵn trong mã trang để học tại chỗ. Lập luận do người học tự đối chiếu.

## Đọc đúng hai đối chứng và hai thời điểm ở P04

Trong **Thử nghiệm**, mỗi hiệu bằng điểm đề xuất trừ điểm của cách đang so sánh. Cột thứ nhất luôn dùng quy tắc gốc. Cột thứ hai chọn cách có điểm cao nhất trong các cách còn lại của chính lượt đã chấm, kể cả quy tắc gốc. Hai cách có thể trùng nhau. Đây là so sánh sau quan sát. Trong **Đề tài**, đối chứng mạnh nhất được chọn theo trung bình nhiều hạt. Không trộn hai phép so sánh.

Mở P04 từ trang học. Hai hàng sau lấy từ `catalog/evidence/P043.json` và `catalog/evidence/P048.json`. Mọi khoản tiền và hiệu điểm đều tính bằng nghìn đồng trong 12 tháng cho 1.000 hồ sơ, trừ cột vốn trên hồ sơ. Tính hiệu trước khi làm tròn.

| Vốn trên hồ sơ (nghìn đồng) | Hệ số PD khi chấm | So với gốc (Theo bảng bậc) | So với cách khác tốt nhất (Lợi ích trên vốn) | Vi phạm khi chốt | Vượt trần tổn thất sau biến động | Vượt trần vốn sau biến động |
|---:|---:|---:|---:|---:|---:|---:|
| 55 | 1 | +3.172,64 | −2,28 | 0 | 0 | 0 |
| 125 | 4 | +4.166,40 | +45,58 | 0 | 12.272,41 | 0 |

Chọn 125 và 4, nhấn **Xem kết quả**. Trần tổn thất bằng 5 × 1.000 = 5.000. Tổn thất mô phỏng sau biến động bằng 17.272,414993… nên phần vượt bằng 12.272,41. Trần vốn bằng 125.000, cao hơn mức vốn sử dụng 76.772,07. Số vi phạm chỉ phản ánh ràng buộc khi lập phương án. Nhấn **Đặt lại** để đối chiếu cấu hình mặc định. Đây là hai cấu hình minh họa cùng đổi hai tham số, chưa tách riêng tác động của từng tham số.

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
- [build.py](build.py) gọi [trình dựng 2.4.1](../portable_catalog/README.md) rồi kiểm dấu bảng kê cũ `10efa14f7b97205735657f0b1d67f80d7d28eadce70d7543837ddd7d2a80a832`. Trong `catalog/` giữ 74 tệp nguyên vẹn, gồm `portfolio.csv` có BOM và 336 dòng CRLF tính cả dòng tên cột. `catalog/classic.html` vẫn là giao diện cũ chỉ so với gốc. Gói cũ trên đĩa được giữ nguyên.
- Hai tệp thay đổi trong danh mục là `index.html` và `SHA256SUMS.txt`. Trang mới đổi tiêu đề phiên bản, liên kết về trang học và dùng [phép chuyển chung với web](../offline/lab_variants.py) trên đúng một khối JavaScript thực thi. Mỗi chiều đều kiểm CSP cũ, kiểm mã SHA-256 toàn khối trước và sau khi chuyển, thay đúng một chính sách CSP bằng chính sách tính lại. Phải đảo được về đúng từng byte trang cũ và bảng kê cũ. Các khối dữ liệu JSON nhúng được giữ nguyên.
- [pages.py](pages.py) nhúng CSS, dữ liệu, biểu tượng và mã đã duyệt vào từng trang mới. Loại cả thao tác gọi dịch vụ và nút chạy máy ở P01. Liên kết nguồn học được đổi thành đường dẫn tra cứu dạng chữ. Không đóng gói toàn bộ mã dự án, hồ sơ quyết định thô, Word hay slide. Các liên kết cục bộ phải trỏ đúng tệp và đích. CSP chặn kết nối và chỉ cho phép khối JavaScript khớp SHA-256.
- [test_course.py](test_course.py) thử thay nguồn, dữ liệu, phiên bản, CSP, URL, tệp nén và tình huống có tiến trình khác vừa tạo tệp đích. Kể cả khi tính lại cả CSP và hai bảng kê, thay phép tính hoặc quay về JavaScript cũ vẫn phải bị từ chối. Kiểm độc lập phần vượt theo từng loại trần ở cả 9 cấu hình P04.
- [test_zip.cjs](test_zip.cjs) đọc lại mã và dữ liệu từ ZIP, kiểm bảng kê, liên kết, hoạt động bốn phần và nội dung bài lưu. Hai hiệu trên 12 dòng và 44 cấu hình được tính lại từ điểm từng phương pháp trong tệp bằng chứng. Kiểm nhãn đối chứng, thay tham số và đặt lại P04. Bộ thử dùng DOM mô phỏng. Cần kiểm bố cục, quyền sao chép và lưu tệp bằng trình duyệt thực khi đổi giao diện.

## Dấu bản dựng tham chiếu

Bản dựng Python 3.10.7 trên Windows có 83 tệp, gồm 12 trang HTML và 20 khối JavaScript thực thi. ZIP v2.7.0 dài 1.917.951 byte. Đã kiểm bằng 12 ca Python và 7 ca Node.js 24.11.1. Khi hoàn nguyên phần danh mục, ZIP v2.4.1 có đúng 1.806.491 byte, khớp từng byte với bản dựng riêng của phiên bản đó.

| Tệp | SHA-256 |
|---|---|
| ZIP v2.7.0 | `e2dddae42d87f268ce1b0688a02b9c61ea3f37e2163981428c2bf13a43a3afe0` |
| `SHA256SUMS.txt` ở gốc | `13b9f321bce52481a8e1a1f3dfdae091d6c5fca69dfa273825ac36e394e20915` |
| `catalog/SHA256SUMS.txt` | `37e28f20988a67656ace933303a1e32c2afcfa575447047db4b0621d28b4fb59` |
| `catalog/index.html` | `63a26cbeeb06e80fe53b570aae997b56ec3a9d9ecaa88027ef1afd21fb11a271` |
| ZIP v2.4.1 | `760c50498f52a23650a6f5abda4f20b12ed8360e0a3ee290edaa59b51733401a` |

Bảng ở gốc liệt kê từng tệp còn lại. Bảng trong `catalog/` chỉ áp dụng cho phần danh mục. Cần đối chiếu thêm dấu ZIP với kênh phát hành tin cậy.

Trình dựng cố định thứ tự, mốc thời gian, quyền tệp và mức nén. Thư viện nén khác có thể tạo byte khác dù dữ liệu sau giải nén trùng. Cờ `--check` kiểm cả byte nén và siêu dữ liệu. Nếu nguồn thay đổi, cần đọc thay đổi, đối chiếu số liệu và điều hướng, kiểm lại nội dung trước khi cập nhật riêng các dấu. Không tự động chấp nhận tệp lạ hoặc thay bảng kê ngay trong lần kiểm.
