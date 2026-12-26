# Tái lập các phép thử

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng [hướng dẫn cài đặt](../README.md) tại thư mục gốc. Khuyến nghị một bản sao sạch để phân biệt kết quả của bạn và tệp đã công bố. Python 3.10, bản khóa phụ thuộc, bộ xử lý 64 bit. Phiên tham chiếu chạy Windows 11, CPU i5-12400F, RAM 31,84 GiB. Các lệnh CLI đặt số luồng thư viện tính toán bằng 1. Giữ tối thiểu 5 GiB RAM trống trước khi chạy thử tải lớn. Không chạy đo tải đồng thời.

## Đọc và kiểm tệp đã công bố

```sh
python -m pip check
python -m pytest -q
python tools/review_evidence.py
python tools/release.py
python reports/source/slides/verify.py
```

Lệnh review_evidence so 13 biên bản với vân tay mã và các tệp kiểm thử độc lập. Giữ nguyên byte tệp bằng chứng khi tải về. release.py tái tính các so sánh và xuất lại [FINAL.md](../FINAL.md), [summary.csv](../runs/summary.csv) từ bằng chứng khóa. Việc chạy mã kiểm thử cũ không tạo ra một đợt đánh giá bên ngoài mới.

## Chạy mới từ đầu

```sh
python tools/acceptance.py
python tools/evaluate.py
python tools/reconcile.py
python tests/test_counterchecks.py
python tools/load_study.py
python tests/independent/review.py all
python tests/independent/review.py --check-latest all
python tools/build_demo.py
```

- Dùng các lệnh trong bản sao riêng. Chúng ghi đè báo cáo tổng hợp được sinh tự động và 44 kết quả trang web tại bản sao đó. Mọi lần chạy chi tiết đi vào thư mục mới. Không trộn hồ sơ các phiên bản.
- [Cấu hình](../configs/evaluation.json) tách seed phát triển 42–51 và đánh giá 3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661. Bốn bài chính dùng cả mười, tám bài sau lấy năm đầu. Nếu đổi thuật toán sau khi xem kết quả, cần chọn trước một tập xác nhận mới và công bố thay đổi.
- acceptance.py chạy 15 lệnh gồm kiểm tra giao diện dòng lệnh, bài học, xuất 14 bảng và 5 lượt liên thông. evaluate.py lưu đầu vào, lựa chọn và báo cáo theo đường dẫn runs / mã lượt / seed / Pxx. Mỗi lệnh in mã lượt. `python lab.py audit ĐƯỜNG_DẪN_THƯ_MỤC_PXX` đọc lại bằng chứng. reconcile.py tính độc lập từng dòng của P01, P03 và P07. test_counterchecks.py dùng bộ công thức riêng cho bốn bài chính và một ca vốn bất lợi.
- Sau khi thay phiên bản, người đánh giá phải xem xét lại toàn bộ kết quả trước khi xuất biên bản bằng `python tools/review_evidence.py --export`. Phải tái tạo cả bộ đo tải theo khối trước khi gộp thành báo cáo mới. Tên lượt, thời gian, RAM và nghiệm hòa có thể khác. So sánh điểm, cấu hình, vi phạm và trạng thái dừng. Không lấy một lần chạy để ước lượng độ trễ đuôi.

## Kiểm tra 10 triệu khách theo khối

Trên PowerShell đặt `$env:PYTHONPATH = "src"`. Trên Linux đặt `export PYTHONPATH=src`. Để kiểm một khối cùng toàn sổ của bản phát hành, chạy lệnh đầu bên dưới. Các lệnh sau tạo lượt hoàn toàn mới theo thứ tự tăng tải.

```sh
python -m projects.P01.stream --replay reports/scale/ten-million --index 999
python -m projects.P01.stream --n 1000 --block 1000 --exact
python -m projects.P01.stream --n 1000 --block 250 --exact
python -m projects.P01.stream --n 50000 --products 50 --block 10000 --seed 42
python -m projects.P01.stream --n 1000000 --products 50 --block 10000 --seed 42
python -m projects.P01.stream --n 10000000 --products 50 --block 10000 --seed 42
```

Mỗi lượt có một sổ độc lập. Để xuất gói tương ứng, chạy `python tools/scale.py THƯ_MỤC_LƯỢT` cho bốn cỡ single, split, million, ten-million. Lượt 50.000 chỉ để ước lượng tài nguyên, không đưa vào báo cáo cuối. Tệp blocks.jsonl lưu dấu vân tay của từng khối. So khớp từng byte có thể nhạy với nền tảng và bản thư viện. Trên máy khác, nếu phát lại khác dấu vân tay, giữ cả hai bộ bằng chứng để so sánh, không tự đánh dấu đạt.

## Đọc kết quả

[Phản ví dụ và độ nhạy](../research/CHALLENGE.md) giải thích các trường hợp có thể làm đổi quyết định. [Nghiên cứu nghiệp vụ](../RESEARCH.md) phân biệt căn cứ A–D. Các bảng study.csv trong bốn thư mục chính là thí nghiệm phát triển, tách khỏi báo cáo đánh giá khóa. Xem README và experiment.py của mỗi bài để dựng lại. [Cách chấm](../training/README.md) có cả lỗi nghiêm trọng buộc kiểm lại.
