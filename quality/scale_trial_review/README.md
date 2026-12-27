# Kiểm lại P01 từ từng dòng chào bán

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi khối có một giới hạn quỹ lũy kế. Một lịch chỉ kiểm tra quỹ ở cuối chiến dịch có thể tiêu tiền của đợt sau ngay trong đợt đầu. Câu hỏi của bộ kiểm là liệu mức tiết kiệm báo cáo có đi kèm một lịch khả thi và một cận tính trên **toàn bộ** đề xuất hay không.

## Tự thử trong kho mã

```sh
python -B -m pytest -q quality/scale_trial_review
python -B -m quality.scale_trial_review probe
python -B -m quality.scale_trial_review dry
```

Lệnh cuối dựng một lượt phát triển mới bằng mã nghiên cứu, ghi vào thư mục tạm rồi kiểm qua một đường tính riêng. Có một lần tạm dừng và nối. [Kết quả chín ca](development.json) được đối chiếu với [bằng chứng mẫu nhỏ](../stream_bound_review/results.json) và [mẫu lớn hơn](../stream_scale_review/results.json). Ba nhãn nội bộ `100k`, `1m`, `10m` là **tên bước** trong diễn tập. Khi `dry=true`, chỉ dùng cột `n` để đọc cỡ mẫu.

| Hồ sơ | Hạt | Đề xuất | Khoảng cũ G₀ | Khoảng mới G₁ | Khoảng khi chỉ giữ trần cuối | Số khối vượt trần lũy kế nếu bỏ kiểm giữa kỳ |
|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 17 | 17.792 | 4.050 | 346 | 129 | 2 |
| 1.000 | 42 | 17.712 | 12.634 | 374 | 374 | 0 |
| 1.000 | 59 | 17.376 | 2.534 | 497 | 23 | 1 |
| 20.000 | 17 | 358.708 | 5.507 | 263 | 789 | 1 |
| 20.000 | 42 | 356.306 | 980 | 280 | 280 | 0 |
| 20.000 | 59 | 354.346 | 8.997 | 193 | 193 | 0 |
| 50.000 | 17 | 890.776 | 29.482 | 651 | 368 | 4 |
| 50.000 | 42 | 891.000 | 2.296 | 680 | 832 | 1 |
| 50.000 | 59 | 885.724 | 30.425 | 400 | 378 | 1 |

Các khoảng đo bằng đồng dự báo, lấy cận trên trừ cận dưới. G₀, G₁ dùng đúng hai cặp trước dự phòng trong [giao thức](../../research/scale_trial/PROTOCOL.md). Cột kế tiếp dùng cặp cận đã chọn trong bài có trần cuối. Khoảng nhỏ chỉ cho biết lịch còn có thể cải thiện tối đa bao nhiêu. Hạt 42 ở cỡ 50.000 cho khoảng 832 đồng trong bài có trần cuối, rộng hơn 680 đồng khi giữ cả trần giữa kỳ. Điều này không mâu thuẫn với việc bỏ ràng buộc có thể làm tăng giá trị tối ưu.

Đã dựng và kiểm 3.789.740 dòng trên chín ca. Các kích thước dùng lại ba hạt 17, 42, 59 và có phần dữ liệu trùng nhau. Đây là phép thử phần mềm. Không có kết luận xác nhận từ những lượt này. [Mười một trường hợp lỗi](probe.json) gồm năm lỗi đã biết, thiếu cột, LP dừng sớm, trạng thái sai, thay dữ liệu, mã tìm giá không khớp và quay lùi mốc. Cả mười một đều bị chặn. Khi thử tích hợp trong cây con của thư mục đệm, bộ đọc từng từ chối 39 ca vì nơi ghi thử tạm vi phạm điều kiện đọc. Chuyển nơi dựng thử sang thư mục tạm hệ thống và đối chiếu đường dẫn nguồn tương đối với gốc kho. Vẫn từ chối đọc sổ riêng chưa xuất.

## Phạm vi kiểm độc lập

1. [Sổ](ledger.py) kiểm thứ tự các bước, mốc duyệt, thời gian, trần, thiếu hoặc thừa ca và dấu của **thứ tự** các hạt. Không lấy điểm từ bản tóm tắt để suy ngược việc đủ ca. Mỗi chuỗi dữ liệu được đối chiếu với biên nhận rồi kiểm lại sau khi chấm.
2. [Dữ liệu](profiles.py) dùng bộ sinh thế giới chung nhưng tự liệt kê họ sản phẩm, bậc, kênh, ngày, điều kiện và giá trị. [Lựa chọn](policy.py) tính lại lịch từ giá và giới hạn được lưu. Không huấn luyện, gọi hàm tối ưu hay đọc nhãn tương lai khi kiểm một gói đã xuất.
3. [Chứng thư](audit.py) kiểm phương án phối hợp và giá đối ngẫu cho tập cột hữu hạn, sau đó tính lại phần dư trên tất cả các dòng. Với giá giảm dần theo khối, tổng chênh giá nhân với từng trần chỉ dùng được khi giữ mọi trần lũy kế. Với trần cuối, phải dùng cùng giá theo thời gian. Xem [lập luận số học](../../research/scale_trial/README.md).
4. [Phép kiểm chính](common.py) cộng xác suất siêu bội theo truy hồi nguyên và so với 1/20 trước khi in số thập phân. Chỉ thực hiện suy luận trên đủ 30 hạt cam kết ở cỡ 100.000. Hai cỡ sau là phép đo tải lồng nhau.

Đây là kiểm tra nội bộ bằng mã riêng, vẫn dùng chung quy tắc, thư viện số và bộ sinh nền. Xác minh sổ cần các mốc công bố bên ngoài. Thời gian và RAM là số đo do tiến trình ghi, bộ đọc chỉ kiểm ngưỡng và tính nhất quán. Phép tính lại không chứng minh tính chân thực của máy đã khai, sự ngẫu nhiên khi tạo danh sách hạt hay giá trị kinh doanh thực tế.

## Kiểm gói đã công bố

Chỉ giải nén bản phát hành vào thư mục mới, giữ tệp đăng ký và các thư mục ca ở cùng cấp với sổ sự kiện. Dùng lệnh sau trong đúng phiên bản mã, với giá trị từ biên bản công bố. Không dùng đường dẫn thư mục riêng, thư mục đệm hay liên kết tượng trưng.

```sh
python -B -m quality.scale_trial_review published --export EXPORT --registration PIN --head HEAD --commit SHA --reviews REVIEW1,REVIEW2,REVIEW3 --stage 10m
```

Thay `EXPORT` bằng thư mục đã giải nén. Dấu `PIN` dành cho tệp đăng ký, `HEAD` dành cho sự kiện cuối và `SHA` là mã commit đã duyệt. Cần một dấu duyệt mỗi mốc theo thứ tự rút. Đổi mốc và số dấu khi chỉ có một hoặc hai mốc. Chỉ ghi nhận khi lệnh trả mã 0 với `verified=true`. Trường `confirmed` trả lời một câu hỏi thống kê khác. Đọc [bản kê nguồn](source.json) và [đề xuất ban đầu](../../research/stream_scale/NEXT.md) trước khi diễn giải.
