# Duyệt P01 tại 1.000.000 hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi

Chỉ mở ba vị trí đầu theo cam kết ở mốc 1m, mỗi vị trí một triệu hồ sơ. Đây là phép thử tải lồng trong 30 vị trí, không bổ sung vào phép thử chính. Chưa duyệt mốc 10m. Tác nhân điều phối ký duyệt kỹ thuật. Các lượt đọc độc lập đều trong nội bộ dự án.

- [Mã đã đóng băng](https://github.com/GauDenAQ/retail-decision-lab/commit/838fee25b028da2401bdb67d2d3e9080fae37543) `838fee25b028da2401bdb67d2d3e9080fae37543`, không chuyển sang mã mới của nhánh PR.
- Đăng ký `6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1`, cam kết trước khi đo `2df1f103d93d40e4ca3b5986ec754c005d72191bc0576681b233474cbc5cb56c`.
- [Biên bản trước](https://github.com/GauDenAQ/retail-decision-lab/issues/21#issuecomment-8117690823) `484a85346459359e462c78da56fcba3f9776ede98b61b23adb28f72934297d37`.
- Đầu sổ đã kiểm 100k ở sự kiện 63 `7d9360a3b80cd79c042d2f125e93033cf6cbc4d4edbfe03cc19510461fda3b40`.
- Bản ghi chi tiết lệnh status 100k `c11595124104cbdc786eee2c917fe7636d298ca13b7d1b6ff3d4fcea0520fafa`. ZIP tạm của 1.444 tệp `eda04192ac6f62463b5d659cbeca2bac52152fc8f9001c0d047fc2ec7542ba1f`. Báo cáo cấu trúc và chi phí `9cbdf87a1a8aa6aaa7535711628affc36bc214cc57fc94507711e04bb46fc287`. Từng dấu dùng SHA-256. Gói sau cùng sẽ gồm các mốc đã kiểm và biên bản tại từng mốc.

## Cơ sở kỹ thuật

Không có lần tạm dừng, phục hồi hoặc vi phạm hạn bắt buộc. Sổ xác nhận và phép đọc lại 53.640.350 đề xuất bằng chương trình của phản biện đều đạt. Phép kiểm chính ghi nhận 30/30 lần giảm khoảng cận ít nhất 20% ở lịch chưa áp dụng dự phòng mà không hạ cận dưới. Xác suất đuôi theo giả thuyết không khoảng 9,31 × 10⁻¹⁰. Trung vị giảm 95,16%. Lịch chỉ ràng buộc cuối kỳ vượt giới hạn tích lũy giữa kỳ ở 135/300 khối thuộc 28 ca. Lịch giữ trần tích lũy không vượt, dư tiền nhỏ nhất bằng 0. Đếm mã dừng tìm giá cục bộ 2 là 41, 14, 7 theo thứ tự v0, pooled, free. Không gọi các lượt này là hội tụ. Cận được soát riêng. Không quy các khoảng thành tiền thu được.

Thời gian ghi theo ca đã gồm lượt kiểm toán và phát lại của chương trình đăng ký. Từng tổng khớp với thời gian lập cộng thời gian kiểm, không cộng phần phát lại lần thứ hai. Trung vị 33,249 giây, lớn nhất 36,916 giây cho 10 khối. Đỉnh bộ nhớ ghi nhận 128,34 MiB. Dung lượng tính hạn nhiều nhất 362.981 byte. Tổng thời gian LP mỗi ca tối đa 0,03776 giây. Bản ghi giá lớn nhất 7.027 byte chưa nén, lớn nhất trong mọi loại 40.513 byte. Phép đọc bổ sung của phản biện ngoài chương trình đăng ký mất 237,613 giây cho cả 30 ca.

## Tải và khôi phục

Phản biện RDL189 đối chiếu sổ và phép tính, khuyến nghị mở riêng mốc này. Mức vượt do số thực khi giải LP P lớn nhất là 0,000689716 đồng ở vị trí 11, dưới ngưỡng 0,001 đồng, trong ba vị trí lồng lớn nhất 0,000002414 đồng. Không thay ngưỡng. Phải kiểm lại cả tiền nguyên lẫn sai số LP trên từng ca mới. Cận mốc gần không bảo đảm mốc sau.

Lấy tốc độ chậm nhất 3,692 giây mỗi khối, 100 khối mất khoảng 369,2 giây. Nếu quy thêm đều chi phí của lượt phản biện bổ sung theo 300 khối cũ, dự toán khoảng 448,4 giây. Đây là phép thử độ nhạy chung, chưa phải phép đo ở từng ca. Theo ngoại suy tuyến tính, lượng ghi khoảng 3,47 MiB mỗi ca, bản ghi giá cỡ 70 kB. LP và chi phí lưu có thể tăng phi tuyến. Giới hạn nguyên trạng 600 giây, 768 MiB và 32 MiB mỗi ca. Kiểm giới hạn ở ranh giới thao tác, kể cả hai trần 2 MiB cho từng bản ghi.

Mở từng ca nối đúng đầu sổ, giữ thời gian và dấu bên ngoài sau mỗi lệnh, không dừng theo điểm. Trước lần kiểm cuối phải đủ ba ca. Nếu gặp bất thường, dừng theo giao thức, không thay hạt hoặc chỉnh thuật toán. Mất tiến trình khi soát cuối là sự cố phải ghi nhận. Mốc mười triệu cần một biên bản mới sau khi kiểm đầy đủ.
