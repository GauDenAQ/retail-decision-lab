# Báo cáo Word Decision Studio

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo 10 trang](../Decision_Studio.docx) dành cho quản lý sản phẩm, kỹ sư và người học. Trang 1 so sánh sáu quyết định. Trang 2–8 giải thích kết quả, thất bại và điều kiện đổi dấu. Trang 6 dùng thí nghiệm khám phá riêng. Trang 9 ghi biên bản cặp 87. Trang 10 đề xuất thử tiếp ngoại tuyến và bài tập tái lập. Đường dẫn Studio trong Word là địa chỉ dự kiến.

## Dựng lại

Dùng môi trường tài liệu riêng có Python 3.12, python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. Chạy từ gốc kho với trình Python của môi trường này. Không cần cài các gói trên vào môi trường mô phỏng.

```powershell
python -B reports/studio/word/build.py
python -B reports/studio/word/check.py
```

Lệnh dựng ghi `reports/studio/Decision_Studio.docx`. Đóng tệp Word trước khi chạy. Nguồn nằm trong [build.py](build.py) và phần kiểm tra trong [check.py](check.py). [Bảng xác nhận](../../../evidence/paired.csv), [thống kê](../../../evidence/summary.json), [thuyết minh](../../../evidence/REPORT.md), kế hoạch hạt, [biên bản](../../../evidence/round1/README.md) và [thí điểm riêng](../../../pilots/retention/summary.json) phải cùng phiên bản nghiên cứu.

Khi số liệu thay đổi, trình dựng dừng để người biên tập kiểm tra lại diễn giải. Chỉ cập nhật bảng `EXPECTED` trong nguồn sau khi xác minh kết luận, các ví dụ, đơn vị, giới hạn và nguồn. Mã băm đầu vào chuẩn hóa xuống dòng CRLF thành LF. Trình dựng tính lại trung bình, độ lệch chuẩn, khoảng t, số thắng, hòa, thua và hiệu chỉnh Holm từ p hai phía đã lưu. Mã kiểm tra đọc lại Word, từng bảng, dải ô Excel, bộ nhớ đệm biểu đồ, liên kết, cảnh báo và trường danh tính. Đây là kiểm tra báo cáo. Để tái kiểm các quyết định mô phỏng, dùng hướng dẫn cuối [báo cáo bằng chứng](../../../evidence/REPORT.md).

## Kiểm trang trên Windows

Cần Microsoft Word, phông Times New Roman và Poppler có `pdftotext`, `pdftoppm` trên PATH. Mã PowerShell mở Word ở chế độ chỉ đọc, xuất bản kiểm tra vào `.cache/word2` và đóng phiên Word vừa tạo.

```powershell
& ./reports/studio/word/render.ps1
python -B reports/studio/word/check.py --render-text .cache/word2/final.txt
```

Mở từng ảnh `final-01.png` đến `final-10.png`, kiểm đầu trang, số trang, tiếng Việt, bảng, biểu đồ, đơn vị và trang kết. Trong Word, kiểm khả năng sửa dữ liệu trên bản sao riêng cho mỗi biểu đồ. Chọn biểu đồ, mở Edit Data, sửa tạm ô B2 rồi đối chiếu nhãn cột đầu và đóng bản sao không lưu. Hai biểu đồ dùng tệp XLSX nhúng.

## Biên bản kỹ thuật

- Đã dựng hai lần bằng Python 3.12.16 trong môi trường tài liệu, cùng SHA-256 `5016aebd7677b7d48bb908f69d1f656f6fe00fd5bf81e21122f175de85c077e9`.
- Đã mở bằng Word 16.0 và xem từng trang trong 10 ảnh ở 108 dpi. Kết xuất lại bằng [render.ps1](render.ps1) cho mười ảnh trùng từng byte. Chưa xác nhận bố cục trên LibreOffice.
- Đã kiểm 8 bảng, 2 biểu đồ và 2 bảng tính nhúng. Thử trên hai bản sao riêng qua Word, đổi ô B2 của biểu đồ vốn từ 53 thành 60 và biểu đồ thí điểm từ 30.661 thành 30.668. Nhãn dữ liệu thay đổi tương ứng. Tệp bàn giao giữ nguyên số gốc.
- Các trường tác giả, người sửa cuối, công ty và người quản lý trong DOCX và XLSX không lưu danh tính. Hai liên kết bên ngoài trỏ tới kho mã và địa chỉ dự kiến của Studio. Phép kiểm cấu trúc không xác nhận trạng thái xuất bản.

