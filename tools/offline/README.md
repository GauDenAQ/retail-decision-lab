# Studio ngoại tuyến cho Windows và macOS

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

## Mở bản đã đóng gói

1. Giải nén toàn bộ `Studio-offline.zip` bằng **Extract All** trên Windows hoặc Archive Utility trên macOS. Giữ nguyên các thư mục con.
2. Mở `index.html` bằng trình duyệt hiện đại có bật JavaScript. Không cần cài Python, chạy máy chủ, đăng nhập hay cấp quyền mạng.
3. Chọn **Studio** để tra cứu sáu nghiên cứu. Thay kịch bản và đối chứng, di chuyển trên biểu đồ hoặc chọn hạt trong danh sách. **Tải CSV** xuất 100 lượt đang xem. **Chép kết quả** chỉ chép nội dung đối chiếu. Nếu trình duyệt chặn clipboard, chọn văn bản trong hộp thoại để chép thủ công.
4. Chọn **Xếp ca** để thay ngân sách, kỹ năng hoặc thời lượng. Thử giảm quỹ từ 40 xuống 37 nghìn đồng. Phương án tối ưu đổi từ 385 xuống 380 điểm. Dùng **Xuất JSON** nếu muốn giữ cả hai lịch và kết quả kiểm.

Gói có ba trang HTML tự chứa, 44 tệp bằng chứng riêng, hai tệp dữ liệu tổng hợp, hướng dẫn ngắn và bảng SHA-256. Có thể mở thẳng `studio/index.html` hoặc `studio/sandbox/index.html`. Các liên kết đến tệp JSON có thể mở dưới dạng văn bản hoặc được tải về, tùy thiết lập của trình duyệt.

Hai bài thực hành ba khách và sáu khách tính ngay trên thiết bị. Các bảng còn lại đọc dữ liệu đã lưu, gồm 16 bài ở trang đầu và 1.200 lượt của sáu nghiên cứu trong Studio. Bản này không có bộ giải Python hay tệp quyết định đầy đủ của từng lượt. Đổi kịch bản tra cứu không tạo một lượt nghiên cứu mới. Không mở HTML trực tiếp trong cửa sổ xem trước kho nén nếu muốn chuyển qua lại giữa các trang.

## Tạo và đối chiếu tại gốc kho

Bản dựng dùng thư viện chuẩn Python 3.10 trở lên. Người mở gói không cần Python. Trên Windows có thể thay `python` bằng `.venv/Scripts/python.exe` cho đúng môi trường dự án.

```sh
python -B -m tools.offline.build --out .cache/Studio-offline.zip
python -B -m tools.offline.build --out .cache/Studio-offline.zip --check
python -B -m pytest tools/offline -q -p no:cacheprovider
```

Bộ dựng đọc [trang chính](../../docs/index.html), [Studio](../../docs/studio/index.html) và [bài xếp ca](../../docs/studio/sandbox/index.html). Mã nguồn, bảng kiểu, biểu tượng, hai bộ số liệu và 44 bằng chứng được kiểm dấu trước khi chuyển đổi. Các phép thay dùng mốc văn bản xác định trước. Mốc sai, dữ liệu thiếu hoặc dấu nguồn sai sẽ dừng trước khi thay tệp ZIP. Chỉ định `--check` để so gói có sẵn với bản dựng mới trong bộ nhớ, không ghi đè.

Các trang dùng khối JSON nội tại, JavaScript có dấu kiểm trong chính sách nội dung, CSS nội tại và biểu tượng SVG dạng dữ liệu. Các yêu cầu mạng và gửi biểu mẫu bị chặn. Nút tải chỉ tạo tệp trên thiết bị. Liên kết chuyển trang trỏ thẳng đến `index.html`. Không dùng iframe, trình nạp của bên thứ ba hoặc đường dẫn tuyệt đối trên máy dựng.

Bản nguồn `823b8c0` cho gói 51 tệp, 481.154 byte. SHA-256 của gói được kiểm trong môi trường dự án là `5eb910d997493efabcd0b36fe6ca28fe91ff9111bf39a015a590cd20933b8ce5`. Tên tệp, thứ tự, thời gian và quyền trong kho được cố định. Các nguồn UTF-8 được chuẩn hóa xuống dòng LF. Kết quả nén có thể khác giữa các phiên bản zlib, nên so từng dòng `SHA256SUMS.txt` khi chuyển môi trường dựng. Dấu trong ZIP giúp phát hiện thay đổi nội dung nếu đối chiếu với nguồn tin cậy, không thay thế chữ ký phát hành.

[36 kiểm thử](test_portable.py) gồm đổi nguồn, đổi tệp nén, đường dẫn sai, dữ liệu kèm không khớp, mã thực thi sai dấu và kiểm dựng lại cùng byte. Ba ca có Node chạy JavaScript từ chính HTML đã tạo với mô phỏng giao diện tối thiểu. Chúng đi qua 44 cấu hình, các lựa chọn đối chứng ở 16 bài, 2.400 lần tra cứu trong Studio và các tình huống xếp ca. Khi máy dựng thiếu Node thì ba ca này bị bỏ qua có thông báo. Bộ kiểm chưa thay thế việc mở thực tế trên từng hệ điều hành, thử chính sách clipboard, tải tệp và rà bố cục.

## Khi thay đổi nguồn hoặc thêm trang

1. Kiểm lại các tệp gốc, kết quả thí nghiệm và quyền đóng gói. Giữ riêng thư mục bằng chứng của lần phát hành cũ. Không tự chấp nhận dấu mới chỉ để vượt lỗi.
2. Với trang mới, khai báo đường dẫn cụ thể trong `LOCK` và `PAGES` của [build.py](build.py). Cập nhật `source_bundle` nếu mở rộng vùng đọc. Thêm quy tắc chuyển đổi trong `labels` và `page`, tên tệp dữ liệu, các liên kết và kiểm tra ở `route` và `verify_pages`. Bộ dựng mặc định từ chối tệp thừa trong `studio/` và `evidence/`.
3. Chạy `python -B -m tools.offline.build --source-hashes`. Lệnh chỉ in dấu đề xuất, không tự sửa khóa. Đối chiếu từng thay đổi rồi cập nhật `LOCK`, `RECORDS` và `REVISION`. `RECORDS` là SHA-256 của bảng tên tệp và dấu SHA-256 từng tệp chi tiết, mã hóa JSON theo thứ tự khóa tăng dần.
4. Sửa các mốc chuyển đổi nếu nguồn khác, bổ sung ca kiểm cho trang mới rồi chạy ba lệnh trên. Giải nén vào một thư mục khác, ngắt kết nối mạng và kiểm trực quan cả ba luồng hoặc mọi trang mới đã thêm. Cập nhật số tệp, dung lượng, dấu ZIP và giới hạn trong tài liệu theo kết quả thực tế.

## Bản bốn trang v2.1

Chạy `python -m tools.portable_adaptive --out .cache/Lab-offline-v2.1.zip` rồi lặp lại với `--check` để so với bản dựng mới. Dùng lệnh này cho bản có mục Độ bền trong Studio. Nó thêm trang tương tác, CSV và JSON vào gói ba trang. Dữ liệu được nhúng sẵn, không có yêu cầu mạng tự động. Chỉ cần mạng để mở tài liệu ngoài hoặc địa chỉ chia sẻ. Trước khi mở, kiểm dấu SHA-256 của toàn gói với danh sách từ bản phát hành. Danh sách bên trong chỉ giúp phát hiện hỏng tệp sau khi giải nén.
