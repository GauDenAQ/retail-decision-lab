# RDL-49 · Biên bản nghiên cứu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Thiết kế và thực hiện

Đã đối chiếu quy tắc P01+P07 và bản ghi chạm thời hạn của [ca tái lập](../../quality/reproduction/README.md). Giao thức cùng các quyết định thăm dò có trong [PROTOCOL.md](PROTOCOL.md). Chỉ đọc ca ngoại lệ 313893907 base theo phạm vi cho phép và dãy phát triển 3701–3730. Không thay triển khai hoặc hồ sơ công bố.

[API](api.py) so cùng đầu vào, lịch dự phòng và biến chấm, đổi thứ tự hai bộ giải. [Thuật toán](solver.py) dùng phân hoạch theo một khách, giá tài nguyên từng nhánh, giới hạn nút cố định, thử cấp sẵn toàn bộ cuộc gọi và đồng hồ an toàn. [Bộ kiểm](audit.py) dùng lại sổ độc lập, kiểm phân hoạch và cận từng nhánh. [Kiểm tra chính xác](oracle.py) dành cho ca ngoại lệ, xử lý số nhị phân dưới dạng số nguyên đã nhân chung.


## Kết quả đã kiểm

- [Kết quả chính](development/report.json) gồm 120 lượt trên dãy phát triển và ba lượt riêng trên ca khó. Cả hai bộ giải lặp lại đúng lịch ở cả 60 cặp đầu vào phát triển, không vi phạm. Cấu hình mới có 26 lượt hết trần nút, không lần nào chạm đồng hồ an toàn. Hai hạt 3706 và 3718 ở mức gốc hụt dự báo so với thuật toán gốc. Trung vị thời gian cao hơn ở cả hai chế độ nhân sự.
- Trên ca khó, trung vị giảm từ 3,899 xuống 0,262 giây, vẫn đạt 1 701,085817 dự báo và 1 457,999674 thực hiện. [Bằng chứng số nguyên](certificate.json) xác nhận tối ưu dự báo riêng ca này bằng 1 460 312 tổ hợp trong phần có thể cạnh tranh. Không khẳng định chứng minh tối ưu cho dãy còn lại.
- [Phép thử bổ sung](SENSITIVITY.md) sau khi xem kết quả chính gồm 56 lượt. Với trần gốc 4 giây ở ca khó đã tái hiện hai lịch trong ba lần. Các cấu hình giới hạn nút lặp đúng theo từng mức đã thử. Không dùng phép thử này chọn lại cấu hình.
- 50 ca pytest qua. Lệnh kiểm bằng chứng, chứng nhận riêng, so sánh toàn dãy, thử giới hạn và chạy một đề đều trả 0. Thử ghi đè thư mục có sẵn trả 1. Đã chạy mã minh họa trong [README](README.md) và so mã quyết định với bảng lưu.

Chuyển người phụ trách phản biện. Đề nghị giữ nguyên Studio, dùng bản ghi đã kiểm khi cần phát lại cùng một lịch. Thời gian và trạng thái do bộ giải báo không phải chứng nhận độc lập. Kết quả phụ thuộc máy, bản thư viện và danh sách gốc.


## RDL-64 · Rà soát sau đo

Đã tái hiện cả hai lỗi trên dữ liệu biến đổi trong bộ nhớ. Bộ kiểm cũ chấp nhận thay lịch ứng viên bằng lịch dự phòng rồi ghi mọi nhánh vô nghiệm, và không phát hiện đổi riêng điểm dòng đầu bảng thử hạn dừng thành 100 triệu đơn vị điểm. Cả hai thay đổi hiện bị bác. [README](README.md) giải thích phép so với lịch khả thi, cách kiểm nhánh, bảo vệ bảng và giới hạn của biên bản. Khóa mới [review_lock.json](review_lock.json) tách riêng mã kiểm trước và sau, giữ nguyên nguồn lập lịch, hồ sơ đo, báo cáo và bảng bổ sung. Mã SHA-256 LF của bảng là `089414bbff6f9fffea3cc57ff2a50ec20c32b870c2d61e3d726fba8de4b00f4b`.

Chạy lại [phép phát lại](../../quality/research_review/replay.py) với kiểm bổ sung bằng `audit` trên mỗi hồ sơ, 60/60 khớp mã và 300 sổ đã kiểm. Chỉnh cách đọc cột trạng thái cuối trong README. Lượt đầu theo từng đề cho thấy 26 và 24 đề chạm trần ít nhất một lần, trong đó 16 và 21 đề phục hồi, còn 10 và 3 đề chạm trần pha cuối. Các số theo thứ tự gốc rồi thiếu người. Không dùng thời gian chạy lại để thay bảng chính.

Đã chạy `.venv/Scripts/python.exe -m research.coordination_limits.verify` trả 0, kiểm 123 dòng chính, 56 dòng phụ, chứng nhận riêng 1 460 312 tổ hợp. Pytest 76 ca tại đây và 22 ca thuộc P01+P07 trong [phản biện độc lập](../../quality/research_review/test_review.py) cùng qua. Gồm hai ca tái hiện cụ thể, các ca thay trạng thái, hạn dừng và kiểm cả khi bỏ bước so mã bảng. Chuyển phản biện, chưa tự nghiệm thu.

