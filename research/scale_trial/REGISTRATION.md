# P01 · Biên bản đăng ký thí nghiệm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bản này đăng ký cách thử trước khi mở mẫu mới. Chưa có kết quả xác nhận khi ký. Chỉ có số liệu diễn tập trên ba hạt cũ.

- [Dấu của thứ tự 30 hạt](https://github.com/GauDenAQ/retail-decision-lab/issues/21) là `2df1f103d93d40e4ca3b5986ec754c005d72191bc0576681b233474cbc5cb56c`. Không dùng số thực hoặc JavaScript Number để đọc hạt 63 bit.
- [Tệp đăng ký](registration.json) có SHA-256 `6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1`. Tệp chứa cấu hình 50 sản phẩm, thứ tự ba mốc, môi trường, 61 dấu nguồn và quy tắc quyết định.
- [Giao thức](PROTOCOL.md) quy định một phép kiểm chính trên 30 ca, mỗi ca 100.000 hồ sơ. Phải có ít nhất 20 ca giảm từ 20% khoảng cận ban đầu trở lên, cận dưới không giảm và xác suất đuôi một phía không quá 5%. Không thay ca hỏng. Một lỗi kỹ thuật làm dừng đợt. Hai mốc 1 triệu và 10 triệu chỉ được mở từng bước sau rà soát chi phí và khả năng kiểm lại. Chúng không bổ sung số hạt độc lập.
- [Kiểm chéo](../../quality/scale_trial_review/README.md) trên 3.789.740 dòng đề xuất phát triển. Mười một tình huống lỗi bị chặn. Bộ kiểm được chạy riêng cùng các mô-đun lập cận và thử tải, tổng cộng 206 phép thử qua trên Windows với Python 3.10.7. Lượt kiểm nguồn, các nghiệm nguyên nhỏ và năm lỗi ban đầu có thể chạy lại bằng `python -B -m research.scale_trial doctor`.
- Dấu sổ, phiên bản thực thi và quyết định mở từng mốc được ghi riêng. Chỉ cam kết dấu thứ tự trước lần chạy. Việc có mã băm không tự chứng minh cách lấy mẫu.

Không cộng các khoảng cận thành tiền tăng thêm. Đối tượng kiểm là độ chặt của chứng thư trên điểm dự báo. Chưa có bằng chứng về lợi ích trên khách hàng thực.
