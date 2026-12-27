# RDL-65 · Biên bản giao kiểm P11 mở rộng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ngày 27/12/2026, giờ Hà Nội. Phạm vi ghi `research/merchant/`. Không đổi bản P11 cũ. Tất cả lệnh xuất phát từ gốc kho. Chờ đánh giá độc lập của Leader.

- 12:21–12:22 lưu `cohort.json` rồi `PROTOCOL.md`. Hạt phát triển và hạt đánh giá tách biệt.
- 12:31 kiểm `python -B -m pytest research/merchant -p no:cacheprovider -q --tb=short` trong .venv, mã 0, 40/40. Kiểm lần lượt `python -B -m research.merchant study --phase development --write` và `--check`, cả hai mã 0. Trên 12 hạt phát triển, trung bình ghép −256,69 nghìn mỗi danh mục. Giữ nguyên chỉ tiêu và mọi phương pháp.
- 12:31:46 khóa bằng `python -B -m research.merchant freeze`, mã 0. SHA-256 của `LOCK.json` sau chuẩn hóa LF là `89cd90d446c5824a8c67c8a7da03e9aa00e6c13b3c53d8b969dae25466c87886`. Tại mốc này chưa chạy hạt đánh giá. Dấu này giúp phát hiện thay đổi tệp, không chứng thực thời điểm từ bên ngoài.

- 12:32 chạy `python -B -m research.merchant study --phase evaluation --write`, mã 0. Dùng 100 hạt đã khóa, mỗi hạt có 3 tình huống và 9 dòng chấm mỗi tình huống. Tất cả qua kiểm sổ và cận trước khi tổng hợp. Chỉ tiêu chính −281,85 nghìn đồng trên 320 hộ trong 90 ngày, khoảng t 95% [−351,46 đến −212,24]. Điều kiện lợi thế chốt trước không đạt. Chi tiết ở [README](README.md).
- Trước 12:35 chạy `python -B -m research.merchant study --phase evaluation --check`, mã 0. So khớp nguyên văn bốn sản phẩm xác định sau chuẩn hóa xuống dòng. Mã SHA-256 LF của `evaluation.json` là `b268df4429dfc3cff908ad9f63825bc216e3688ab76945f4e93550c75130a102`.
- Sau khóa chỉ thêm kiểm tra kết quả, lệnh giải thích, tài liệu và biên bản. `python -B -m research.merchant.inspect_case --seed 5801` mã 0. Ca này thuộc tập phát triển. Lệnh cũng tính độ nhạy mô tả theo trọng số đổi nguồn trên số tổng hợp của mẫu đánh giá. Không dùng độ nhạy để chọn lại tiêu chí.
- 12:39 kiểm lại `python -B -m pytest research/merchant -p no:cacheprovider -q --tb=short`, mã 0, 47/47. Cụ thể 40 kiểm trước khóa, 7 sau khóa. Bao gồm 50 bài ba hộ, mỗi bài duyệt các gói khả thi từ 343 tổ hợp, 225 cặp đa tập, sửa sổ và quyết định, kiểm nguồn, số liệu từng ô báo cáo, tỷ lệ gộp, 90 ngày và tái tính chỉ tiêu chính. Trong phép thử dòng lệnh, sổ 5801 đúng trả mã 0 và sổ bị sửa trả mã 1 với `Daily balance`.

## Đo tài nguyên

Dùng Python của .venv trên Windows, một luồng số. Lần viết mẫu đánh giá mất 18,620 giây thời gian thực, 18,219 giây CPU và 101,70 MiB đỉnh bộ nhớ làm việc. Lần tái tạo mất 18,604 giây, đỉnh 101,82 MiB. Thời gian từ lúc bắt đầu chạy mẫu đến khi hoàn tất nội dung bảng trong bộ nhớ, không tính nạp thư viện và ghi tệp. Riêng bước lập kế hoạch bình quân 20,19 mili giây mỗi hạt, bao gồm cả tám phương pháp. [Đo chi tiết](evaluation_resources.json).

## Phạm vi cần phản biện

1. Ngoại kiểm chỉ dùng mẫu giả lập tách hạt cùng họ bộ sinh. Chưa có kiểm tra bằng nguồn giao dịch độc lập. Mẫu không chứng minh khả năng kích hoạt hộ mới.
2. Giả định biết xác suất đối soát, quy luật mùa vụ, không có tác động âm lên xác suất hoạt động, có nguồn dự trữ đủ cho khoản quay về và không đổi hành vi giữa các hộ. Bộ kiểm viết riêng cách ghép, định giá và cân sổ nhưng dùng chung bộ sinh.
3. Kịch bản đổi nguồn cố tình bất lợi. Hàng chỉ dùng ngày có đối soát tốt hơn trong hai tình huống đầu. Cần thử riêng tác động của độ trễ, xác suất quan sát sai và ghép nhầm nếu lập một nghiên cứu khác.
4. Tệp ngoài khóa `inspect_case.py` và `test_results.py` chỉ giúp đọc, tái kiểm. Thư mục tự chứa bằng chứng, mã mô phỏng cần [bộ sinh chung](../../src/retail_lab/world.py) và các thư viện đã khóa. Không chỉnh mã cũ, không xuất bản và không dùng tài khoản.

