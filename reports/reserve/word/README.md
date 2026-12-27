# P04 · Dành bao nhiêu vốn cho phần bất định?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc báo cáo Word](Reserve_Review.docx) · [Giao thức](../../../research/reserve_trial/PROTOCOL.md) · [Bảng tổng hợp](../evidence/summary.json) · [Bảng từng phương pháp theo danh mục](../evidence/scores.csv)

## Đọc để bảo vệ kết luận

- Trang 1–4 giải thích lựa chọn trước khi nhìn kết quả và hai cổng theo thứ tự. Mỗi phương án có tối đa 38 biến cố trong 1.000 danh mục thì mới xét cận dưới t một phía của hiệu điểm bình quân. Số đếm là 28 cho đệm đều và 33 cho cách theo vùng. Cận dưới là +88,58 nghìn đồng.
- Trang 5–7 minh họa tại sao cần hỏi về khả năng bù vốn. So với đệm đều, cách theo vùng tăng trung bình 106,14 nghìn đồng về điểm và 355,08 nghìn đồng về mức thiếu trong đuôi 5% của phép thử phụ. Đơn vị tiền áp dụng cho **một danh mục 3.000 hồ sơ trong 12 tháng**. Hai cách cùng qua cổng tần suất chưa chứng minh hiệu quả ở cùng mức rủi ro. Các ca ở vị trí 19 và 757 được chọn sau khi xem kết quả.
- Trang 8–10 phân biệt chấm lại một quyết định với giải mới. Phép kiểm trên Windows của lô xác nhận và diễn tập 10 mã trên hai hệ điều hành có phạm vi khác nhau. Khi trình bày cá nhân, hãy phân biệt phần việc đã làm, kết quả mô phỏng và điều còn phải kiểm nếu tiếp cận dữ liệu thực.

## Dựng và đọc ngược

Từ gốc kho, dùng môi trường làm tài liệu riêng. Bản này dựng bằng CPython 3.12.16 với python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. Lệnh đầu ghi lại DOCX trong thư mục này. Sao lưu phần sửa trực tiếp trong Word trước khi dựng. Các lệnh dùng đường dẫn tương đối, dùng chung [bố cục Điều phối](../../dispatch/word/layout.py) và không khởi động bộ giải.

```console
python -B -X utf8 -m reports.reserve.word.build
python -B -X utf8 -m reports.reserve.word.check
```

Để kiểm trang in, xuất toàn bộ tài liệu bằng Microsoft Word sang PDF, giữ nguyên khổ Letter và phông Times New Roman. Ví dụ sau dùng pdfplumber 0.11.9 và đường dẫn PDF cục bộ sau khi xuất.

```console
python -B -X utf8 -m reports.reserve.word.check --pdf "reports/reserve/word/.cache/qa185/final/Reserve_Review.pdf"
```

Đọc ngược kiểm cấu trúc, một số hàng trọng yếu bằng trung bình tính lại từ CSV, 13 giá trị cột và nhãn nhóm từ hai sổ Excel cùng XML biểu đồ. Chương trình cũng so phần XML Word với bản dựng lại trong bộ nhớ. Kiểm PDF thêm tiêu đề, thông báo mô phỏng, số trang và nhãn cột. Mã thoát 0 khi khớp. Thay phiên bản thư viện hoặc lưu lại qua Word có thể làm đổi XML dù số không đổi.

## Dấu và phạm vi đối chiếu

[evidence.py](evidence.py) kiểm dấu sau khi chuẩn hóa xuống dòng LF. [Tệp khóa](../../../research/reserve_trial/FREEZE.json), [mô tả lô](../evidence/manifest.json), [thứ tự cam kết](../evidence/reserve-plan.json) và [nhật ký theo đợt](../evidence/reserve-execution.jsonl) cùng khớp. Nhật ký ghi đủ 40 đợt. Các dấu ràng buộc nội dung và thứ tự, tự chúng chưa xác thực thời điểm cam kết hay cách chọn đều.

| Đối tượng | SHA-256 |
|---|---|
| Danh sách theo thứ tự | `723743b8962da20419514f1e281cb603f287913a7f879a7e3d82b9ed64dddaf7` |
| Tệp khóa | `4db7ec217fe7aad23ad28ab77e67255cd31806116f86037b64b144b78f35ee8e` |
| Dấu cuối chuỗi | `acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430` |
| summary.json | `8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f` |
| scores.csv | `0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af` |
| DOCX bàn giao | `3e250a9f17abc97545010e080de204a883b609e477cae2009699c064099ede4a` |

[checks.json](checks.json) trích ba biên bản có sẵn của proof, origin và strict. Với từng phép kiểm, report là đối tượng JSON cuối nhật ký. Các trường start, elapsed_s và exit lần lượt lấy từ start, wall_s và exitcode của biên bản thời gian. Đã đối chiếu ba bản trích với bản gốc. Cả ba kết thúc với mã 0 và cùng dấu cuối, cùng dấu tổng hợp. Ba phép kiểm chạy chồng thời gian.

Chương trình đọc 15.000 dòng, đối chiếu mã và vị trí, kiểm phí, điểm, các thành phần kinh tế và mức nhạy, tính lại trung bình và sai số chuẩn theo cặp. Hiệu luôn lấy theo vùng trừ đệm đều. Trung bình đều ba tình huống cho một quan sát ở mỗi danh mục. Kiểm lại cận t bằng tích phân lượng giác, kiểm nhị thức theo truy hồi và đối chiếu [hai mốc 38, 39 bằng phân phối siêu bội](../../../quality/reserve_finite/evidence.json). Xem [đối chiếu Windows và Ubuntu](../../../quality/reserve_portability/README.md) cùng [từng quan sát diễn tập](../../../quality/reserve_portability/observed.json).

Việc dựng báo cáo không chạy lại ba kiểm toàn lô, không tải bản ghi chi tiết từng khoản và không xác minh độc lập từng ràng buộc vùng, cận đối ngẫu hay 2.048 lượt phụ. Các chi tiết đó dựa trên biên bản và kết quả đã cung cấp. Kết luận xác nhận giới hạn ở môi trường Windows AMD64, CPython 3.10.7, NumPy 2.2.6 và SciPy 1.15.3 đã khóa. Chưa có kiểm chứng bằng dữ liệu thật.

## Kiểm bản in và khả năng sửa

Đã xuất bằng Microsoft Word 16.0 và xem từng trang trong 10 ảnh PNG ở 96 dpi. Có 14 bảng Word và hai biểu đồ gắn sổ Excel. Thử riêng trên hai bản sao, đổi B2 thành 161 ở biểu đồ trang 4 và thành 17 ở biểu đồ trang 7, lưu và đọc lại ô nhúng cùng nhãn in. Dấu tệp gốc giữ nguyên. Thử thêm ba biến thể trong bộ nhớ gồm đảo dấu hiệu điểm, đổi giá trị lưu trong biểu đồ và đổi cảnh báo. Bộ kiểm đều phát hiện. Bản in, ảnh và các bản sao thử chỉ dùng để kiểm cục bộ.
