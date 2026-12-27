# RDL-50 · Mốc chuyển công việc

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Kiểm dữ liệu thử và dữ liệu công bố

Từ thư mục gốc, dùng Node 24 và môi trường Python của dự án.

```powershell
node --test quality/adaptive_ui/test_model.cjs
.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider quality/adaptive_ui -q
.venv/Scripts/python.exe -B -m quality.adaptive_ui.preview --port 8817
```

Hai lệnh đầu trả mã 0. Có 17 nhóm kiểm tra Node và 4 kiểm tra pytest, trong đó pytest gọi lại bộ Node. Không cộng hai số thành số ca độc lập. [Bộ sinh](fixture.py) tạo bảng 8.700 dòng trong bộ nhớ, xáo thứ tự và dùng công thức độc lập của [nhóm kiểm thống kê](../adaptive/README.md). Các hạt tự tạo tuần tự và mọi điểm ở đây chỉ dùng để thử giao diện. Riêng ca cuối dựng trang ngoại tuyến từ dữ liệu đã công bố, kiểm dấu xác thực mã, chạy hai đoạn JavaScript với DOM giả lập, thử P04 và kiểm liên kết chia sẻ.

Lệnh cuối phục vụ bản thử tại [localhost](http://127.0.0.1:8817/adaptive/), chỉ trên máy hiện tại. Dừng bằng Ctrl+C. Có dải cảnh báo riêng. Máy chủ chỉ trả các tệp của trang, biểu tượng và hai tệp thử trong bộ nhớ. Điều hướng sang Studio phải kiểm trên trang đầy đủ. Không đưa máy chủ thử vào dịch vụ công khai. Khi phát hành, chỉ cần bốn tệp [trang](../../docs/adaptive/index.html), [kiểu](../../docs/adaptive/adaptive.css), [tính toán](../../docs/adaptive/model.js), [tương tác](../../docs/adaptive/app.js) cùng hai tệp công bố do Leader cung cấp trong cùng thư mục web. Biểu tượng dùng lại từ thư mục cha.

## Phạm vi

- Kiểm đủ 5 nghiên cứu, 100 hạt riêng cho mỗi nghiên cứu, 3 tình huống mỗi hạt và đủ đối chứng. Dùng cấu trúc CSV đơn giản do bộ điều phối xuất. Kiểm định chỉ hiển thị khi chọn tham chiếu chính, chia đều trọng số và chọn trung bình. Chế độ hai cực tiểu luôn lấy tất cả tình huống, kể cả khi một trọng số đang bằng 0.
- Tỷ trọng dùng 300 phần nguyên, mặc định 100 phần mỗi tình huống. Hai tỷ trọng còn lại tự chia phần dư theo tỷ lệ cũ. Nếu cả hai đang bằng 0, chia đôi phần dư. Làm tròn riêng phần hiển thị. Mỗi dòng xuất lựa chọn có đủ trọng số, điểm gốc của hai phương án, ba hiệu, hiệu có trọng số, hiệu hai cực tiểu, hiệu nhỏ nhất, đơn vị và cảnh báo.
- Kiểm tra thay dữ liệu, đổi vai trò, thiếu hạt, điểm không hữu hạn, tệp sai phiên bản, xác suất suy biến và 900 điểm phân phối t đối chiếu SciPy. SHA-256 dùng Web Crypto khi trình duyệt hỗ trợ, thường trên HTTPS hoặc localhost. Trang hiển thị tình trạng kiểm tra trong phần dữ liệu nguồn. Kiểm tra phía trình duyệt chỉ bổ sung cho bộ kiểm phía công bố. Không dùng để chứng nhận từng quyết định hay xác thực chữ ký.
- Với P04, kiểm một trường hợp không vi phạm khi lập kế hoạch nhưng có vượt vốn tổng sau biến động. Đối chiếu điểm với thu ròng trừ phí giữ chỗ và phần vượt. Với P13, cả hai phương án đều âm chi phí, vẫn có tình huống tiết kiệm và tình huống tốn thêm. Kiểm đủ phí chuyến, tồn, thiếu cầu, hụt cuối kỳ và không coi điểm âm là lỗ kinh doanh.
- Sau RDL-55, các lệnh tái lập dùng `python -m workbench.revision run`. Bảng CSV không chứa hành động từng hạt. Các chỉ báo vận hành lấy từ trường `scenarios.*.indicators` trong báo cáo. Dùng bản ghi gốc hoặc lệnh tái lập để xem chi tiết. Dữ liệu thiếu hoặc lỗi không được thay bằng số ví dụ.

## Kiểm trực quan trên máy phát triển

Trên máy chủ cục bộ của Studio, kiểm giao diện máy tính và khung 390 × 844, chuyển đủ năm nghiên cứu, chọn riêng đảo chiều, so hiệu hai cực tiểu P04 và kích hoạt xuất CSV lựa chọn. Dữ liệu P04 cho thấy 43 lần vượt vốn sau dịch chuyển so với 76 lần ở đệm cố định 5%. Kiểm tra Node dùng mô hình DOM tối thiểu. Trình duyệt kiểm thử không cho mở trực tiếp tệp ngoại tuyến nên chưa xác nhận bố cục qua giao thức file.

Trong lúc thay đổi một thanh bằng bàn phím hoặc chuột, giao diện giữ tỷ lệ ban đầu của hai phần còn lại trước khi làm tròn. Bản cũ phân bổ lại từ hai số nguyên vừa làm tròn, khiến kết quả phụ thuộc số sự kiện. Bản sửa đã được thử trên máy chủ cục bộ P04. Từ ba giá trị 100, nhấn trái 36 lần ở Dịch chuyển cho 118/64/118 và −3,24. Nhấn phải hai lần cho 117/66/117 và +11,24. Bốn phép thử hồi quy bao gồm đổi bài, đổi đối chứng, thao tác ở biên và đặt lại.
