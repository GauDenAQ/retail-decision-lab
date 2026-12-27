# RDL-30 · Bàn giao bài thực hành P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**SELF_CHECKED.** [Đề học viên và lệnh chạy](README.md) · [Bộ chấm](cli.py) · [Kiểm thử](test_p04_classroom.py) · [Lời giải riêng](answers/README.md).

Bài tập độc lập dùng Python 3.10 và thư viện chuẩn. Không dùng dữ liệu ngoài, không gọi bộ giải P04 cũ hoặc các nghiên cứu mới. Thư mục `answers/` chỉ cần cho lệnh `solve` và bộ kiểm thử lời giải. Hai lệnh `new` và `grade` không nhập mô-đun đáp án. Khi phát bài trước buổi chữa, có thể chỉ cung cấp đề, tệp nộp chưa giải và hướng dẫn học viên.

## Sửa lỗi lặp tham số sau kiểm tra chéo

- Đã tái hiện việc `grade --case case.json --submission submission.json --submission=answer.json` lấy đáp án cuối thay cho bài trống và trả 100 điểm. Nguyên nhân là cách lưu đối số mặc định của argparse giữ giá trị cuối.
- Hàm `unique_options` kiểm tra trước khi phân tích lệnh, tạo đề, mở tệp, nhập lời giải hoặc ghi dữ liệu. Từ chối lặp `--seed`, `--out`, `--case`, `--submission` và các dạng trợ giúp lặp. Dấu bằng trong giá trị đường dẫn vẫn hợp lệ. Lệnh tái hiện hiện trả JSON có 0 điểm, `passed=false`, mã thoát 1 và thông báo tham số lặp.
- Hai kiểm thử hồi quy mới kiểm 48 tổ hợp lặp tùy chọn nghiệp vụ trên ba lệnh, gồm bốn cách phối hợp dấu bằng với khoảng trắng và hai trường hợp giá trị giống hoặc khác nhau. Kiểm thêm trợ giúp lặp, chặn trước khi đọc/ghi, thay nhầm bài trống và chuyển hướng đầu ra. Các tệp ban đầu giữ nguyên.
- Sau sửa, `python -B -S -m unittest training.labs.p04.test_p04_classroom -v` và `python -m pytest training/labs/p04 -q -p no:cacheprovider` đều đạt 11/11, mã thoát 0. Không đổi đề, công thức, ngưỡng điểm hay bộ giải. Chờ kiểm tra chéo lại trên mã mới.

## Kết quả kiểm tra ban đầu

- `python -m unittest training.labs.p04.test_p04_classroom -v` và `python -m pytest training/labs/p04 -q` cùng đạt 9/9, mã thoát 0. Pytest chỉ là công cụ chạy thử thứ hai.
- Đã gọi CLI từ gốc kho với thư mục thử tạm trong gói. Seed 42 tạo đúng hai tệp JSON và mọi hành động ban đầu là null. Mã thoát lần lượt là 0 khi tạo, 1 khi chấm tệp chưa điền, 0 khi sinh nghiệm mẫu và 0 khi chấm nghiệm mẫu. Kết quả mẫu đạt 100 điểm. Thu ròng 373, vốn 1.342, vốn vùng A/B/C tương ứng 301/285/756, EL 152 nghìn đồng, 2 lượt rà soát.
- Vét cạn độc lập bằng Decimal đủ 98.304 tổ hợp mỗi seed 0, 42 và 2.147.483.647. Giá trị tối ưu trùng bộ chấm ghép vùng và lời giải nhánh cận. Đã kiểm tra mức 79 trượt, 80 đạt và các cặp chạm trần / vượt một đơn vị cho cả vốn tổng, vốn vùng, EL và công suất.
- Đã thử đề giả tính lại SHA-256, sai phiên bản, bài khác seed, trùng người, sai hành động, nộp thêm điểm, tệp quá lớn, JSON lỗi, khóa trùng, seed âm hoặc vượt miền và các đích ghi đã tồn tại. Mọi ca trên bị từ chối, không ghi đè đề hoặc tệp nộp cũ.

## Giới hạn

Mã đề gắn với cấu hình và seed, không xác thực người nộp. Khi giao đề cố định, chấm bằng bản đề do giảng viên giữ. Bộ chấm và bộ giải mẫu dùng chung hàm tính dòng tiền nên kiểm thử dùng phép tính độc lập khác cách biểu diễn. Bài học không mô phỏng biến động sau lập kế hoạch. Tham số là giả định đào tạo. Chưa có nghiệm thu độc lập hoặc kiểm thử tích hợp toàn bộ các bài học.
