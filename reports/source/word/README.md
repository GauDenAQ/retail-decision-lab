# Tái tạo báo cáo Word

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng Python 3.12, python-docx 1.2.0 và lxml 6.1.1 trong môi trường riêng cho tài liệu. Tại thư mục gốc, chạy hai lệnh sau với môi trường này.

~~~sh
python reports/source/word/build.py
python reports/source/word/check.py
~~~

Chương trình ghi lại [Retail_Decision_Lab.docx](../../Retail_Decision_Lab.docx) từ các tệp đã có. Không cần chạy lại phép thử tải.

- [Kết quả đánh giá](../../evaluation.json) cung cấp các lượt dùng hạt kiểm tra, điểm từng phương án, khoảng tin cậy và số đo phụ. Quy tắc đối chứng lấy trung bình cao nhất trong mỗi bài, kể cả quy tắc cơ bản. Việc chọn quy tắc dựa trên kết quả đã quan sát chỉ phục vụ mô tả.
- [Bảng mở rộng](../../extended/summary.csv) và bốn tệp [P13](../../extended/P13.json), [P14](../../extended/P14.json), [P15](../../extended/P15.json), [P16](../../extended/P16.json) cung cấp số liệu cho phụ lục trang 6. Chương trình đối chiếu số lượt, phiên bản, phương án so sánh, điểm và khoảng bất định trước khi ghi bảng. Chỉ cộng số lượt giữa hai đợt, không cộng điểm của các bài khác đơn vị.
- [Ví dụ tích hợp](../../../docs/catalog.json) và [ghi chú phương pháp](../../../docs/INTEGRATION.md) cung cấp tình huống phát triển tách biệt. [Sổ nguồn](../../../research/sources.csv) cung cấp các liên kết dẫn chứng.
- [Đo tải P04](../../loads.json) và hai phép thử P01 trên [một triệu](../../scale/million.json) và [mười triệu khách giả lập](../../scale/ten-million.json) cung cấp thời gian toàn tiến trình và bộ nhớ đỉnh. [Thiết kế P01](../../../projects/P01/README.md) giải thích cách tạo 50 mã theo sáu nhóm và giới hạn một bậc giá mỗi nhóm cho từng khách. Kiểm tra lại ba khối mỗi lượt chỉ xác nhận các khối đó.
- [Đề xuất ngoại tuyến](../../../commercial/README.md) nêu giả định về thời gian và phạm vi thử.

Chương trình dừng nếu phát hiện thay đổi ảnh hưởng tới một số kết luận đã viết. Khi cập nhật thí nghiệm cần đọc lại từng nhận định, kiểm tra các liên kết và xem cả sáu trang trong phần mềm đích. Có thể xuất PDF tạm bằng Word rồi chạy pdftotext với tùy chọn -layout. Truyền đường dẫn tệp văn bản cho check.py bằng tham số --layout để kiểm số trang, cảnh báo, các số trên trang kết quả, số đo tải và phụ lục. Kiểm tra này không phát hiện mọi lỗi bố cục.
