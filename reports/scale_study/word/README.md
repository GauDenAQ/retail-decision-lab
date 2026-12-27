# P01 · Phân bổ quỹ cho 10 triệu khách giả lập

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc báo cáo Word](Scale_Review.docx) · [Bản đồ nguồn theo trang](manifest.json) · [Giao thức](../../../research/scale_trial/PROTOCOL.md) · [Bảng từng ca](../../../quality/scale_claims/extended_cases.csv) · [Kết quả tổng hợp](../../../quality/scale_claims/extended_claims.json) · [Sổ bàn giao](../scale-10m.json)

**Khi trình bày, bắt đầu bằng hai mẫu số.** Với cùng 30 ca ở cỡ 100.000, trung bình theo ca, khoảng cận thô giảm 93,5088% so với khoảng cũ. Cận dưới của lịch tăng 0,0036371% so với cận dưới cũ. Trước khi làm tròn, tỷ lệ tăng từ tổng điểm mô hình của nhóm nằm trong khoảng 0,003637278% đến 0,003637311%. Giá trị dự kiến chưa phản ánh chi phí thay đổi quy trình hay phản hồi sau khi thực hiện.

| Trang | Câu hỏi để tự kiểm |
|---|---|
| 1–4 | Nếu đề xuất tốt nhất tập trung ở đầu kỳ, lịch nào vượt trần? Hãy tự duyệt 16 tập con ở trang 3, rồi tìm vì sao cận 19 nghìn đồng chỉ dùng được cho bài P. |
| 5–7 | Vì sao 34 hồ sơ chỉ đóng góp 30 ca cho phép kiểm? Ở ca 18, vì sao phải ghi 1.100 đồng dù có chứng nhận còn 353 đồng? |
| 8–9 | Ca 10 triệu cần ứng thêm tối đa 6.624.350 đồng để dùng nguyên lịch `free`. Vì sao cận dưới của tổn thất do cấp quỹ theo khối vẫn bằng 0? |
| 10–12 | 2.992,330 giây gồm những lần kiểm nào? Khi lịch và cận nguyên khớp nhưng có hệ số vượt ngưỡng sai số, có thể công bố tái lập nguyên bản không? |

Ba ca ở cỡ một triệu và một ca ở cỡ 10 triệu dùng lại phần đầu các ca chính. Chỉ mốc 100.000 khách có phép kiểm chính theo [đăng ký trước](../../../research/scale_trial/PROTOCOL.md). Điều kiện về lấy mẫu và tính cố định của kết quả theo hạt nằm ở trang 5. Đối chiếu Windows và Ubuntu là [phép kiểm riêng](../../../quality/scale_equivalence/README.md) trên dữ liệu phát triển. Không ngoại suy tính khả chuyển hay thời gian hoàn tất từ một ca 10 triệu.

## Đối chiếu số liệu mà không cần Word

Chạy từ gốc kho với Python 3.10 trở lên. Lệnh sau dùng thư viện chuẩn, đọc trực tiếp các bảng, [trạng thái](../10m-status.json), [biên bản đối chiếu](../10m-independent.json) và [chẩn đoán Linux](../../../quality/scale_portability/linux-cases.json). Không cần gói quyết định ngoài kho.

```console
python -B -S -X utf8 -m reports.scale_study.word.evidence
```

[evidence.py](evidence.py) ghép theo cỡ và vị trí, tính lại hai khoảng cận, lựa chọn trước và sau dự phòng, chi ngân sách, số lượt liên hệ, chênh hai tối ưu được chặn, ảnh hưởng của lấy sàn, cực trị, thời gian, bộ nhớ và đuôi siêu bội bằng số nguyên. Ví dụ bốn khách chỉ minh họa. Lệnh không tạo hạt mới và không chạy bộ giải.

Muốn kiểm từ sổ thô, tải riêng đúng tệp `scale-10m.zip` và chỉ đường dẫn tại `--archive`. Đây là gói đầy đủ cả ba mốc. Lệnh PowerShell dưới đây dùng SHA-256 của chính gói ấy.

```powershell
$h = 'e563d8471ba9454c662ef2681b544021d218913e47f7249ff4388b77919c57fb'
python -B -S -X utf8 -m quality.scale_claims --archive scale-10m.zip --compare reports/scale_study/scale-10m.json --extended-sha256 $h --check
```

Trong lượt kiểm bản bàn giao, mã thoát 0, khớp 6.682 thành viên ZIP và 3.302 bản ghi. Nhánh mở rộng dùng `extended_cases.csv` và `extended_claims.json`. Hai tệp ngắn tên `cases.csv` và `claims.json` thuộc lần trước ở mốc một triệu. Chỉ số đề xuất trong sổ chưa đủ để kiểm độc lập quan hệ giữa khách và từng lựa chọn. Việc tái tạo dữ liệu đầu vào để rà điều kiện từng khách và mọi phần dư thuộc lượt kiểm trên dữ liệu gốc, ngoài phạm vi các lệnh trên.

## Dựng lại báo cáo

Môi trường làm tài liệu tách khỏi môi trường chạy mô hình. Bản này dùng CPython 3.12.16, python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. Chỉ cần pdfplumber 0.11.9 khi đối chiếu bản in. [Nội dung](content.py) dùng [bố cục Word chung](../../dispatch/word/layout.py). [Chương trình dựng](build.py) gắn dữ liệu Excel bên trong từng biểu đồ. Không cần liên kết đến tệp Excel ngoài.

```console
python -B -X utf8 -m reports.scale_study.word.build --check
python -B -X utf8 -m reports.scale_study.word.build
```

Lệnh đầu chỉ kiểm trong bộ nhớ và bắt khác biệt từng byte của DOCX. Lệnh sau ghi lại DOCX cùng manifest. Giữ riêng các bản chỉnh trực tiếp trong Word trước khi dựng. Thay phiên bản thư viện hoặc lưu lại qua Word có thể làm đổi dấu tệp dù số liệu giữ nguyên. Dấu tệp nguồn trong manifest tính theo văn bản quy về LF, còn dấu DOCX và ZIP tính trên byte nguyên bản. Có thể dùng manifest để tìm nguồn theo trang và đối chiếu từng hàng bảng với biểu đồ. Dấu băm cục bộ không xác thực người tạo hay thời điểm công bố.

Để kiểm phần dàn trang, xuất toàn bộ từ Microsoft Word sang PDF, giữ khổ Letter và Times New Roman. Thay đường dẫn mẫu bằng tệp PDF vừa xuất.

```console
python -B -X utf8 -m reports.scale_study.word.build --check --pdf ".cache/word222/final/Scale_Review.pdf"
```

Đã mở bằng Microsoft Word, kiểm trực quan đủ 12 trang và đối chiếu tự động tiêu đề, đầu chân trang, hàng số, nhãn cột. Tệp có 17 bảng Word và hai biểu đồ chỉnh được. Trên hai bản sao riêng, đổi ô B2 qua Word và Excel rồi xuất lại, nhãn cột ở trang 6 và 8 đổi theo, dấu bản gốc giữ nguyên. Kiểm riêng trong bộ nhớ đã phát hiện đổi dấu 747 đồng, dịch cận tỷ lệ một phần tỷ điểm phần trăm, sai ô Excel, sai dải tham chiếu và lệch dữ liệu lưu trong biểu đồ. Các thử nghiệm làm sai tệp không đi vào số liệu nghiên cứu.
