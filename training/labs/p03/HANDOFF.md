# RDL-32 · Bàn giao bài thực hành P03

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Mốc 1 · Phạm vi

Bài tập độc lập dựa trên công thức của [P03](../../../projects/P03/README.md). Chỉ nhận quyết định JSON. Giữ quỹ cam kết toàn khoản và trần gốc từng kỳ hạn. Chấm giá trị tăng thêm bằng số hữu tỉ, tách trình chấm khỏi lời giải mẫu. Dùng thư viện chuẩn Python 3.10, chạy ngoại tuyến.

## Mốc 2 · Giao diện và phép tính

Đã tạo đề tái lập từ seed, mẫu quyết định chưa giải, lệnh chấm và lời giải mẫu riêng. Trình chấm dùng phân số và duyệt tổ hợp sau loại gói không dương. Lời giải mẫu dùng số nguyên và nhánh cận. Đã đối chiếu sơ bộ đề 42, tiếp tục kiểm lệnh và các trường hợp biên.

## Mốc 3 · Tự kiểm số liệu và lệnh

Bộ kiểm thử đầu tiên đã qua 12 ca. Kiểm riêng 101 đề từ 0 đến 100, lời giải mẫu khớp giá trị cực đại của bộ chấm trên toàn bộ dãy. Vét cạn 117.649 tổ hợp cho đề 42, kể cả gói không sinh lợi. Đã kiểm chi phí trên toàn khoản, kỳ hạn đi qua năm nhuận, giới hạn cam kết, trần gốc và dữ liệu bị sửa.

## Mốc 4 · Sẵn sàng kiểm tra chéo

Trạng thái **SELF_CHECKED**. [Đề tự học](README.md) có quy cách, công thức, ví dụ, thang điểm, cách chạy và bài mở rộng. [Lời giải riêng](answers/README.md) có chứng minh nhánh cận và bảng đối chiếu. [Bộ chấm](grading.py) không nhập lời giải mẫu. [CLI](cli.py) chỉ nhận quyết định JSON, không chạy mã người nộp.

| Kiểm tra | Kết quả |
|---|---|
| `python -m unittest training.labs.p03.test_p03_lab` | 14/14 ca qua, mã 0 |
| `python -m pytest training/labs/p03 -q` | 14/14 ca qua, mã 0 |
| Chạy tắt site-packages bằng `python -S` trong thư mục thử riêng | Tạo đề, chấm mẫu trống, sinh lời giải, chấm lời giải lần lượt trả 0, 1, 0, 0 |
| Đề 42 | Mẫu trống 0 điểm. Lời giải mẫu 100 điểm, giá trị 726,022904 nghìn đồng, cam kết 363,753425 trên quỹ 364 nghìn đồng |
| Sát ngưỡng | Đã kiểm hai bài khả thi đạt 79 và 80 điểm, tương ứng trượt và đạt |
| Tệp lỗi | Bác cả trường hợp tính lại mã đề sau khi sửa quỹ, khóa lặp trong bài tối ưu, bài trái đề, tệp quá cỡ, ghi đè và hai dạng vượt hạn mức |

Các ca kiểm nằm trong [test_p03_lab.py](test_p03_lab.py). Có thể chạy lại từ gốc theo README. Tệp thử tạm nằm trong phạm vi bài thực hành, không giữ bài đã giải trong thư mục sử dụng. Không cần bộ giải ngoài.

Giới hạn của bài là xác suất cho sẵn, toàn bộ thành viên trong nhóm đồng nhất và số nhóm nhỏ. Không đo tác động sau triển khai. Trình chấm kiểm đề theo seed, không xác minh danh tính người nộp hay quản lý phân công đề cho lớp. Chưa nghiệm thu độc lập.

## Mốc 5 · Chặn cờ lặp trước khi mở tệp

Bản trước đã chặn 24 tổ hợp lặp của các cờ dữ liệu bằng cơ chế kiểm tra từng đối số. Không tái hiện việc chọn nhầm bài nộp trong P03. Đã tái hiện một ngoại lệ ở cờ trợ giúp. Lệnh có `--help` trước lần lặp tiếp theo có thể in trợ giúp và kết thúc với mã 0.

Đã chuyển kiểm tra trong [cli.py](cli.py) lên trước khi phân tích toàn bộ lệnh, áp dụng cho `new`, `grade`, `solve` và trợ giúp. Cú pháp `--key value` và `--key=value` dùng chung tên cờ. Lặp cờ trả JSON lỗi, 0 điểm, `passed=false`, mã 1. Không đọc đề, nhập mô-đun lời giải hoặc ghi tệp trong trường hợp đó. Cách sinh đề, công thức, thang điểm và nghiệm mẫu giữ nguyên.

[Ba kiểm thử bổ sung](test_p03_lab.py) bao phủ 24 tổ hợp trên sáu vị trí cờ dữ liệu, lệnh có nhiều cờ trợ giúp, mẫu trống theo sau bởi đáp án, tệp đích mới và tệp sẵn có. Đã chặn hàm thực hiện lệnh khi kiểm thử để xác nhận từ chối trước thao tác tệp, đồng thời so từng byte trên đĩa khi chạy CLI. Trước sửa, bài kiểm cờ trợ giúp thất bại. Sau sửa, cả `python -m pytest training/labs/p03 -q` và `python -m unittest training.labs.p03.test_p03_lab` đạt 17/17, mã 0. Từng cờ trợ giúp đơn vẫn hoạt động. Chờ kiểm tra chéo trên phiên bản này.
