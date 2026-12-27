# RDL-23 · Dự trữ theo bất định của từng máy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Mốc 1 · Đề bài và đối chứng

Đã đối chiếu P13 v1.1.0 và nghiên cứu bổ sung về dự trữ hai bó. Chốt đối chứng `baseline` là lịch tối ưu theo dự báo P13, `reference` tăng hai bó trên cùng lịch. Cấu hình 180 máy, 14 ngày, tối đa 604 lượt, ba đơn giá 25/1/12 nghìn đồng. Không thay đổi lịch nếu chỉ đổi cầu ở bước chấm.

Tiêu chí tự kiểm gồm khớp điểm hai đối chứng với P13, đúng giới hạn và tồn thực hiện qua mọi ngày, kiểm tay và vét cạn, phát hiện tệp bị sửa, kiểm dịch chuyển 100% và 60%, báo cả ca thua, thời gian và bộ nhớ. Dữ liệu phát triển chỉ dùng 3501–3530 và ví dụ nhỏ tự dựng. Chưa có kết quả xác nhận độc lập.

## Mốc 2 · Lượt phát triển đầu tiên

Đã triển khai [giao thức](PROTOCOL.md), dự báo cuốn chiếu, chọn lịch, API và sổ kiểm tồn độc lập. Ở lượt đầu 3501, JSON đọc lại qua kiểm tra cả hai tình huống. Chi phí của bộ ba gốc / cộng hai bó / đề xuất lần lượt là 57.640 / 54.468 / 52.498 ở cầu gốc và 45.822 / 48.061 / 49.453 khi cầu giảm. Đơn vị nghìn đồng trong 14 ngày. Dấu vân tay đầu vào và quyết định không đổi. Đây là một ví dụ ban đầu, chưa dùng thay cho tổng hợp.

## Mốc 3 · Kiểm thử cục bộ

Lần đầu 60 ca qua, 5 ca dừng vì kiểm thử so danh sách với bộ giá trị. Đã đồng nhất kiểu ở phép so, giữ nguyên thuật toán và điều kiện. Lần sau `.venv/Scripts/python.exe -m pytest studies/inventory -q` trả 65/65 ca qua. Có ca vét cạn 7 lịch, phản ví dụ 37 lịch, kiểm tra độc lập tồn và điểm, sửa JSON hợp lệ lẫn sai cấu trúc, xác nhận lịch không đổi khi chỉ thay kịch bản chấm.

## Mốc 4 · Đo phát triển

Đã chạy đủ 3501–3530. So với lịch cộng hai bó, chênh lệch điểm trung bình là +1.133,7 khi cầu gốc, −954,9 ở mức 60% và +4.581,3 ở mức 160%, đơn vị nghìn đồng/kỳ. Riêng 3529 thua 219 ở cầu gốc. Trên cả 30 cặp gốc, hiệu chỉnh bất định riêng từng máy thấp hơn dùng hệ số chung 33,7 điểm trung bình. Giữ nguyên mô hình, không đổi đối chứng chính. Lần mở công cụ đo đầu tiên bị lỗi bảng mã đầu ra tiếng Việt, đã đặt UTF-8 trước khi ghi và chạy lại toàn bộ.

## Mốc 5 · Khóa gói để kiểm định lại

**Trạng thái SELF_CHECKED · kết quả MIXED · bằng chứng nghiệp vụ D.** Gói đã qua tự kiểm kỹ thuật, chưa có kết quả xác nhận độc lập, chưa ký nghiệm thu. Không sửa mã hay điểm v1.1.0. [README](README.md) có cách chạy, ví dụ, thuật toán, phản ví dụ, giới hạn, tài liệu tham khảo và bài tập. [API](api.py) cung cấp `run` và `audit`. Ba phương pháp gồm `baseline` dự báo gốc, `reference` cộng hai bó, `candidate` chọn lịch theo phân phối dự báo.

| Lệnh tại gốc | Mã thoát | Bằng chứng |
|---|---:|---|
| `.venv/Scripts/python.exe -m pytest studies/inventory -q` | 0 | 66 ca qua, gồm [kiểm hợp đồng](test_api.py) và [vét cạn](test_policy.py) |
| `.venv/Scripts/python.exe -m studies.inventory.study` | 0 | [Cấu hình và khóa mã](manifest.json), [tổng hợp](summary.json), [điểm và dấu vân tay](pairs.json) |

Hai lần đo đủ dãy phát triển khớp từng điểm và dấu vân tay đầu vào, quyết định. Lần cuối kiểm lại 60 JSON API và 540 sổ máy theo phương pháp, kịch bản và hạt giống, không phát hiện lỗi cứng. API trung vị 154,4 ms và cao nhất 196,0 ms, đỉnh tiến trình đo 53,98 MiB. Các số đo này chỉ áp dụng cho cấu hình đã chạy.

[Protocol](PROTOCOL.md) và mã đã khóa theo SHA-256 trong [manifest](manifest.json), chuẩn hóa xuống dòng LF. Tập phát triển và các kịch bản dùng chung đầu vào không thay thế tập xác nhận mới. Cần kiểm độc lập đặc biệt việc giữ tồn dư khi chuyến sau có mục tiêu thấp hơn, độ nhạy khi cầu giảm và mức đóng góp của hiệu chỉnh từng máy. Không khẳng định tối ưu đầy đủ hoặc hiệu quả nghiệp vụ thật.
