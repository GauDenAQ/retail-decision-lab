# RDL-74 · Biên bản giao kiểm mức phục vụ P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ngày 27/12/2026, giờ Hà Nội. Phạm vi `research/service_level/`. Không thay mã hay số liệu P13 cũ, không xuất bản. Các lệnh dưới đây dùng Python của .venv tại gốc kho và biến luồng số bằng 1. Leader kiểm độc lập trước khi kết luận.

- 12:43–12:44 lưu danh sách 32 hạt phát triển, 150 hạt đánh giá và [giao thức](PROTOCOL.md) trước lần chạy đầu. Đã kiểm không trùng 100 hạt P13 của đợt 2.1.
- 12:50–12:51 `python -B -m research.service_level study --phase development --write`, mã 0. Dùng 32 hạt phát triển × 3 tình huống. Trong tình huống chính, `premium`, `shield` và `reserve` đều đạt 32/32 kỳ. Theo quy tắc đã chốt, chọn `premium` vì chi phí thấp nhất trong ba biến thể mới.
- 12:52 `python -B -m pytest research/service_level -p no:cacheprovider -q --tb=short`, mã 0, 35/35 kiểm thử trước khóa. Từ 12:52 đến 12:53 chạy `python -B -m research.service_level study --phase development --check`, mã 0, cả bốn tệp xác định khớp sau chuẩn hóa LF.
- 12:53:36 `python -B -m research.service_level lock`, mã 0. Mức giá lập lịch được chọn là 30 cho mỗi bó cầu bị hụt, phạt tồn cuối giữ nguyên 12. Dấu băm SHA-256 UTF-8 chuẩn LF của [tệp khóa](LOCK.json) là `08a65686899d1e9133fc44ff0df9c4c0a4267859d02c248bdc6d453f1138b5fc`. Chưa chạy mẫu đánh giá ở thời điểm khóa. Đây là dấu nội bộ, không chứng thực thời gian bởi bên ngoài.

- 12:54–12:59 chạy `python -B -m research.service_level study --phase evaluation --write`, mã 0. Mẫu đánh giá có 150 hạt ghép, ba tình huống và chín lịch. Đã chấm 450 bản ghi, 4.050 lịch, tương ứng 10.206.000 máy-ngày. Đây là số phép thực hiện mô phỏng, chỉ có 150 cụm độc lập xấp xỉ. Dấu băm của [bảng tổng hợp](evaluation.json) chuẩn LF là `21221ce50a00fdcdbd00fae32b730cb3aa4889cb58d78bf90c04c4984ba99921`.
- 13:00 kiểm 40/40 sau khi thêm cách đọc và tái tính bảng từ CSV. Chạy `python -B -m research.service_level.compare --scenario shift --pct 98 --seed 2758185422088 --method premium`, `--scenario shift --pct 99.9` và `--scenario reversal --pct 98` với cùng tiền tố, mã 0. Đã tái hiện riêng `python -B -m research.service_level run --scenario shift --seed 2758185422088`, mã 0. Giao thức và mã khóa giữ nguyên.
- 13:00–13:05 chạy `python -B -m research.service_level study --phase evaluation --check`, mã 0. Khớp cả bốn tệp xác định. Cả hai lượt cùng dấu lũy kế 150 hạt `9c30a49b9ccf9aa14b23143aeec7379ed1ca4cabe3c0ab1839d211bfc4fb0f57`.
- 13:05 kiểm `python -B -m pytest research/service_level -p no:cacheprovider -q --tb=short`, mã 0, 44/44 trong 11,87 giây. Gồm 35 phép trước khóa và 9 phép thêm để kiểm các tệp xuất, dấu khóa, CLI, ca theo máy, chi phí, tỷ lệ sát ngưỡng, đường dẫn và số làm tròn trên bốn bảng. Lệnh kiểm sổ mẫu đúng trả 0. Bỏ trái phép 300 nghìn phí sửa ở hồ sơ của `simple` bị phát hiện và trả 1. Không dùng thay đổi sau đánh giá để sửa chính sách.

## Tài nguyên và kết luận chuyển kiểm

Lượt đánh giá đầu dùng 330,035 giây thực, 325,984 giây CPU, bộ nhớ làm việc đỉnh 126,20 MiB. Lượt đối chiếu dùng 314,524 giây thực, 310,484 giây CPU, đỉnh 126,05 MiB. Cả hai lượt đều báo hai thư viện số chạy một luồng mỗi thư viện, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3 trên Windows. Đo bằng đồng hồ tiến trình từ lúc bắt đầu vòng thử đến khi hoàn tất nội dung tệp trong bộ nhớ. Không tính khởi động môi trường và ghi ra đĩa.

Trong điều kiện giảm, lịch đã khóa `premium` đủ chứng cứ phục vụ tại 98% nhưng đắt hơn `simple` 1.320,67 nghìn đồng mỗi kỳ. Không lịch nào có đủ chứng cứ ở mức này cho cầu gốc hoặc đảo pha. Kết quả tách riêng từng kịch bản. Đã thông báo người phản biện về phạm vi và kết quả có thể kiểm. Việc phê duyệt thuộc Leader.

## Phạm vi kiểm chứng

- Giá 30 là trọng số đặt trước khi lập lịch, không sửa chi phí chấm và không tăng phạt hụt sàn cuối theo mức này. Chi phí chính tách phạt cuối, có thêm phí sửa lịch 300 nghìn một kỳ nếu thích nghi. [Bảng kết quả](README.md) báo cả hai cách tính.
- Sổ độc lập dùng lại `pilots.refill.audit` để sinh lại cầu, cân bằng theo máy và kiểm hệ số. Bổ sung giá dự báo từng phương án mới, bit đánh dấu ngày hụt và các cận tối đa hóa phục vụ bằng cách thứ hai. Người chủ động thay mọi bản ghi rồi tính lại toàn bộ dấu có thể qua kiểm nhất quán nếu vẫn thỏa điều kiện được kiểm. Để xác định đúng kế hoạch của thuật toán phải phát lại bằng `study --check`.
- Hồ sơ theo hạt có thể tạo lại bằng `run --out`, ảnh hưởng nguồn dữ liệu mới được phát hiện qua SHA-256. [Bảng dấu](evaluation_prefix.csv) băm bản ghi JSON với UTF-8, giữ Unicode, sắp tăng khóa, dấu phẩy và hai chấm không có khoảng trắng, không xuống dòng. Tệp CLI không sắp khóa nên cần đọc JSON rồi chuẩn hóa khi so. `evaluation_days.csv` là tổng trên 150 kỳ theo phương pháp, tình huống, ngày. Bảng `evaluation.csv` có từng kết quả chi tiết, có thể tạo lại mặt nạ thiếu từng máy trong hồ sơ JSON.
- Mã sau khóa chỉ bổ sung `compare.py`, `test_exports.py`, kết quả và tài liệu. Không thay đổi bộ giải hay chọn lại khẩu vị rủi ro bằng mẫu đánh giá. [Giới hạn suy luận](METHODS.md) gồm dữ liệu giả lập, độc lập xấp xỉ giữa hạt, chuỗi cầu chung, thiếu tương tác chuyển máy và chi phí ngoài mô hình.

