# P10 · Biên bản kiểm báo cáo Hội đồng R&D

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Impact_Review.docx) gồm 12 trang, 14 bảng Word, hai biểu đồ Word có bảng tính Excel nhúng, bốn liên kết học thuật và một liên kết kiểm chứng Ubuntu. Tệp đã kiểm có SHA-256 `54f99ee7c6dc9402b5813af9fc45042691c0718b391e81fd2118fa41734f23af`. Phạm vi là [nghiên cứu mở rộng P10](../../../research/uplift/PROTOCOL.md). Các mức phí, xác suất và danh mục đều là giả định học thuật.

**Kiến nghị** giữ T làm đối chứng. Trong 100 danh mục 90 ngày, chênh lệch kỳ vọng sau phí R trừ T là −66,85 nghìn đồng mỗi danh mục, khoảng t ghép cặp 95% từ −94,41 đến −39,30. Cả hai khoảng tính từ nhật ký bằng IPW và AIPW còn chứa 0. Trang 4–6 giải thích sự khác biệt và đưa ví dụ sáu trạng thái. Trang 7–9 tách tổn thất khi hiệu quả giảm, ngưỡng hòa vốn và nhóm đổi quyết định. Trang 10 dùng riêng danh mục phát triển 8801. Hai trang cuối phân biệt kiểm độc lập, phát lại và điều kiện cho nghiên cứu tiếp theo.

## Dựng lại và kiểm

Chạy từ thư mục gốc có đủ tệp của dự án. [Đọc bằng chứng](evidence.py) chạy được với Python 3.10.7 của dự án. [Dựng Word](build.py) và [kiểm gói](check.py) dùng môi trường tài liệu có sẵn trên Windows với CPython 3.12.16, python-docx 1.2.0, lxml 6.1.1, openpyxl 3.1.5 và zlib 1.4. Không đổi thư viện của nghiên cứu. Sử dụng trình thông dịch có các gói tài liệu cho lệnh thứ hai và thứ ba.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
python -B reports/impact/word/evidence.py
python -B reports/impact/word/check.py
python -B reports/impact/word/build.py
```

Hai lệnh đầu chỉ đọc. Lệnh cuối ghi lại đúng `Impact_Review.docx`, nên giữ bản chỉnh tay ở tên khác. Bộ kiểm so nội dung với dấu bản đã xem và dựng lại trong bộ nhớ để so từng byte. Cả ba lệnh đã qua với mã 0. Phiên bản nén hoặc thư viện XML khác có thể đổi byte dù bố cục giống nhau. Cần kiểm tra lại trước khi coi một tệp khác dấu là bản tương đương.

| Thành phần | Đầu vào và cách kiểm |
|---|---|
| Báo cáo, số liệu chính | [Bảng tổng hợp](../../../research/uplift/confirmation.json), [lịch từng danh mục](../../../research/uplift/confirmation.jsonl) và [bảng dài](../../../research/uplift/confirmation.csv). Dùng hàm đọc của [bộ phát lại](../../../quality/impact/replay.py) để kiểm dấu nguồn, danh sách hạt và ba tệp. Không huấn luyện lại hay sửa khóa. |
| 100 danh mục, 1.500 dòng | Kiểm từng chuỗi hành động, tính lại chi từng lịch, ghép đúng hạt, tình huống và phương pháp. Kiểm số trung bình, độ lệch chuẩn, cận t và số lần thắng thua của hai đối chiếu theo bốn cách đo. Kiểm ma trận chuyển lịch và hiệu theo tầng với [biên bản độc lập](../../../quality/uplift_confirmation/results.json). Ngưỡng kiểm tính lại số thực trong mã báo cáo là 10⁻⁶ theo đơn vị đang xét, không dùng cho dấu nguồn hoặc đổi tiêu chí phát lại. |
| Ví dụ tính tay và phân tích chi phí | Dùng [sáu trạng thái](../../../quality/uplift_confirmation/lesson.py) để kiểm tổng xác suất và hai kỳ vọng. Ngưỡng hòa vốn ở trang 8 lấy tổng giá trị trước phí trung bình của lịch ưu tiên nguy cơ chia số lượt, giữ nguyên tác động. Đây là phân tích bổ sung sau khi có kết quả. |
| Ca học tập | Khớp hành động ở quỹ gốc với [bản phát triển](../../../research/uplift/development.jsonl). Đọc [đầu vào](../../../docs/impact/examples/8801.json) và [kết quả sau chốt](../../../docs/impact/examples/8801-outcomes.json) riêng. Tính lại chi, dự báo và điểm ở cả ba tình huống cho 45 dòng của [bảng chuẩn](../../../impact/golden.json). Cột tiền trang 10 dùng đồng. |
| Giao diện | Chạy `python -m impact.web` từ gốc dự án với môi trường nghiên cứu. [Máy chủ](../../../impact/web.py) tự mở trang trên 127.0.0.1 với cổng tự chọn. Lượt kiểm này dùng thêm `--no-browser`, nhận HTTP 200 ở trang và hai đầu dữ liệu 8801 rồi dừng máy chủ. [Bộ giải JavaScript](../../../docs/impact/solver.js) đã khớp 45 lịch, chi và dự báo của bảng chuẩn, điểm từng môi trường khớp trong 10⁻⁶ đồng. Bản cập nhật kiểm thêm hai mức quỹ qua dữ liệu lấy trực tiếp từ máy chủ. Phần này kiểm dữ liệu và phép tính, không điều khiển trình duyệt. |
| Tăng quỹ ở trang 10 | Với T, 8801, từ 3.072.000 lên 3.076.000 đồng, dự báo tăng từ 9.868.596 lên 9.870.217 đồng. Chỉ thêm một lượt hướng dẫn số. Chênh lệch kỳ vọng cơ sở tính trước làm tròn là −11.417,18 đồng. Đã đối chiếu JavaScript với quy hoạch động Python dùng số nguyên trong `budget_step`. Hàm chọn hai lịch chỉ từ dự báo rồi mới mở kết quả để tính chênh lệch. Ca này nằm ngoài bảng 45 dòng, chỉ minh họa sau khi xem mẫu. |

## Kiểm Word trên Windows

Kế thừa khổ trang, kiểu chữ, tiêu đề, bảng và chân trang từ [bản tham chiếu](../../dispatch/word/Dispatch_Review.docx) và [mã bố cục](../../dispatch/word/layout.py). Mã tạo báo cáo thay nội dung và liên kết cũ, bỏ thông tin tác giả và bộ đếm cũ, giữ thông báo mô phỏng trên từng trang và trong từng bảng tính. Bộ kiểm đọc cả gói DOCX và hai XLSX, kiểm các quan hệ, vùng dữ liệu, giá trị đệm, hàng bảng, chỉ tiêu chính, liên kết, đường dẫn máy và trường định danh.

Đã mở bản sao chỉ đọc bằng Microsoft Word 16.0, phân trang lại, xuất PDF và xem từng ảnh PNG 96 dpi. Kiểm trang 1–3 về tiêu đề, dấu tiếng Việt, bảng và nguồn, trang 4–6 về dấu âm, đơn vị và phép tính tay, trang 7–8 về nhãn cột và trục 0, trang 9–12 về các nhóm, lệnh mẫu, số mũ và bảng trách nhiệm. Đã bỏ đường lưới đi qua nhãn âm. Không thấy tràn trang, mất chữ, chồng nhãn hoặc ngắt hàng bảng. Bản cuối cập nhật bộ đếm trang trong thuộc tính tệp, xuất lại đủ 12 ảnh và đối chiếu từng ảnh trùng byte với bản đã xem. Không suy rộng kết quả phân trang sang phần mềm khác.

Lần cập nhật chỉ sửa trang 10 và 11. Đã lưu riêng bản cũ có SHA-256 `42b612eabbf4ff2da1b876788dffc2279014915a87527c56c5bfd8665928eb66`. Trong gói DOCX, chỉ nội dung chính và tệp quan hệ liên kết thay đổi. Đã xuất lại PDF bằng Word, xem hai trang sửa và so từng ảnh với bản đã kiểm. Mười ảnh còn lại trùng từng byte. Đã đối chiếu đích liên kết Ubuntu trong cả DOCX và PDF với biên bản kiểm độc lập.

Để kiểm lại, xuất bản sao tên `v2.docx` thành `v2.pdf` trong thư mục QA riêng, giữ nguyên DOCX. Chạy các lệnh sau với biến `$qa` trỏ đến thư mục đó. Kiểm tự động yêu cầu bản sao khớp và đủ tiêu đề, thông báo, chân trang, nhãn cột cùng các số kiểm. Cần xem từng ảnh khi thay đổi tài liệu.

```powershell
pdftotext -layout "$qa/v2.pdf" "$qa/v2.txt"
pdftoppm -r 96 -png "$qa/v2.pdf" "$qa/v2"
python -B reports/impact/word/check.py --render-text "$qa/v2.txt"
```

Lượt kiểm có bản xuất trả mã 0. Trên hai bản sao riêng trước cập nhật, đã mở biểu đồ trong Word qua ChartData và sửa ô B2 của trang tính Data bằng Excel. Biểu đồ trang 7 đổi từ 10547,785648 thành 12345. Biểu đồ trang 8 đổi từ 1842,154317 thành 2111. Làm mới, xuất PDF và kiểm nhãn mới trên đúng trang đều đạt. Các phần biểu đồ và bảng tính nhúng trùng từng byte sau cập nhật. Người đọc có thể chọn biểu đồ rồi chọn **Chart Design → Edit Data** trên bản sao. Phần nhận định và bảng Word bên ngoài biểu đồ không tự thay đổi theo bảng tính.

## Phạm vi nguồn đã đối chiếu

- Trang 3 của báo cáo dẫn [Künzel và cộng sự, trang 5](https://arxiv.org/pdf/1706.03461#page=5) về cách học riêng từng nhóm và [Nie và Wager, trang 3, công thức 4](https://arxiv.org/pdf/1712.04912#page=3) về hồi quy phần dư. Hai đối chiếu trong P10 dùng ba lựa chọn và cơ chế phân công đã biết.
- Trang 5 dẫn [Dudík, Langford và Li, trang 3](https://arxiv.org/pdf/1103.4601#page=3) về kết hợp dự báo với trọng số. Trang 8 dẫn [Zhao và Harinen, trang 4](https://arxiv.org/pdf/1908.05372#page=4) về phí liên hệ và phí theo phản hồi. Đã kiểm phần liên quan ở các trang dẫn. Những nguồn này giải thích phương pháp, không cung cấp số liệu P10.
- Trang 11 dựa vào [kiểm độc lập](../../../quality/uplift_confirmation/README.md) và [biên bản phát lại](../../../quality/impact/REPLAY.md). Windows 3.10.7 trùng cả ba tệp sau chuẩn hóa xuống dòng. Windows 3.13.17 khác hai số phụ ở bản tổng hợp. Phép thử đổi lõi OpenBLAS cũng trên Windows.
- Theo mục RDL-119 của biên bản kiểm độc lập, [lượt Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52076492195/job/161022989954) đối chiếu 100 danh mục, 300 kịch bản và 1.500 điểm. Hai ô lịch sử ở cột `level` lệch mỗi ô 1,11 × 10⁻¹⁶. Có 81.687 giá trị dự báo lệch, tối đa 2,22 × 10⁻¹⁶. Mọi lựa chọn khớp. Đây là phép kiểm độc lập có giới hạn sai số. Bằng chứng này chưa xác lập việc chạy `--check` của nghiên cứu gốc trên Ubuntu hay tính đồng nhất từng byte. Không chạy lại Ubuntu khi dựng tài liệu.

Tài liệu dùng cho nghiên cứu và đào tạo. Chưa kiểm trên người thật hoặc phê duyệt triển khai.
