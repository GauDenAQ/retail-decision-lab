# Chuyên đề 01 · Bộ học ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Người học** chỉ cần giải nén toàn bộ và mở `index.html` ở cấp ngoài cùng bằng trình duyệt có JavaScript. Giữ nguyên các thư mục con. Có thể ngắt mạng trước khi mở. Không cần cài Python, Node hay chương trình đọc Office.

**Người đóng gói** dùng Python 3.10 trở lên từ thư mục gốc của kho mã. Các lệnh dưới đây chỉ sử dụng thư viện chuẩn. Bản có đủ sáu chuyên đề dùng cờ `--with-scale` khi tạo và kiểm.

```sh
python -B -S -X utf8 -m tools.portable_studies --with-scale --out .cache/Chuyen-de-01.zip
python -B -S -X utf8 -m tools.portable_studies --with-scale --out .cache/Chuyen-de-01.zip --check
```

Nếu chỉ cần năm chuyên đề hoặc bản nguồn chưa ghép `docs/scale/`, dùng tên khác và bỏ cờ ở cả hai lệnh.

```sh
python -B -S -X utf8 -m tools.portable_studies --out .cache/Chuyen-de-01-5.zip
python -B -S -X utf8 -m tools.portable_studies --out .cache/Chuyen-de-01-5.zip --check
```

Dùng một thư mục ghi được trên ổ đĩa hỗ trợ liên kết cứng, ví dụ NTFS. Công cụ kiểm tệp tạm trước khi tạo tên đích. Nếu tên đích đã tồn tại, công cụ chỉ kiểm và trả lỗi khi khác. `--check` không tạo tệp. Mã thoát 0 đi kèm `verified=true`. Kết quả có danh sách chuyên đề, cờ `p07_note`, số trang, dung lượng và hai mã SHA-256.

## Một buổi học ngắn

1. Ở mục lục, mở **Điều phối tiếp quỹ ATM**. Giữ nguyên kỳ 1, đường cầu giảm rồi bật tăng và lịch A. Vì sao cả mạng phục vụ 11.453/11.683 bó mà máy 65 chỉ đạt 57/77? Tìm bốn máy khác dưới 90%. Đọc mốc mà người lập lịch còn có thể can thiệp trước khi xem cận tính với nhu cầu tương lai.
2. Quay lại **Mục lục chuyên đề**. Chọn **Đổi người giữa ca**, chuyển giữa hai ca chậm dùng cùng lịch. Đối chiếu dấu quyết định và điểm sau khi có thời lượng thực hiện. Tải cặp JSON để giữ ví dụ. Mức phí giả định trong giao diện không sửa điểm gốc trong tệp.
3. Sang **Định giá một lần lỡ hẹn**. Ghi dự đoán trước khi chốt lịch. Đổi phí và tìm thời điểm lời khuyên đổi dấu. Bảng tương tác chỉ dùng mẫu phát triển. Ghi chú về phép kiểm riêng trên 1.024 ca có khi `p07_note=true`.
4. Mở **Bộ học v2.7**, chọn bài tự luyện, tải phần trả lời rồi dùng liên kết ở đầu trang để quay lại từng cấp. Trình duyệt không tự lưu tiến độ.

## Giới hạn của từng phần

| Phần | Dữ liệu trong gói | Cách đọc |
|---|---|---|
| Bộ nền v2.7.0 | 16 đề tài, lịch liên hệ, ba nghiên cứu độ nhạy, 12 bài tự luyện | Dùng lại [bộ gốc](../portable_course/README.md) với một đường về mới. Các bài tính JavaScript nhỏ vẫn chạy trên máy. |
| P13 tiếp quỹ | 32 kỳ phát triển × 3 đường cầu × 23 lịch, mỗi kỳ 180 máy × 14 ngày | Ba đường cầu dùng chung kỳ. Bốn kỳ đầu từng góp phần chọn phương pháp. Tỷ lệ mạng là tỷ số tổng số bó. |
| P07 đổi người | 12 ca mẫu × 4 lịch | Hai ca chậm cùng đầu vào có thể khác điểm sau khi chấm. Không có nút hay mã gọi bộ giải tại máy. |
| P07 giữ hẹn | 30 hạt phát triển, ba tín hiệu và bốn tình huống cho mỗi hạt | Nếu có phần tóm tắt 1.024 ca thiếu người, đó là nghiên cứu đăng ký dùng hạt khác. Không cộng hai nhóm. |
| P09 chia ca | 20 ngày phát triển, năm tình huống, ba lịch | Trọng số chỉ thay phép tính bình quân. |
| P04 dự phòng | 10 danh mục diễn tập, bảng tổng hợp riêng của 1.000 danh mục xác nhận | Tách điều kiện rủi ro khỏi điều kiện về điểm quy đổi. |
| P01 thử tải khi bật | Mẫu chính 30 lần trên 100.000 hồ sơ. Mẫu lồng 3 lần trên 1 triệu và 1 lần trên 10 triệu | Chỉ lưu bảng tóm tắt. Khoảng cách tới cận và mức tăng giá trị dự báo là hai chỉ tiêu khác nhau. |

Các phần chuyên đề tự tính lại chỉ tiêu hoặc điểm trên lịch đã lưu. Không tạo lịch tối ưu mới. Kết quả ẩn trước khi chốt trong P07 nằm sẵn trong HTML, phù hợp cho tự học. Gói chỉ kèm dữ liệu phục vụ trang học, không chứa báo cáo, dữ liệu cấp khách của thử tải, môi trường Python hay toàn bộ hồ sơ nghiên cứu. Những đường dẫn mã nguồn trong bài là tài liệu tra cứu khi người học có bản sao kho mã.


## Kiểm thử tại kho nguồn

Python kiểm cả ca sửa bảng SHA, thêm tệp, trộn kỳ P13, sửa số phục vụ, bỏ nhãn, đổi mã chạy và đích quay lại. Nhóm thử ZIP dùng cả đường dẫn có dấu và khoảng trắng.

```sh
python -B -S -X utf8 -m unittest -v tools.portable_studies.test_studies
```

Có thể chạy cùng bộ thử bằng `python -B -m pytest -q tools/portable_studies` khi đã có pytest. Node dùng thư viện chuẩn. Trong PowerShell, chạy sau khi đã dựng ZIP bằng các lệnh ở trên.

```powershell
$env:RDL_STUDIES_ZIP = '.cache/Chuyen-de-01.zip'
$env:RDL_STUDIES_SCALE = '1'
node --test tools/portable_studies/test_zip.cjs
$env:RDL_STUDIES_ZIP = '.cache/Chuyen-de-01-5.zip'
$env:RDL_STUDIES_SCALE = '0'
node --test tools/portable_studies/test_zip.cjs
```

Với shell POSIX, đặt `RDL_STUDIES_ZIP=.cache/Chuyen-de-01.zip RDL_STUDIES_SCALE=1` trước lệnh Node. Biến `PYTHON` có thể trỏ tới trình thông dịch đã dùng để đóng ZIP. Nếu không đặt `RDL_STUDIES_ZIP`, trình thử tạo bản tương ứng trong bộ nhớ.

Node đọc thành viên từ chính tệp nén đã qua kiểm dấu. Bộ thử kiểm ba danh sách SHA, mọi liên kết tĩnh, khối JavaScript và chính sách tài nguyên. Máy ảo JavaScript nạp các trang chuyên đề trong mô hình DOM tối giản để đổi kỳ, thử ngưỡng, chốt hẹn, đối chiếu điểm và kiểm nội dung tải xuống. Mã của trang P13 đọc đủ 2.208 lịch trong 32 kỳ. Kết quả này kiểm hoạt động của gói, chưa kiểm trực quan kích thước, màu sắc, bố cục hoặc hộp thoại tải tệp trên trình duyệt thật.

## Đối chiếu gói đã dựng

Bảng dưới ghi nhận kết quả kiểm cục bộ sau khi phân biệt tiền khách rút được với tiền nạp vào máy trên P13, kèm ghi chú kiểm định riêng P07, Python 3.10.7, zlib 1.2.12 và Node 24.11.1. Cả hai lệnh tạo, kiểm lại và hai lượt kiểm Node đều trả mã 0. Python chạy 10 phép thử. Bản sáu chuyên đề có 7 kiểm thử Node, bản năm chuyên đề có 6.

| Bản | Tệp | Trang HTML | Số byte | SHA-256 của ZIP |
|---|---:|---:|---:|---|
| 6 chuyên đề | 93 | 19 | 4.583.401 | `3b2964fc67b5c72282ec9a6c5a6a33d1bbf1bfe3e070df2eff9dab923b67ee6f` |
| 5 chuyên đề | 91 | 18 | 4.531.731 | `4725bc952b337ce15223ad468a659107e1abfa26c09e8fec8ddc87cd0d314862` |

Để kiểm bản gốc của đợt phát hành trước, dùng [nguồn và bảng dấu tại v2.11.0](https://github.com/GauDenAQ/retail-decision-lab/tree/v2.11.0/tools/portable_studies). Hai bản giữ nguyên số liệu P13, cách ghi nhãn khác nhau.

Để đối chiếu trước khi mở trên Windows, dùng `Get-FileHash -Algorithm SHA256 -LiteralPath .cache/Chuyen-de-01.zip`. Trên macOS dùng `shasum -a 256 .cache/Chuyen-de-01.zip`. So với dấu được chuyển qua kênh tin cậy. Danh sách dấu nằm trong chính ZIP giúp phát hiện lỗi sao chép, chưa chứng minh nguồn phát hành.

Bộ dựng dùng thứ tự tệp cố định, thời điểm 1980-01-01 và nén DEFLATE mức 9. `--check` dựng lại từ nguồn và đòi hỏi khớp cả byte nén, tên, thứ tự, siêu dữ liệu và nội dung từng tệp. Khác phiên bản thư viện nén có thể tạo ZIP khác byte. Đối chiếu nội dung độc lập với cách nén bằng SHA-256 của `SHA256SUMS.txt` ở cấp ngoài.

| Bản có ghi chú P07 | SHA-256 của `SHA256SUMS.txt` |
|---|---|
| 6 chuyên đề | `efae1d78b26d7a0eab3233e3d41348a2acdcb8730f0ffa15a280a580da3b432c` |
| 5 chuyên đề | `4f190c89a90cce1bdf3d73f007f72cc4a53d3bb4106b3ce0df2e91ffbf47bd32` |


## Cấu trúc và cập nhật

- `sources.py` đọc đúng danh sách tệp trong `docs/` của chính kho này. Mỗi chuyên đề có dấu riêng, tính sau khi chuẩn hóa CRLF về LF. Chuyên đề thử tải chỉ được đọc khi bật `--with-scale`. Thiếu nguồn, sai phiên bản hoặc liên kết tượng trưng khiến công cụ từ chối.
- `pages.py` nhúng CSS, các khối mã và số liệu. P13 lưu 32 kỳ JSON trong trang, chỉ phân tích kỳ đang chọn. Do đó tệp P13 sau giải nén khoảng 14,2 MB. Định danh không gian tên SVG dùng để vẽ hình không tạo kết nối. P07 đã gỡ cả giao diện lẫn nhánh gọi máy chủ. Các nút điều hướng luôn trỏ tới tệp cụ thể.
- `build.py` gọi bộ dựng v2.7.0 gốc. Bên trong `course/`, chỉ trang đầu và danh sách dấu thay đổi. Khi kiểm, công cụ đảo thay đổi trên trang đầu, đối chiếu SHA-256 danh sách tệp gốc và chạy lại bộ kiểm v2.7.0. Nhánh có tóm tắt P07 và nhánh trước tóm tắt có các dấu khác nhau. Chúng không dùng chung dấu với bản thêm P01.
- Khi có nguồn mới, rà thay đổi trong từng tệp, danh mục, lời giải và đường dẫn trước khi cập nhật dấu. Từ gốc kho, xem dấu nguồn chuẩn hóa bằng `python -B -S -c "from tools.portable_studies import sources as s; print(s.sha256(s.manifest(s.read('refill'))).hexdigest())"`. Đổi tên chuyên đề cho phù hợp.
- Sau khi rà nguồn và chuyển đổi, có thể xem dấu nội dung ứng viên sáu chuyên đề bằng `python -B -S -c "from tools.portable_studies import build as b; print(b.digest(b.compose(True)[b.SUMS]))"`. Chỉ sửa `INVENTORIES` khi đã rà khác biệt, rồi chạy toàn bộ bộ kiểm và mở thử gói trên máy ngoại tuyến. Không lấy dấu từ tệp chưa xác minh để làm chuẩn.
- Nếu cần đổi giao diện hoặc số liệu, sửa nguồn tương ứng và dựng một bộ mới. Không sửa tay tệp HTML đã giải nén rồi đóng lại dưới cùng dấu.
