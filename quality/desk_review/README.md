# Kiểm chéo Bàn điều phối qua HTTP và JavaScript

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Kiểm nội bộ mã [dịch vụ](../../desk/service.py), [máy chủ](../../desk/web.py), [mã trang](../../docs/desk/app.js) và [HTML](../../docs/desk/index.html). Phiên này dùng Windows, Python 3.10.7 và Node.js 24.11.1. Đã chạy năm kiểm thử HTTP bằng Python và năm kiểm thử JavaScript, tất cả đều đạt.

## Cách chạy

Từ thư mục gốc trong môi trường đã cài các phụ thuộc của dự án, cần có Node trên PATH để so chéo toàn bộ.

```text
python -B -m pytest -q -p no:cacheprovider quality/desk_review
node --test quality/desk_review/test_client.cjs
```

[Bộ kiểm Python](test_api.py) tự mở máy chủ tạm chỉ trên 127.0.0.1, cổng do hệ điều hành cấp và sổ SQLite riêng mỗi bài thử. Kết thúc bài thử thì dừng máy chủ. Không đọc sổ thật. Các phép cần Node sẽ báo bỏ qua nếu thiếu chương trình. Trong phiên kiểm này không có phép nào bị bỏ qua.

## Những gì đã quan sát

- Hai máy khách HTTP cùng đọc phiên bản 1 của một ca rồi đồng thời gửi hai lựa chọn khác nhau. Một yêu cầu thành công, yêu cầu kia nhận 409. Khi cả hai yêu cầu đã kết thúc, gửi lại lựa chọn thua vẫn nhận 409. Gửi lại đúng khóa và nội dung thắng nhận cùng phiên bản 2, cùng thời điểm chốt và cùng số tiền. Tạo lại với khóa ban đầu trả trạng thái hiện tại của một ca duy nhất.
- Trước chốt, dữ liệu của ca mới không chứa trường quyết toán, nhãn, nguồn hoặc toàn bộ hồ sơ. Bỏ phần kết quả khỏi bản sao của sổ rồi dựng lại trang vẫn cho đúng dữ liệu kế hoạch. Sau khi đã chốt một ca, tạo ca mới cùng tham số bằng khóa khác vẫn chưa trả kết quả. Lịch sử chỉ có siêu dữ liệu, bao gồm lựa chọn nếu đã chốt.
- Đã kiểm một ca loại thêm khách mà không ai rút đồng ý theo tỷ lệ. Khách số 0001 có lịch cũ, bị chặn ở cả sáu lịch mới và không chịu phí hủy. Khi quỹ bằng 0 và cả tám người vắng, đối chứng thắng hòa vẫn là `protect`. Lựa chọn hợp lệ khác của người dùng được tôn trọng. Bỏ hết khách đủ quyền bị trừ 600 đồng mỗi khách có lịch cũ, còn khi toàn bộ khách bị chặn thì điểm bằng 0.
- [Cầu nối Node](bridge.cjs) nhận JSON qua đầu vào chuẩn. Với bốn phản hồi, mỗi phản hồi có sáu phương án, đối chiếu từng mã khách, công việc trước và sau, loại thay đổi và mức phí giữa Python và JavaScript. Bản hiển thị khớp các dòng từ lịch riêng của máy chủ.
- [Kiểm mã trang](test_client.cjs) chạy các hàm chuyển mã, lọc, lập nội dung JSON và CSV tách từ nguồn, dùng giá trị đầu vào và bộ thu văn bản trong bộ nhớ. Kiểm cả hai đầu 0001, 1000, loại trùng, tối đa 100 mã. Ở lượt mẫu 3701 kết hợp, CSV của lịch tính phí khi xếp có 339 dòng khi chọn tất cả. Cộng từng cột khớp phí, giữ chỗ và điểm trước phí. Bộ lọc nhân viên cũ và mới vẫn tìm được việc chuyển người.
- Cả 12 cặp tệp bài tập và kết quả đúng đều qua. Thử toàn bộ 132 cách ghép nhầm giữa các mẫu và thấy bộ kiểm từ chối tất cả. Điều này chỉ chứng minh trên bộ mẫu đã thử.

## Phát hiện và giới hạn

Khi bắt đầu rà, trang gọi mọi khách bị loại thủ công là rút đồng ý, ngay cả khi tỷ lệ rút bằng 0. Trang còn giới hạn ô nhập 500 ký tự trong khi 100 mã bốn chữ số nối bằng dấu phẩy và khoảng trắng cần 598 ký tự. Đã báo nhóm tích hợp. Bản kiểm lại dùng nhãn **Buộc dừng** trong CSV, tách tổng bị chặn khỏi số rút và số loại thêm ở trường hợp tùy chỉnh. Ô nhập đủ chỗ cho 100 mã.

Nhóm tích hợp đã được lưu ý kiểm phiên bản mã khi chuyển từ bài mẫu sang ca chốt trên máy. Dấu đầu vào và dấu các lịch chỉ xác nhận các phần tương ứng. Khi bản phân phối web và máy chủ lệch phiên bản, nên chạy lại bộ ví dụ trước khi phát hành và chỉ chốt sau khi kiểm dữ liệu mới.

Dữ liệu mẫu tĩnh gồm các tệp kết quả công khai, việc ẩn kết quả phục vụ tự luyện. Ai đọc được tệp SQLite trên máy cũng có thể xem dữ liệu mô phỏng. Đây là phép kiểm nghiệp vụ của một ứng dụng cục bộ một người. Hai máy khách mô phỏng tình huống hai tab với cùng mã ca. Phiên này không mở trình duyệt, không kiểm giao diện đồ họa, hộp thoại tải xuống hoặc cách trình duyệt thực gửi tiêu đề HTTP. Không thực hiện kiểm thử xâm nhập.
