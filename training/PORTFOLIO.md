# Trình bày dự án trên CV và khi phỏng vấn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Xếp vào **Dự án cá nhân** hoặc **Nghiên cứu ứng dụng**. Ghi đúng phần tự thiết kế, đã kiểm tra, đã sửa và phần dùng trợ lý AI. Chỉ nhận một kết quả là năng lực của mình khi có thể chạy lại, giải thích giả định, sửa một lỗi và bảo vệ cách đo. Không ghi tên ngân hàng làm nơi làm việc, đối tác hay khách hàng.

## Sau khi tự chạy lại

> Retail Decision Lab | Python, SciPy/HiGHS, pytest, GitHub Actions. Nghiên cứu phân bổ sản phẩm và kênh dưới giới hạn ngân sách. Đối chiếu thuật toán với vét cạn trên bài nhỏ, kiểm tra tính khả thi từ tệp quyết định và so sánh theo cặp trên dữ liệu tổng hợp. Dự án phát triển với trợ lý AI.

Bổ sung liên kết tới commit do bạn tự giải thích được. Kèm thao tác đã làm trong nhánh riêng, số liệu trên máy của bạn và một giới hạn. Ví dụ, thay quy tắc chọn dự phòng rồi chứng minh bằng test rằng không đọc nhãn tương lai.

Với bài hai kênh, gắn đúng thư mục [biên nhận của bạn](submission/README.md) cùng mã bài và dấu SHA-256 đã lưu tách riêng. Cho người đọc xem một ca tự thiết kế mà giải pháp cũ chọn sai, biên nhận lần thử hỏng và lần đã sửa. 30/30 chỉ đếm ca của bộ bài nhỏ. Việc tự chứng minh, kiểm nghiệm trên mô phỏng và bảo vệ quyết định được đánh giá riêng theo [thang 100](README.md#chấm-trên-100-điểm).

## Bảo vệ trong ba phút

1. Dùng 45 giây giải [ví dụ ba khách trong GUIDE](../GUIDE.md#từ-một-cuộc-gọi-tới-phân-bổ-nhiều-kênh) trên giấy. Với một cuộc gọi và hai tin, gọi A được 100 + 10 + 40 = 150. Gọi B được 95 + 90 + 40 = 225 nghìn đồng. Chuyển A từ gọi sang nhắn mất 5, đổi B theo chiều ngược lại thêm 80. Đọc thử nghiệm [hai kênh](starter/README.md) riêng với mô hình nhiều sản phẩm.
2. Dùng 60 giây mở máy chủ cục bộ bằng `python studio.py serve --start home --port 0`, thêm `#P01` vào cuối địa chỉ trang chủ được in. Giữ hạt 42 và chạy mặc định. Chỉ hạ hệ số tính quỹ từ 2,5 xuống 2 nghìn đồng. Hệ số nhân với 1.000 hồ sơ, nên quỹ chung giảm từ 2,5 triệu xuống 2 triệu đồng. Đặt lại về mặc định trước khi chỉ thay suất gọi từ 6% xuống 5%. Lịch nào thực sự đổi? Đối chiếu mảng `rows` trong từng tệp lựa chọn. Cận trong tệp có thể thay đổi dù các dòng quyết định giống nhau. Với mẫu này, lịch đề xuất vẫn có 287 lựa chọn gồm 15 cuộc gọi, nhưng lịch tham lam thay đổi. Mức hơn đối chứng giảm dù điểm đề xuất đứng yên. Xem riêng [thử tải theo khối](../reports/scale_study/README.md) để giải thích giới hạn của cận.
3. Dùng 45 giây phân tích P08 thua đối chứng và P04 có vốn sau biến động vượt dự báo. Nêu giới hạn của mô phỏng.
4. Dùng 30 giây chỉ mã kiểm thử, [cách tạo lỗi trên bản sao](submission/README.md#tạo-lỗi-trên-bản-sao-p01) và điều kiện dừng trước thử nghiệm thật.

[Kho mã](https://github.com/GauDenAQ/retail-decision-lab) · [Trải nghiệm trên trình duyệt](https://gaudenaq.github.io/retail-decision-lab/)
