# RDL-29 · Thí điểm giữ chân trên dữ liệu mô phỏng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- 10:43 ngày 27/12/2026 +07. Đã đọc các phần nguồn về chi phí thử nghiệm, ngẫu nhiên hóa theo cặp, quyết định nhiều chỉ số và thay đổi theo thời gian. Tách hẳn khỏi P10 và RDL-25. Chỉ ghi tại `pilots/retention`, chỉ dùng hạt 4101–4130 và ví dụ dựng tay. Chốt giao thức trước khi sinh kết quả.

- 10:46 +07. Đã chạy `api.run(4101)`, qua JSON chuẩn và `api.audit` độc lập, mã 0, 0,186 giây trong tiến trình, đỉnh 64,34 MiB. Hai chế độ ổn định và đảo sau thí điểm có bằng chứng và quyết định mở trùng nhau. Bổ sung thăm dò sau lượt đầu, tách biệt giao thức chính và không đổi bất kỳ quy tắc nào. Mỗi hạt mô phỏng lại 64 lần trên đúng danh sách thí điểm với xác suất đối chứng cố định 0,4 và nhánh can thiệp 0,4 + 5/m, đúng hòa vốn trước phí quản lý. Mục đích là đo tỷ lệ mở nhầm khi lãi ròng bằng 0, ước lượng theo cụm hạt, không coi các lần lặp là quần thể độc lập.

- 10:48 +07. `python -B -m pytest pilots/retention -q -p no:cacheprovider` qua 30 ca trong 1,56 giây, mã 0. Kiểm tác động ở nhóm, phí kể cả khi dừng, đổi dữ liệu đợt sau, lộ nhãn, ngẫu nhiên hóa người lẻ, kỳ vọng AIPW theo liệt kê, sửa kết quả và trọng số. Đang tổng hợp 30 hạt và kiểm lại 4 chế độ.

- 10:50 +07. `python -B -m pilots.retention.development --record` ghi 720 dòng quyết định tổng hợp, 30 hạt × 4 chế độ × 6 quy tắc, và 1.920 lượt kiểm hòa vốn phụ. Mã 0, 7,582 giây trong tiến trình, [bảng chi tiết](by_seed.csv), [kết quả](summary.json). Mã mô hình và giao thức `fe994dc096d88039d3f4cc0020400594cad019cbb72fb4151bb47c587061b3bf`. Khóa tám tệp .py. `python -B -m pytest pilots/retention -q -p no:cacheprovider` đạt 32/32 trong 1,91 giây, kiểm định dạng và Ruff không lỗi. Đã đọc các phần cụ thể của năm nguồn ghi trong [sổ nguồn](sources.csv).

- 10:54 +07. `python -B -m pilots.retention.development` kiểm lại JSON và CSV, trả mã 0 trong 8,142 giây. Đo riêng 30 lần `api.run` cùng JSON và `api.audit` có 4 chế độ mỗi lần, 5,032 giây tổng, 4,984 giây CPU, tối đa 0,178 giây một hạt, đỉnh 94,68 MiB. Chạy bằng Python trong .venv, một luồng. Kiểm 153 số trong bảng, độ rộng bảng và liên kết nội bộ không lệch. Chưa dùng dữ liệu xác nhận.
- Bàn giao [báo cáo](README.md), [phương pháp](METHODS.md), [giao thức](PROTOCOL.md), [API](api.py), [kiểm độc lập từ sổ JSON](validator.py), [ca kiểm](test_pilot.py). Cận dưới chuẩn dừng mở rộng ở cả 30 hạt suy giảm kéo dài, nhưng thử vẫn lỗ trung bình 1.126,74 nghìn và có 76,17 liên hệ làm giảm xác suất duy trì. Cùng quy tắc mở nhầm 22 lượt nếu hiệu quả đảo chiều sau thử. Chưa có kiểm định bên ngoài hay kết luận dùng cho người thật. Chờ kiểm tra viên và điều phối viên xem xét.
