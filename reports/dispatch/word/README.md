# Điều phối lại trước khi thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Dispatch_Review.docx) có 10 trang, 10 bảng Word và hai biểu đồ Office sửa được. Trang 1 tóm tắt quyết định. Đọc trang 2–3 để chọn lịch cho ca 3701 trước khi xem trang 4. Trang 5 hướng dẫn chứng minh cận. Trang 6–8 phân biệt kết quả trên 100 danh mục với biến động từng lượt, trang 9–10 dành cho người điều phối buổi thực hành và phỏng vấn.

## Đọc bằng chứng

- [Giao thức ghép cặp](../../../dispatch/PROTOCOL.md) và [bảng quan sát](../../../dispatch/evidence/observations.csv) tách 100 danh mục khỏi [mẫu phát triển 3701](../../../docs/desk/examples/3701-combined.json). Mỗi danh mục gặp bốn thay đổi. Đối chứng là lịch có điểm kế hoạch cao nhất trong năm lựa chọn, xử lý hòa theo giao thức. Phép so sánh chính dùng ứng viên ban đầu, không đổi phương án theo kết quả cuối kỳ.
- [Hợp đồng](../../../dispatch/CONTRACT.md) và [thuật toán](../../../dispatch/ALGORITHM.md) quy định phí và chứng nhận cận. [Bộ kiểm lịch](../../../quality/replan/README.md) đánh giá chi tiết từng quyết định. [Mã R](../../../quality/dispatch_stats/verify.R) tính lại thống kê từ bảng. [Bàn điều phối](../../../desk/README.md) và [sổ cục bộ](../../../desk/LEDGER.md) giải thích khi nào có thể chốt hoặc tạm dừng.
- [Bộ đọc dữ liệu](evidence.py) kiểm năm dấu SHA-256 sau chuẩn hóa xuống dòng LF. Với ca 3701, kiểm lại sáu lịch theo khách, vùng, kỹ năng, thời lượng, quỹ, phí và điểm. Với mẫu xác nhận, kiểm từng nhóm sáu dòng, ngưỡng chi, số liên hệ, đối chứng đã chọn, phí, phân vị, đảo chiều và số chạm cận. Tính lại kiểm định t bằng tích phân lượng giác trên 99 bậc tự do, đối chiếu hai đầu khoảng. Duyệt toàn bộ tổ hợp trong ví dụ hai khách.
- Phần tính lại từ CSV không tái tạo mọi phân công của 400 lượt. Để kiểm cả kho lịch cần làm theo [hướng dẫn xác nhận](../../../dispatch/README.md). Phép nhân phí ở trang 8 giữ lịch và đối chứng cố định. Hai con số 25% và 50% là ví dụ nội suy theo cùng công thức. Không dùng mức phí mô phỏng để định giá dịch vụ thật.

## Dựng và kiểm bản in

Chạy tại thư mục gốc kho mã. Dùng môi trường tài liệu riêng với Python 3.12.16, python-docx 1.2.0, openpyxl 3.1.5 và lxml 6.1.1. Môi trường tính toán của dự án dùng Python 3.10. [Bố cục và biểu đồ](layout.py) kế thừa bản báo cáo 2.1, không phụ thuộc tệp Word cũ. [Mã dựng](build.py) tạo bản mới ở cùng thư mục, cần đóng tệp trước khi ghi.

```powershell
python -B reports/dispatch/word/evidence.py
python -B reports/dispatch/word/build.py
python -B reports/dispatch/word/check.py
python -B reports/dispatch/word/challenge.py
& ./reports/dispatch/word/render.ps1
python -B reports/dispatch/word/check.py --render-text .cache/dispatch-word/final.txt
```

[Kiểm gói](check.py) đối chiếu cả bảng tính nhúng, vùng dữ liệu, nhãn, bộ nhớ đệm biểu đồ, thuộc tính cá nhân, liên kết, số trang, đầu chân trang và văn bản từng ô. [Chín ca sửa sai](challenge.py) chạy trong bộ nhớ, gồm sửa một đồng, thay đối chứng, sai khoảng t, đổi quyết định, tăng thực chi, thu thêm phí, đổi công thức vùng, đổi số trong biểu đồ và thay nguồn liên kết. Các phép thử không sửa dữ liệu gốc.

[Mã xuất bản in](render.ps1) cần Windows, Word, Times New Roman và hai lệnh Poppler `pdftotext`, `pdftoppm` trên PATH. Chỉ mở báo cáo ở chế độ đọc trong phiên Word riêng. Mở từng ảnh `.cache/dispatch-word/final-01.png` đến `final-10.png` để kiểm trực quan sau khi dựng lại. Tệp `final.pdf` và ảnh chỉ phục vụ kiểm nội bộ.

Khi Excel không có phiên đang chạy, có thể kiểm khả năng sửa từng biểu đồ bằng [hai phép thử trên bản sao](edit_smoke.ps1). Mỗi lệnh mở riêng Word, kích hoạt bảng tính nhúng, sửa ô B2 trên bản sao, xuất trang kiểm chứng, đối chiếu nhãn và mã băm bản gốc, rồi đóng phiên thử. Chạy lần lượt.

```powershell
& ./reports/dispatch/word/edit_smoke.ps1 -Chart 1
& ./reports/dispatch/word/edit_smoke.ps1 -Chart 2
```

## Nhật ký kiểm bản bàn giao

- Dựng lặp và kiểm trong môi trường tài liệu nêu trên, mã thoát 0. SHA-256 DOCX `1248cb5b7048bcb670f7355f268e30fb7ba6546a780483a93847535d0292673d`. Các trường tác giả, công ty và người sửa trống. Chỉ có hai liên kết web do người đọc chủ động mở, không cần kết nối tới tệp bảng tính ngoài.
- Word 16.0 xuất 10 trang, kiểm trực quan từng ảnh 108 dpi. Khi xuất lần hai, cả 10 ảnh có cùng mã băm với lần đầu trên cùng bản DOCX. Thử sửa riêng từng biểu đồ trên bản sao thành công. Nhãn thứ nhất đổi từ 33 thành 37, nhãn thứ hai đổi từ −3.561 thành −2.999. Bản bàn giao giữ nguyên.
- Từ môi trường dự án, `python -m desk.examples` kiểm đủ 12 ví dụ, `python -m dispatch.publication verify` khớp 2.400 dòng, `python -m pytest -q dispatch/test_counterexample.py` qua một ca, đều trả mã 0. Tự gọi bộ giải cho phản ví dụ 510 khách đạt 100, cận 198. Lệnh R ở trang 10 dẫn tới [biên bản kiểm đã có](../../../quality/dispatch_stats/README.md). Phiên dựng Word không có `Rscript` trên PATH, nên số liệu được tính lại bằng Python riêng. Chưa kiểm hình thức trên trình đọc khác Word.
