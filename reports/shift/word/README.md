# P07 · Đổi lịch khi ca đang diễn ra

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc báo cáo Word](Shift_Review.docx) · [Đối chiếu theo trang](manifest.json) · [Thiết kế thí nghiệm](../../../research/shift_assignment/PROTOCOL.md) · [Kiểm chéo](../../../quality/shift_review/README.md)

## Dùng khi thuyết trình

- Trang 1–4 đặt người đọc vào phút 125. Hỏi ai còn được nhận việc và hai khoản nào có thể cùng phát sinh khi đổi người. Tách rõ giờ đã hẹn bắt đầu với hạn hoàn tất.
- Trang 5 che bảng cuối trước khi chọn thứ tự cho ca viết tay `spill`. Người đọc có thể tự tính cả chín cặp thời lượng. Trang 6–8 đi từ 30 ca thiếu người đến hồ sơ 26 ở ca 19727.
- Trang 9–11 tách phần phân tích sau quan sát. Thử đơn giá 12.500 đồng mỗi hẹn, rồi thay điều kiện tính phí. Ở ca 19721, thử thay phân phối đồng thời trong khi giữ nguyên phân phối từng việc. Trang 12 nêu giới hạn và đề xuất đánh giá tiếp.

Hiệu chính bằng `candidate − reference`. Tiền tính theo đồng mô phỏng. Mẫu phát triển dùng hạt 19701–19730 lặp lại theo tình huống. Số hẹn gộp dùng mẫu số là hẹn gốc chưa bắt đầu lúc chốt. Kết quả chưa được xác nhận ngoài mẫu. Việc đề xuất chạy song song chưa phải một lần triển khai.

## Hai chi tiết cần giữ khi đối chiếu

- Trang 6 dùng hệ số t với 29 bậc tự do là 2,045229642132703 và hiệu điểm từng cặp trước làm tròn. Nếu thay bằng 2,04523 ngay khi tính thì đầu dưới sẽ hiển thị −40,46 thay vì −40,45 đồng/ca.
- Trang 12 có một ca chạm cận danh nghĩa trong 30 ca thiếu người. Đó là ca 19730, với hai dòng `BOUND_MET` trùng lịch ở mức 2.037.058 đồng. Bộ kiểm so cả năm dòng mỗi ca và so trực tiếp `decisions.reference` với `diagnostics.screen`. Lịch `candidate` không chạm cận danh nghĩa trên 30 ca này.

## Tái dựng

Chạy từ gốc kho. Phần Word đã thử với Python 3.12, python-docx 1.2.0, openpyxl 3.1.5 và lxml 6.1.1. Đọc PDF cần thêm pdfplumber 0.11.9. Lệnh đầu chỉ đọc. Lệnh thứ hai tạo lại cả Word và manifest, sẽ thay tệp cùng tên. Nếu có biên tập thủ công, giữ một bản riêng trước khi dựng.

```sh
python -B -X utf8 -m reports.shift.word.build --check
python -B -X utf8 -m reports.shift.word.build
```

- [evidence.py](evidence.py) chỉ đọc đầu vào của kho, không gọi bộ xếp. Tệp kiểm dấu gói phát triển, đối chiếu CSV với sổ từng việc, tính lại hiệu theo cặp, khoảng t mô tả, các hẹn thay đổi, kỳ vọng theo phân số và ca viết tay. Để tính **trung bình** khi có nhiễu chung, tính kỳ vọng cho từng người rồi cộng. Để tính **xác suất thua** phải giữ ghép cặp trong từng vùng. Báo cáo lấy phân số từ `posthoc/correlation.csv`, đối chiếu với `quality/shift_review/cluster.csv`. Kiểm định phân phối đầy đủ dùng lệnh kiểm chéo bên dưới.
- [build.py](build.py) dùng cấu trúc Word chung ở [layout.py](../../dispatch/word/layout.py), tạo 15 bảng và 2 biểu đồ Word có bảng Excel riêng. Chọn biểu đồ trong Word rồi dùng **Chart Design → Edit Data** trên bản sao. Lệnh `--check` đọc ngược văn bản, bảng, chuỗi, nhãn và ô dữ liệu nhúng. Cấu trúc và XML được so với bản dựng trong bộ nhớ. Việc Word lưu lại tệp hoặc đổi phiên bản thư viện có thể làm XML thay đổi.
- [manifest.json](manifest.json) ghi dấu SHA-256, đường dẫn tương đối, phép tính, số trong lời văn, bảng và dữ liệu biểu đồ theo từng trang. Dấu của văn bản chuẩn hóa CRLF thành LF. Dấu tệp ZIP và Word dùng đúng byte. Khi chứng cứ đổi, kiểm nguồn trước khi tạo lại. Không dùng dấu để chứng minh ai đã chạy bộ giải.

## Kiểm nguồn và bản in

Trong môi trường nghiên cứu theo `requirements.lock` đã kiểm bằng Python 3.10, một luồng. Không cần dựng lại lịch hay sinh dữ liệu mới.

```sh
python -B -X utf8 -m research.shift_assignment check
python -B -X utf8 -m research.shift_assignment example spill
python -B -X utf8 -m quality.shift_review --check
python -B -X utf8 -m quality.shift_review --case 19727 absence
python -B -X utf8 -m quality.shift_review --case 19721 cluster
python -B -X utf8 -m pytest -p no:cacheprovider -q quality/shift_review research/shift_assignment
```

Đã đối chiếu 128 bản ghi, 96 lần lập lịch và 600 dòng điểm phát triển. Hai bộ kiểm thử có 84 phép thử đạt. Bộ dựng tài liệu chỉ cộng lại chứng thư nguyên từ các thành phần đã lưu. Kiểm quy hoạch động, giờ khóa, khả thi và diễn biến tìm kiếm thuộc gói kiểm chéo. Không có chứng minh tối ưu toàn cục của lịch theo kỳ vọng.

Xuất PDF từ Word ở thư mục tạm, sau đó chạy lệnh dưới đây với vị trí PDF tương ứng.

```sh
python -B -X utf8 -m reports.shift.word.build --check --pdf .cache/shift-word208/v3/Shift_Review.pdf
```

Đã xuất bản kiểm bằng Word 16 trên Windows, xem ảnh 12 trang, đối chiếu tiêu đề, nhãn mô phỏng, số trang, chữ số trong lời văn và bảng, nhãn cột. Hai bản sao thử sửa ô B2 của biểu đồ trang 6 từ 14 thành 17 và trang 9 từ 538 thành 645. Đã đọc lại các ô và nhãn trên bản in thử. Các số thử không thuộc báo cáo. Không kèm PDF hoặc bản sao thử trong thư mục này.

Kiểm chữ số trên PDF theo từng trang không xác định vị trí của từng chữ số trong ảnh. Cần xem lại bố cục khi đổi phông chữ, đổi phần mềm hoặc sửa tài liệu. Chưa kiểm phân trang với trình đọc khác.
