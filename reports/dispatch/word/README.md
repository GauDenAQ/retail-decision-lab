# Điều phối lại trước khi thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Dispatch_Review.docx) có 10 trang, 10 bảng Word và hai biểu đồ Office sửa được. Trang 1 tóm tắt quyết định. Đọc trang 2–3 để chọn lịch cho ca 3701 trước khi xem trang 4. Trang 5 hướng dẫn chứng minh cận. Trang 6–8 phân biệt kết quả trên 100 danh mục với biến động từng lượt, trang 9–10 dành cho người điều phối buổi thực hành và phỏng vấn.

## Danh sách chặn và số việc phải hủy

Theo [giao thức, mục Bốn tình huống ghép cặp](../../../dispatch/PROTOCOL.md#bốn-tình-huống-ghép-cặp), [hàm chọn mã](../../../dispatch/market.py) lấy tỷ lệ trên toàn danh mục trước khi xét lịch và trạng thái đồng ý. Trường `blocked` ghi các mã bị chặn. Trường `withdrawn` trong sổ thay đổi chỉ đếm việc cũ phải hủy bắt buộc. Tên kịch bản `withdrawals` được trình bày là “Chặn liên hệ” trong các bảng, biểu đồ và bảng tính nhúng. Hai tỷ lệ 10% và 6% cho biết phần danh mục bị chặn.

Trong ca 3701 Kết hợp, đối chiếu lại từng mã với cờ `consent` do [bộ sinh](../../../src/retail_lab/world.py) tạo trước thay đổi và với [lịch gốc](../../../docs/desk/examples/3701-combined.json) cho bảng sau.

| Trong nhóm bị chặn | Đã đồng ý từ đầu | Chưa đồng ý | Tổng số mã |
|---|---:|---:|---:|
| Có lịch cũ | 16 | 0 | 16 |
| Không có lịch cũ | 36 | 8 | 44 |
| Tổng | 52 | 8 | 60 |

Chỉ 16 việc phải hủy do bị chặn, phí bằng 0. Cả sáu lịch mới đều chỉ chứa khách đã đồng ý ban đầu và không bị chặn. Với lịch Tính phí khi xếp, từ 335 việc cũ trừ 16 việc hủy bắt buộc, trừ 1 việc bỏ chủ động và thêm 4 việc mới được 322 việc. Phí đổi lịch vẫn là 1 × 600 + 6 × 200 + 2 × 50 = 1.900 đồng. Việc sửa giải thích không làm thay đổi điểm hay kết quả so sánh.

## Đọc bằng chứng

- [Giao thức ghép cặp](../../../dispatch/PROTOCOL.md) và [bảng quan sát](../../../dispatch/evidence/observations.csv) tách 100 danh mục khỏi [mẫu phát triển 3701](../../../docs/desk/examples/3701-combined.json). Mỗi danh mục gặp bốn thay đổi. Đối chứng là lịch có điểm kế hoạch cao nhất trong năm lựa chọn, xử lý hòa theo giao thức. Phép so sánh chính dùng ứng viên ban đầu, không đổi phương án theo kết quả cuối kỳ.
- [Hợp đồng](../../../dispatch/CONTRACT.md) và [thuật toán](../../../dispatch/ALGORITHM.md) quy định phí và chứng nhận cận. [Bộ kiểm lịch](../../../quality/replan/README.md) đánh giá chi tiết từng quyết định. [Mã R](../../../quality/dispatch_stats/verify.R) tính lại thống kê từ bảng. [Bàn điều phối](../../../desk/README.md) và [sổ cục bộ](../../../desk/LEDGER.md) giải thích khi nào có thể chốt hoặc tạm dừng.
- [Bộ đọc dữ liệu](evidence.py) kiểm năm dấu SHA-256 của dữ liệu và dấu nguồn bộ sinh sau chuẩn hóa xuống dòng LF. Với ca 3701, hàm `consent_groups` dựng lại 1.000 cờ đồng ý, kiểm dấu dãy cờ và xếp độc lập các mã theo ưu tiên cố định. Kiểm đúng danh sách 60 mã, từng giao với lịch cũ và sáu lịch mới, sau đó kiểm vùng, kỹ năng, thời lượng, quỹ, phí và điểm. Với mẫu xác nhận, kiểm từng nhóm sáu dòng, ngưỡng chi, số liên hệ, đối chứng đã chọn, phí, phân vị, đảo chiều và số chạm cận. Tính lại kiểm định t bằng tích phân lượng giác trên 99 bậc tự do, đối chiếu hai đầu khoảng. Duyệt toàn bộ tổ hợp trong ví dụ hai khách.
- Phần tính lại từ CSV không tái tạo mọi phân công của 400 lượt. Để kiểm cả kho lịch cần làm theo [hướng dẫn xác nhận](../../../dispatch/README.md). Phép nhân phí ở trang 8 giữ lịch và đối chứng cố định. Hai con số 25% và 50% là ví dụ nội suy theo cùng công thức. Không dùng mức phí mô phỏng để định giá dịch vụ thật.

## Dựng và kiểm bản in

Chạy tại thư mục gốc kho mã. Dùng môi trường tài liệu riêng với Python 3.12.16, NumPy 2.3.5, python-docx 1.2.0, openpyxl 3.1.5 và lxml 6.1.1. Môi trường tính toán của dự án dùng Python 3.10. [Bố cục và biểu đồ](layout.py) kế thừa bản báo cáo 2.1, không phụ thuộc tệp Word cũ. [Mã dựng](build.py) ghi lại tệp Word ở cùng thư mục, cần giữ riêng bản chỉnh tay và đóng tệp trước khi ghi.

```powershell
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
python -B reports/dispatch/word/evidence.py
python -B reports/dispatch/word/build.py
python -B reports/dispatch/word/check.py
python -B reports/dispatch/word/challenge.py
& ./reports/dispatch/word/render.ps1
python -B reports/dispatch/word/check.py --render-text .cache/dispatch-word/final.txt
```

[Kiểm gói](check.py) đối chiếu cả bảng tính nhúng, vùng dữ liệu, nhãn, bộ nhớ đệm biểu đồ, thuộc tính cá nhân, liên kết, số trang, đầu chân trang và văn bản từng ô. [Mười lăm ca sửa sai](challenge.py) chạy trong bộ nhớ. Chín ca đầu gồm sửa một đồng, thay đối chứng, sai khoảng t, đổi quyết định, tăng thực chi, thu thêm phí, đổi công thức vùng, đổi số trong biểu đồ và thay nguồn liên kết. Sáu ca bổ sung thay mã chặn nhưng giữ số lượng, thêm mã chưa đồng ý, tính nhầm số hủy bắt buộc, sửa hai số đếm trạng thái đồng ý và thay nhãn tình huống. Các phép thử không sửa dữ liệu gốc.

[Mã xuất bản in](render.ps1) cần Windows, Word, Times New Roman và hai lệnh Poppler `pdftotext`, `pdftoppm` trên PATH. Chỉ mở báo cáo ở chế độ đọc trong phiên Word riêng. Mở từng ảnh `.cache/dispatch-word/final-01.png` đến `final-10.png` để kiểm trực quan sau khi dựng lại. Tệp `final.pdf` và ảnh chỉ phục vụ kiểm nội bộ.

Khi Excel không có phiên đang chạy, có thể kiểm khả năng sửa từng biểu đồ bằng [hai phép thử trên bản sao](edit_smoke.ps1). Mỗi lệnh mở riêng Word, kích hoạt bảng tính nhúng, sửa ô B2 trên bản sao, xuất trang kiểm chứng, đối chiếu nhãn và mã băm bản gốc, rồi đóng phiên thử. Chạy lần lượt.

```powershell
& ./reports/dispatch/word/edit_smoke.ps1 -Chart 1
& ./reports/dispatch/word/edit_smoke.ps1 -Chart 2
```

## Nhật ký kiểm bản bàn giao

- Bản hiệu đính có SHA-256 DOCX `daa2f7b5c2a7cfabe4d66f09d619e40d37c56a1c49f5ba50b9e43f0cf7d5f4c0`. Dựng lặp khớp từng byte, kiểm dữ liệu, gói Word, bản xuất và 15 ca sửa sai đều trả mã 0. Các trường tác giả, công ty và người sửa trống. Chỉ có hai liên kết web do người đọc chủ động mở, không cần kết nối tới tệp bảng tính ngoài.
- Kiểm lại `dispatch.market.eligible(3701)` và `change_set("combined", 1000, 3701)` bằng Python 3.10.7, NumPy 2.2.6. Dãy cờ đồng ý và danh sách chặn trùng với phép tính trong môi trường tài liệu. Trong cả danh mục có 823 mã đã đồng ý, 335 mã có lịch gốc. Trước khi lập lịch lại, 52 mã đã đồng ý nằm trong danh sách chặn.
- Word 16.0 xuất 10 trang, đã kiểm trực quan từng ảnh 108 dpi và so với bản trước hiệu đính. Trang 1–3, 6–10 thay đổi cách diễn đạt, bảng hoặc nhãn liên quan tới việc chặn liên hệ. Ảnh trang 4 và 5 trùng từng byte. Thử sửa riêng từng biểu đồ trên bản sao thành công. Nhãn thứ nhất đổi từ 33 thành 37, nhãn thứ hai đổi từ −3.561 thành −2.999. Bản bàn giao giữ nguyên.
- Biên bản trước hiệu đính ghi nhận `python -m desk.examples` kiểm đủ 12 ví dụ, `python -m dispatch.publication verify` khớp 2.400 dòng, `python -m pytest -q dispatch/test_counterexample.py` qua một ca. Phản ví dụ 510 khách đạt 100, cận 198. Lệnh R ở trang 10 dẫn tới [biên bản kiểm đã có](../../../quality/dispatch_stats/README.md). Lần hiệu đính tính lại số liệu bằng Python, không chạy lại R. Chưa kiểm hình thức trên trình đọc khác Word.
