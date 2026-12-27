# P02 · Nhật ký bàn giao bài tự chấm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi

Bài học ngoại tuyến độc lập về thiết kế biểu phí mới. Quyết định trước kỳ, khách tự chọn duy nhất một phương án, điều kiện miễn theo bình quân ba cửa sổ 30 ngày đã biết. Kỳ dự báo 12 tháng. So hai mục tiêu trên cùng tập biểu phí, luôn có KEEP. Không dùng dữ liệu hay hạt xác nhận của dự án.

## Mốc 3 · Chờ kiểm tra độc lập

Trạng thái **SELF_CHECKED**. Mã và đề đã chuyển cho người kiểm tra chéo. Phạm vi sửa riêng `training/labs/p02/`. Chưa sửa mục lục chung của các bài. Không ghi bài nộp đã giải vào thư mục học viên. Chưa có bằng chứng từ khách hàng thật.

| Kiểm tra ở gốc kho | Quan sát | Mã |
|---|---|---:|
| `python -B -S -m unittest training.labs.p02.test_p02_lab` | 16 phép thử, gồm kiểm từng khách × 12 tháng cho cả 30 biểu của đề 42 trong hai kịch bản | 0 |
| `python -B -m pytest -p no:cacheprovider -q training/labs/p02` | Cùng 16 phép thử qua bằng pytest | 0 |
| `python -B -S -m training.labs.p02.answers.crosscheck` | 101 đề từ 0 đến 100, 3.030 biểu, 2.521 biểu vừa quỹ, 6.060 sổ tiền đối chiếu | 0 |
| `python -B -S -m training.labs.p02.answers.experiments` | Đảo thứ hạng, tăng phí mất khách, điều kiện bất lợi khiến KEEP thắng và phép kiểm nhân quy mô | 0 |

Đã thực thi bằng Python 3.10.7 ở Windows. Dùng các tiến trình Python riêng với `-B -S`, bỏ `PYTHONPATH`, tạo thư mục tạm có dấu. `new` trả 0, chấm mẫu trống trả 1, tạo bản KEEP từ starter trả 0, chấm bản này ở đề 42 trả 1 với 0 điểm, sinh lời giải trả 0, chấm lời giải trả 0 với 100 điểm. Thử ghi đè đề và bài nộp đều bị chặn, mã 1. Đã kiểm riêng bài nộp 79 điểm trượt và 80 điểm đạt. Chưa thử trên Linux hoặc Python 3.13 trong lần bàn giao này.

## Mốc 2 · Kiểm đối chứng

[Đề tự học](README.md) và [mã khởi đầu](starter.py) tách khỏi [lời giải](answers/README.md). Bộ chấm tính thay đổi từng dòng tiền bằng số nguyên. Lời giải tính chênh lệch hai sổ tuyệt đối bằng phân số. So sánh trên đề 0 đến 100 cho 88 đề mà quyết định thận trọng tăng nghiêm ngặt giá trị thấp nhất so với quyết định cơ sở được chọn đầu tiên. Dãy đề thiết kế để luyện tập, không ước lượng hiệu quả chính sách.

Điểm tăng thêm cơ sở của đề 42 là 193.351.800 đồng theo A3+B3+C3. A3+B3+C2 đạt mức thấp nhất 58.783.000 đồng. Thuật toán chỉ xét lưới công khai, không mô phỏng hành vi thay đổi gói giữa kỳ. Phép nhân 1.000 lần chỉ dùng 12 nhóm có trọng số. Không coi đây là phép đo thời gian với dữ liệu từng khách.

## Mốc 1 · Đề, sổ tiền và giới hạn quỹ

Đã tạo [dữ liệu](domain.py), [CLI](cli.py) cùng giao diện với P03 và [bộ chấm](grading.py). Lưới mô phỏng ban đầu dùng quỹ 90 triệu đồng. Tất cả biểu khả dụng của đề 42 đều vừa quỹ đó. Để học viên phải kiểm cả kịch bản xấu, chốt bài tập ở 78 triệu đồng. Giữ mức 90 triệu cho bài mở rộng. Đây là lựa chọn sư phạm dựa trên ca minh họa, không dùng để xác nhận hiệu quả thương mại.
