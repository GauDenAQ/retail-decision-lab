# P07 · Giữ hẹn khi có người xin nghỉ giữa ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[PowerPoint 14 trang](Appointment_Brief.pptx) · [Bản đồ nguồn theo trang](manifest.json) · [Giao thức](../../../research/appointment_trial/PROTOCOL.md) · [Kết quả lô chính](../trial/summary.json) · [Biên bản dừng đợt trước](../incident/README.md)

## Cách trình bày

- Trình bày ngắn bằng trang 2, 4, 7–9 và 14. Mở phần ghi chú để xem cách giải thích và vị trí dữ liệu.
- Khi bảo vệ kỹ thuật, dùng trang 3–6 cho mốc quyết định và cách khóa lựa chọn. Trang 10–12 cho thấy bốn phép so trên cùng các ca, mức chênh cực trị và số thắng, hòa, thua. Trang 13 giải thích bộ kiểm và trường hợp bộ giải chạm giới hạn.
- Chọn bảng để sửa chữ và số. Ở trang 5 hoặc 11, chọn biểu đồ rồi dùng **Chart Design → Edit Data**. Cột B của sổ nhúng chứa số ca. Dưới bảng có nguồn và nhãn mô phỏng. Các tiêu đề và nhận định không tự cập nhật khi sửa số trong biểu đồ.

## Giới hạn của kết luận

Trong 30 ca phát triển đã xem, nhóm thử nhiều trọng số và ngưỡng nên chỉ dùng chúng để đặt giả thuyết. Đợt đăng ký số 31 dừng ở 330 bản ghi lịch và chưa chấm ca nào. Chưa xác định nguyên nhân cụ thể. Đợt số 32 dùng phiên bản 2, mã `f1175fee`, loại toàn bộ danh sách cũ và chốt các lịch trước khi chấm 1.024 ca mới. Dùng đúng lựa chọn đã lưu, kể cả ca bất lợi.

Mỗi hiệu lấy phương án đang xét trừ lịch theo hạn trong cùng ca với cùng ngưỡng h và trọng số c. Tập hẹn gồm hẹn gốc chưa bắt đầu ở phút 125. Gọi N là số hẹn không phục vụ trong ca hoặc bắt đầu trễ **hơn** h phút. Điểm U bằng điểm toàn ca S trừ c × N. Mức quy đổi là giả định trong mô hình và có thể trùng một phần chi phí gốc. Nghiên cứu chưa đo lợi nhuận thực.

Chỉ R30 với h = 30 phút và c = 14.000 đồng mỗi hẹn được dùng để kết luận. Phép so ghép bao gồm các ca giữ lịch và các hiệu bằng 0. Với t = 1,6463444953385555 và độ lệch chuẩn mẫu s, lấy trung bình hiệu U trừ t × s/32, trung bình hiệu N cộng t × s/32, dùng s của từng dãy. Cận thứ nhất phải dương, cận thứ hai không dương. Hai cận một phía 95% chỉ xấp xỉ riêng. Không suy ra độ bao phủ đồng thời 95% hay cam kết cho từng ca. Lô chỉ chấm với sai lệch thời lượng độc lập theo việc.

Trang 8 đếm 54 ca tăng U nhưng tăng N. Nếu đếm theo S thì có 71 ca. Ví dụ ở trang 9 chọn sau khi chấm, lấy chỉ số đầu tiên từ 0 có mức tăng N lớn nhất trong 54 ca. [Sổ theo ca](../trial/observations.csv) cho thấy tại chỉ số 824, điểm gốc tăng 102.153 đồng và phát sinh thêm 4 hẹn trễ nên U vẫn tăng 46.153 đồng. Cùng xem chỉ số 600, nơi U giảm 177.870 đồng và N tăng 3. Không dùng các ví dụ này để chọn lại lịch hay chỉnh trọng số.

## Tái kiểm tại gốc kho

Lệnh đầu dùng Python 3.10 trở lên với thư viện chuẩn. Lệnh sau dùng Node.js có hỗ trợ ngôn ngữ vi-VN, không cần thư viện bổ sung. Cả hai chỉ đọc, trả mã 0 khi đạt. Lệnh Node.js không in điểm.

~~~powershell
$d = 'reports/appointment/slides'
python -B -X utf8 "$d/verify.py"
node "$d/evidence.mjs"
~~~

- [verify.py](verify.py) đối chiếu SHA-256 của PowerPoint và 10 tệp đầu vào với [manifest.json](manifest.json), chuẩn hóa CRLF thành LF cho đầu vào văn bản. Chương trình đọc lại tiêu đề, nguồn trong ghi chú, bảng, dữ liệu biểu đồ và sổ nhúng. Kiểm tra này phát hiện chênh lệch với phiên bản đã lưu. Nó không xác thực được hai tệp cùng bị thay.
- [evidence.mjs](evidence.mjs) đối chiếu ba dấu C, H, B của mã, kế hoạch và quyết định. Kiểm thứ tự hai danh sách theo dấu đã ghi, tính riêng biệt của các hạt và giao rỗng. Đọc 4.096 dòng, cộng lại số hẹn, điểm U, các hiệu, độ lệch chuẩn, cực trị, thắng hòa thua, bảng chéo và hai cận. Kiểm dấu và bình phương với số nguyên lớn trước khi làm tròn. Hiệu theo từng ca dùng đơn vị đồng mô phỏng hoặc hẹn.
- [Kết quả kiểm độc lập](../trial/independent.json) ghi `verified=true`. Bên chạy đã xác nhận mã thoát 0. Cả 9 mục của `summary.json` đều khớp. Chỉ vùng 0, ca có chỉ số 528 nhận mã 4 tại 160 nút. Bộ kiểm xác nhận nghiệm hợp lệ theo [điều kiện đã đăng ký](../../../quality/appointment_review/README.md), không suy ra tối ưu. R30 giữ lịch theo hạn ở ca này.
- Hai lệnh trên không chạy lại bộ giải hoặc tái kiểm gói lịch đầy đủ. Báo cáo dùng trích xuất và kết quả bộ kiểm đã lưu. Các dấu không tự chứng minh tính ngẫu nhiên, thời điểm đăng ký, lịch sử chạy hay việc công bố theo đúng trình tự.

## Dựng lại PowerPoint

[build.mjs](build.mjs) tạo nội dung, ghi chú và bảng biểu. [workbook.py](workbook.py) đối chiếu số liệu biểu đồ với sổ nhúng rồi ghi chú nguồn. Bộ dựng sử dụng Node.js 24.24.0, `@oai/artifact-tool` 2.8.268, bộ công cụ Presentations 26.1221.11919, Python 3.12.16 và phông Arial. Các thành phần dựng là phụ thuộc của môi trường tác giả, không đi kèm PowerPoint. Không cần chúng khi mở tệp để trình bày.

Dùng môi trường có `RUNTIME_NODE` và `RUNTIME_PYTHON` trỏ tới tệp thực thi, `RUNTIME_NODE_MODULES` trỏ tới thư mục có `@oai/artifact-tool`, `SKILL_DIR` trỏ tới thư mục Presentations chứa `container_tools` với các hàm bố cục, xuất tệp và kiểm tra. Dùng đường dẫn tuyệt đối cho các biến này.

~~~powershell
$d = 'reports/appointment/slides'
& $env:RUNTIME_NODE --check "$d/evidence.mjs"
& $env:RUNTIME_NODE --check "$d/build.mjs"
& $env:RUNTIME_NODE "$d/build.mjs"
~~~

Mỗi lần dựng tạo thư mục mới dưới `.cache/slides226/review-*/` và in đường dẫn PowerPoint. Dùng `python -B -X utf8 "$d/verify.py" <thư-mục-final>` với thư mục `final` vừa tạo. Giữ PowerPoint và manifest của cùng một lượt dựng. Mã định danh và thời điểm đóng gói có thể thay đổi SHA-256 giữa các lượt.

Bản bàn giao đã qua kiểm tra cấu trúc, phông chữ, vị trí và số liệu. Đã xuất và xem từng trang bằng PowerPoint trên Windows ở 1.280 × 720, đọc lại 14 phần ghi chú, 171 ô trong 9 bảng và 2 biểu đồ. Trên bản sao, đã sửa ô đầu và cuối của từng bảng, sửa dữ liệu Excel và kích thước cả hai biểu đồ, sửa chân trang dùng chung rồi lưu và mở lại. Chưa kiểm tra trình xem khác.
