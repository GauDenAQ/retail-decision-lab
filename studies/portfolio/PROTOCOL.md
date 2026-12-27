# P08 · Quy ước trước khi chạy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và điều kiện dừng

So sánh chính là điểm ngoài mẫu của phương án nhân tố có phòng vệ trừ điểm LP CVaR của v1.1.0 trong kịch bản cơ sở. Đối chứng thứ hai là chia đều. Giữ nguyên công thức chấm và các giới hạn P08. Nếu lợi thế so với LP dương mà điểm vẫn thấp hơn chia đều, chỉ kết luận cải thiện so với LP trong phép thử. Kết quả xác nhận do nhóm điều phối thu riêng sau khi khóa mã. Không dùng năm hạt P08 cũ, 20 hạt của nghiên cứu cỡ mẫu hoặc tập xác nhận để hiệu chỉnh.

- Dùng 3201–3230 cho phát triển, giữ cả lần thua. Mỗi hạt là một cụm. Hai kịch bản dùng chung 800 hàng lịch sử, đúng ba quyết định và cùng chuỗi nhiễu ngoài mẫu. Tạo 1.200 hàng chấm sau khi chốt tỷ trọng. Hệ số phương sai cú sốc chung của bộ sinh P08 là 0,38 khi huấn luyện, 0,60 khi chấm cơ sở và 0,90 khi thử thay đổi. Mức 0,90 chỉ là tình huống giả lập. Hàm lựa chọn không nhận hạt, tên kịch bản, chuỗi nhiễu hay hệ số ngoài mẫu.
- Mỗi quyết định gồm 24 tỷ trọng. Tối đa hóa lợi nhuận ước tính sau phí trừ 0,45 lần CVaR 95% của lỗ. Phí giao dịch là 0,38% tính trên phần vốn đổi chỗ. Quỹ 10.000 triệu đồng. Hệ số phạt là cách tính điểm. Ghi riêng lợi nhuận sau phí, phí, CVaR và số kịch bản vượt trần khi chấm.
- Giữ 1/24 ở mỗi ô khi khả thi. Nếu vi phạm lịch sử, sửa bằng LP tối thiểu hóa khoảng cách L1 tới chia đều, vẫn tính phí so với tỷ trọng cũ. Công bố số hàng vi phạm thô và số lần cần sửa. Mọi phương án dùng cùng miền khả thi. Nếu toàn bộ miền rỗng hoặc LP lỗi, dừng, giữ lỗi, không thay hạt.
- Ứng viên khớp mô hình nhân tố theo nhóm, dùng cả cấu trúc ước lượng và một tình huống dịch một nửa phương sai riêng sang nhân tố chung. Tối đa hóa lợi thế tối thiểu so với đối chứng chia đều sau sửa. Tỷ lệ một nửa là phép thử giữa hai cực, đặt trước khi xem các hạt phát triển. Cắt phẳng có cận trên kiểm được. Yêu cầu khoảng cách cận không quá 0,025 triệu đồng quy đổi trên bài toán mô phỏng hữu hạn. Mỗi tình huống khớp dùng 16.384 điểm Sobol, cùng một chuỗi cố định.
- Đo riêng trường hợp bỏ phòng vệ trên cùng mô hình nhân tố. Ghi nhận nếu phép phòng vệ làm xấu kết quả. Trên hạt 3201, thử thêm phí 0% và 0,76%, hệ số phạt 0 và 0,90, mỗi lần đổi một tham số. Các phép này chỉ để giải thích, không được thay thứ tự chính sách chính hoặc chọn cấu hình.
- Báo chênh lệch ghép cặp theo hạt như [quy ước chung](../CONTRACT.md). Không cộng tiền giữa các hạt. Không kiểm định nhiều lần để tìm kết quả có lợi. Bất kỳ sửa đổi nào sau khi xem dữ liệu phát triển phải ghi lại. Tập xác nhận do Leader giữ riêng.
