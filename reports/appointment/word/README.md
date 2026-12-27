# P07 · Giữ hẹn khi bốn chuyên viên nghỉ giữa ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc báo cáo Word](Appointment_Review.docx) · [Đăng ký #32](https://github.com/GauDenAQ/retail-decision-lab/issues/32) · [Kết quả và dấu tệp](https://github.com/GauDenAQ/retail-decision-lab/issues/32#issuecomment-8120577519) · [Giao thức](../../../research/appointment_trial/PROTOCOL.md) · [Bản đồ nguồn, bảng và biểu đồ](manifest.json)

## Đọc kết luận

Trên 1.024 ca mới của bản 2, R30 đạt cả hai điều kiện đăng ký so với lịch danh nghĩa. Cận dưới một phía của hiệu điểm sau quy đổi bằng **+10.252,69 đồng mô phỏng mỗi ca**. Cận trên một phía của hiệu số hẹn bất lợi bằng **−0,144875 hẹn mỗi ca**. Hai cận t có mức tin cậy xấp xỉ 95% từng cận. Điểm mô hình chưa đo lợi nhuận thật. Tốc độ hoàn thành hồ sơ, số hẹn trễ và chi phí thay đổi lịch cần được theo dõi riêng.

| Trang | Điều cần kiểm khi trình bày |
|---|---|
| 1–2 | 30 ca phát triển dùng đặt giả thuyết. [Đợt #31 đã dừng](../incident/README.md) với 330 ca mới lập lịch, chưa có điểm. Đợt #32 dùng tập 1.024 hạt mới, không trùng bất cứ hạt nào của đợt đã dừng. |
| 3–5 | Phân biệt hạn hoàn tất với giờ bắt đầu. Hai luật dự báo giúp chọn trước khi chấm. Mọi ca thực hiện theo luật I. Chỉ R30 có phép kiểm chính. |
| 6–9 | Điểm U tăng ở 313 ca, gồm 54 ca có thêm hẹn bất lợi. Còn 101 ca vừa giảm U vừa có thêm hẹn bất lợi. Tra các chỉ số 824 và 21 để tự tính hai kết quả trái dấu dù đều lỡ thêm bốn hẹn. |
| 10–12 | Bốn phép so cùng dùng lịch danh nghĩa. Mỗi dòng áp dụng ngưỡng và khoản trừ riêng. R0 vẫn đếm trễ trên 30 phút nhưng không trừ thêm tiền. R60 dùng ngưỡng 60 phút. |
| 13–14 | Ca 528 chạm giới hạn và được giữ theo điều kiện của bản 2. Phân biệt ca này với ví dụ chẩn đoán 220950. Đọc đúng phạm vi của từng lớp kiểm tra bên dưới. |

## Đối chiếu bảng công bố

Chạy từ gốc kho bằng Python 3.10 trở lên. Hai lệnh chỉ dùng thư viện chuẩn.

```console
python -B -S -X utf8 -m reports.appointment.word.evidence
python -B -S -X utf8 -m reports.appointment.word.checks -v
```

[evidence.py](evidence.py) kiểm dấu của các tệp trích theo văn bản LF, đối chiếu [kế hoạch](../trial/plan.json) với [danh sách loại trừ](../incident/PLAN.json), kiểm danh mục mã đã khai báo và phần nguồn tại `research/appointment_trial` được báo cáo viện dẫn. Chương trình đọc [4.096 dòng](../trial/observations.csv) theo đúng thứ tự ca và cấu hình, kiểm công thức U, cùng tập hẹn, cùng điểm khi cùng lịch, quy tắc đổi ngưỡng, tần suất đánh đổi, nguồn lực ghi nhận và các thống kê so với [bản tổng hợp](../trial/summary.json) cùng [biên bản kiểm độc lập](../trial/independent.json). Phép so cận với 0 dùng số hữu tỷ trước làm tròn. Dữ liệu tổng hợp chỉ cho phép so kích thước tập hẹn, không chứng minh cùng định danh khách.

[checks.py](checks.py) thực hiện bảy phép thử, gồm bớt hoặc lặp ca, sai thứ tự, sai dấu, sai ngưỡng, đổi tên lịch, sửa đồng thời điểm và các hiệu cho khớp nội bộ một hàng, lệch số hẹn, ca đánh đổi và hai điều kiện ở biên 0. Các thay đổi chỉ có trong bộ nhớ.

CSV không đủ để dựng lại danh sách việc từng người, tập hòa dự báo, phiếu gốc của bộ giải hay thời gian đo. Những trường đó lấy từ biên bản và đối chiếu khi cùng xuất hiện. Hai lệnh trên không giải lại và không thay cho bước đọc toàn bộ kho quyết định.

## Đối chiếu kho đầy đủ

Dùng môi trường dự án theo [requirements.lock](../../../requirements.lock) với [bộ đọc độc lập](../../../quality/appointment_review/README.md). Cần thêm tài sản `trial.zip` đúng đợt #32. Thay đường dẫn trong ví dụ PowerShell nếu lưu gói ở chỗ khác. Kiểm các dấu dưới đây với nhật ký công bố độc lập trước khi chạy. Tham số `--sha256` nhận H của kế hoạch, không nhận dấu của ZIP.

```powershell
$file = 'trial.zip'
$zip = 'c9bff1c00cb85abfb3292a761e38689c641dfef3d0396d11595f17351c34de9b'
if ((Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop).Hash -ne $zip) { throw 'Sai gói thử nghiệm' }
$h = '18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5'
$c = '8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0'
$b = '538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2'
python -B -X utf8 -m quality.appointment_review $file --sha256 $h --code $c --seal $b
```

Biên bản [independent.json](../trial/independent.json) ghi kiểm 147.456 hồ sơ và 589.824 dòng chấm theo lịch. Trạng thái `verified` trả lời câu hỏi sổ có khớp hay không. Trường `primary.promising` mới cho biết kết luận về hai điều kiện. Phần dựng báo cáo sử dụng biên bản đã có. Dấu tệp không chứng minh thời điểm công bố, cách sinh hạt hoặc lịch sử chạy bộ giải.

## Dựng lại và đọc ngược bản Word

Dùng môi trường làm tài liệu riêng. Bản bàn giao dùng CPython 3.12.16 với python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. Kiểm PDF tùy chọn dùng pdfplumber 0.11.9. [Nội dung](content.py) dùng [mẫu báo cáo chung](../../dispatch/word/layout.py). [Chương trình dựng](build.py) kiểm đủ bảng, liên kết, nhãn và dữ liệu lưu trong XML biểu đồ so với hai sổ Excel nhúng.

```console
python -B -X utf8 -m reports.appointment.word.build --check
python -B -X utf8 -m reports.appointment.word.build
```

Lệnh đầu chỉ so bản dựng trong bộ nhớ với DOCX và manifest. Lệnh sau ghi lại hai tệp. Hãy giữ riêng những thay đổi trực tiếp trong Word trước khi dựng lại. Thay phiên bản thư viện, cách nén hoặc lưu lại qua Word có thể làm đổi dấu dù số liệu giữ nguyên. Dấu nguồn được tính sau khi chuẩn hóa CRLF về LF. Dấu DOCX và dấu ZIP dùng toàn bộ byte gốc.

Để kiểm bản in, xuất PDF bằng Microsoft Word, Times New Roman, khổ Letter. Dùng đường dẫn đến PDF vừa xuất ở cuối lệnh.

```console
python -B -X utf8 -m reports.appointment.word.build --check --pdf ".cache/word228/second/Appointment_Review.pdf"
```

Bản bàn giao đã được mở bằng Microsoft Word và rà trực quan 14 trang, 18 bảng, 2 biểu đồ. Chương trình đối chiếu thêm tiêu đề, số trang, thông báo, đích liên kết, các hàng số và nhãn biểu đồ. Trên hai bản sao riêng, thay ô B2 của sổ dữ liệu bằng Word và Excel rồi xuất lại. Nhãn ở trang 6 và 7 đổi theo, SHA-256 của bản gốc giữ nguyên. Không đưa bản sửa thử vào kết quả.
