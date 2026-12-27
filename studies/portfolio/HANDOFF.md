# P08 · Nhật ký bàn giao nghiên cứu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- 10:21 +07. Đọc trạng thái, mã P08 v1.1.0, nghiên cứu cỡ mẫu và quy ước trong `studies/CONTRACT.md` khi tệp sẵn sàng. Giới hạn phát triển ở 3201–3230. Không dùng danh sách xác nhận.
- 10:24 +07. Đối chiếu nguồn sơ cấp. Hướng thực hiện là ước lượng nhân tố gộp theo nhóm, tối đa hóa lợi thế thấp nhất trên hai phân phối giả thuyết và kiểm cận LP không cần gọi lại bộ giải. Leader đồng ý dự phòng sửa chia đều bằng L1 khi vượt trần lịch sử. Chưa chạy dữ liệu phát triển.
- Đã khóa [thiết kế phát triển](PROTOCOL.md) trước khi chạy. Bước kế là viết bộ khớp nhân tố, LP và chứng cứ đối ngẫu.
- 10:28 +07. API, cận trên và bộ đọc JSON đã chạy thử 3201–3203 cơ sở. Không phát hiện sai khác ở ba bản ghi. Bước tiếp là đối chiếu với LP nguyên khối trên bài nhỏ, kiểm sửa tệp, rò rỉ, miền rỗng, sau đó chạy đủ bộ phát triển.
- 10:31 +07. Ba mươi ca kiểm tra đạt. Đã chạy đủ 30 hạt phát triển bằng `python -m studies.portfolio.develop --out .cache/portfolio/dev01`, mã thoát 0. Đã đối chiếu SHA-256 khi sao chép ba bảng sang `evidence/`. Giữ nguyên hệ số, kể cả khi bỏ phòng vệ cho điểm cơ sở cao hơn. Hạt 3206 phải sửa chia đều. Tiếp tục kiểm số liệu, trường hợp thay bằng nghiệm khả thi kém hơn và viết tài liệu.
- 10:33 +07. Đã khóa các tệp Python sau khi chạy 34 ca. Lệnh `python -m pytest studies/portfolio -q -p no:cacheprovider` thoát 0. Kiểm tra cả trường hợp đổi sang nghiệm khả thi kém hơn rồi cập nhật điểm và mã băm. Không thay thuật toán sau khi xem kết quả.
- 10:38 +07. Dùng `python -m studies.portfolio.develop --out .cache/portfolio/dev02` tái lập đủ 30 hạt, mã thoát 0. Hai bảng CSV trùng từng byte. Các trường tóm tắt ngoài thời gian và đỉnh bộ nhớ đều trùng. [Mô hình](MODEL.md) và [hướng dẫn](README.md) đã viết. Chờ nhóm điều phối đánh giá tập xác nhận và quyết định nghiệm thu. Không thay đổi v1.1.0.
