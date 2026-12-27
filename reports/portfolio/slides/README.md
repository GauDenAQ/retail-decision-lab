# Khi nào nên thay lịch trong ngân hàng bán lẻ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bản trình chiếu cho trưởng nhóm](Portfolio_Brief.pptx) có 12 trang. Thời lượng dự kiến là **9 phút 45 giây**, chưa tính phần hỏi đáp. Mở phần ghi chú để xem gợi ý nói và đường dẫn nguồn của từng trang. Có thể trình chiếu ngoại tuyến.

**Quyết định cần thảo luận** là có cho thử P07 trên dữ liệu giả lập mới, dưới sự giám sát của trưởng ca hay không. Lịch phục vụ khách hàng thực tế giữ nguyên. Giới hạn số hẹn bất lợi dự báo trên từng ca là đề xuất cho vòng tới. Kết quả đã có chỉ kiểm hai điều kiện trung bình.

| Trang | Thời lượng gợi ý | Câu hỏi để diễn tập |
|---|---:|---|
| 1–2 | 1 phút 20 giây | Vì sao 16 đề tài đều qua kiểm tra kỹ thuật nhưng chỉ 11 đề xuất có điểm trung bình cao hơn đối chứng tốt nhất theo bài? |
| 3–5 | 2 phút 40 giây | Đợt đầu dừng ở đâu? Trưởng ca nên ứng xử thế nào với ca 824 khi điểm tăng nhưng có thêm bốn hẹn trễ? |
| 6–8 | 2 phút 25 giây | Hai tỷ lệ 94,0803% và 0,0052732% dùng mẫu số nào? Có được ứng trước ngân sách không? |
| 9–11 | 2 phút 35 giây | Thêm dự phòng làm kết luận chi phí thay đổi thế nào? Tại sao mạng đạt 98% mà máy 65 vẫn thiếu 20 bó? |
| 12 | 45 giây | Ai có quyền dừng thử và phải lưu lý do nào? |

## Dò số liệu

[Biên bản](manifest.json) ghi dấu SHA-256 của PPTX, nội dung trang, thời lượng, ghi chú, dữ liệu và 51 tệp nguồn. Đường dẫn tính từ gốc dự án. Văn bản đầu vào chuẩn hóa CRLF thành LF trước khi băm. Dùng số liệu từ cùng phiên bản kho với bài trình chiếu.

- **Danh mục gốc.** Từ [100 cặp đề tài và hạt](../../../publication/evidence/index.json), lấy trung bình riêng cho mỗi bài. So phương án đề xuất lần lượt với quy tắc ban đầu, một đối chứng có điểm trung bình cao nhất theo bài và đối chứng cho điểm cao nhất ở từng hạt. Số bài có điểm cao hơn, bằng, thấp hơn lần lượt là 15/0/1, 11/2/3 và 10/3/3. Hai cách sau sử dụng kết quả đã biết. Không gộp các điểm khác đơn vị hay dùng lựa chọn nhìn trước làm chính sách.
- **P07.** [Biên bản đợt dừng](../../appointment/incident/README.md) ghi 330 lịch và 0 ca đã chấm. Đợt hai dùng [giao thức riêng](../../../research/appointment_trial/PROTOCOL.md) và 1.024 hạt mới. [Bảng kết quả](../../appointment/trial/observations.csv) có bốn dòng mỗi ca, chỉ R30 dùng để kết luận. Biểu đồ trang 5 lọc `d_utility > 0` và đếm theo dấu của `d_bad`. Trong 313 ca tăng điểm quy đổi, số ca có thêm hẹn bất lợi là 54. Ca 824 minh họa sau khi chấm, chỉ số tính từ 0. Hai cận một phía 95% tính riêng. Trọng số 14.000 đồng là giả định, chưa đo lợi nhuận hay chi phí bồi thường thực.
- **P01.** [Quy tắc rút mẫu](../../../research/scale_trial/PROTOCOL.md) chỉ kiểm định 30 ca ở quy mô 100.000 hồ sơ. Hai quy mô lớn dùng lại ba hạt đầu và hạt đầu để thử tải. Trang 6 dùng trung bình của các tỷ lệ từng ca. Trang 7 tính mức tăng dự báo bằng 905.026 chia 17.162.716.787 và mức thu hẹp khoảng cận bằng 930.942 chia 989.519. Trang 8 đếm khối trong [ca 10 triệu](../../scale_study/scale-10m.json) theo `blocks` và `over_prefix_blocks.free`. Có 392 lần vượt quỹ lũy kế khi chỉ buộc giữ trần cuối kỳ. Trường hợp này khác lịch hai lượt giữ trần lũy kế. Không cộng các số tiền vượt ở nhiều mốc.
- **P13.** [Năm lượt gốc](../../extended/P13.json) chấm bằng âm chi phí, nên trang 9 đổi dấu. [Bộ diễn tập](../../../research/contingent_refill/PILOT.md) sau đó dùng lại 32 kỳ phát triển trong ba kịch bản, có bốn kỳ đầu để chỉnh thiết kế. Mọi phương án đều có ít nhất một kịch bản dưới 29 kỳ đạt. Trang 10 trích ba phương án từ [23 phương án](../../../docs/refill/data/catalog.js). Lịch mới tính giá trị tồn chuyển ngày 4 và xét hai hướng cầu tại ngày 7. Dòng cuối dùng `joint-180-150`, cho phép sửa lịch ở các mốc quy định.
- **Máy 65.** Trang 11 đọc [kỳ thứ nhất](../../../docs/refill/data/p01.js), đường `reversal`, lịch `p180-w75-c1-s1` số 56. Mỗi ngày lấy số lớn hơn giữa tồn đầu ngày và mục tiêu nạp, phục vụ đến khi hết nhu cầu hoặc hết tiền. Tính lại trên 180 máy trong 14 ngày. Mạng giao 11.453/11.683 bó, máy 65 giao 57/77 bó. Ngày đánh số từ 0. Chỉ phía chấm biết cả nhu cầu chưa phục vụ.

## Kiểm trên bản đã lưu

Chạy từ gốc dự án với Python 3.10 trở lên, chỉ cần thư viện chuẩn.

```powershell
python -B -S -X utf8 reports/portfolio/slides/evidence.py
python -B -S -X utf8 reports/portfolio/slides/verify.py
python -B -S -X utf8 reports/portfolio/slides/probe.py
```

[evidence.py](evidence.py) tính lại các chỉ tiêu từ hồ sơ có sẵn. Dùng `--json` để đọc kết quả chi tiết. [verify.py](verify.py) kiểm dấu, thứ tự trang, liên kết đến mẫu chung, cảnh báo, ghi chú, 88 ô trong 6 bảng, 3 biểu đồ và 3 trang tính nhúng. [probe.py](probe.py) thử tám thay đổi trên bản sao trong bộ nhớ, gồm cả sửa số trong bảng rồi cập nhật đồng thời biên bản. Công cụ không giải lại thuật toán, không xác nhận thời điểm đóng dấu hay thay thế việc rà soát nội dung bằng mắt.

## Mở, chỉnh và kiểm trong PowerPoint

Có thể sửa trực tiếp văn bản và ô bảng. Với biểu đồ, chọn **Chart Design → Edit Data**. Trang tính `Chart Data` lưu dữ liệu và dòng dẫn nguồn ngoài vùng vẽ. Dữ liệu nhúng là các giá trị tại thời điểm dựng, không có liên kết ngoài. Khi đổi số, cần sửa cả diễn giải và ghi chú liên quan. Dùng bản sao để giữ nguyên cặp PPTX và biên bản đã kiểm.

Hai lệnh sau dành cho Windows có PowerPoint. Lệnh thứ hai cần thêm Excel. Các tệp thử nằm trong `.cache` dưới thư mục này, tách khỏi bản phát hành.

```powershell
& ./reports/portfolio/slides/render.ps1
& ./reports/portfolio/slides/exercise.ps1
```

Đã kiểm trên PowerPoint 16.0. [render.ps1](render.ps1) xuất ảnh 1.280 × 720 của cả 12 trang để đọc lại từng trang. [exercise.ps1](exercise.ps1) sửa rồi khôi phục ô đầu và ô cuối từng bảng, ô B2 và chiều rộng cả ba biểu đồ, cùng cảnh báo trên mẫu trang nội dung. Mỗi lượt đều lưu, mở lại và đối chiếu. Ảnh trang 2, 3, 5, 8, 11 sau khôi phục trùng từng byte với ảnh gốc trong lần kiểm này. Khi dùng COM, chỉ gọi `Refresh()` sau khi sửa ô có thể giữ số cũ trong biểu đồ. Lệnh thử dùng thêm `SetSourceData` với đúng vùng vẽ. Chưa kiểm ứng dụng trình chiếu khác.


## Dựng bản khác từ nguồn

[build.mjs](build.mjs) dựng nội dung và các đối tượng PowerPoint, dùng bố cục chữ, bảng và cách quản lý nguồn của [báo cáo giữ hẹn](../../appointment/slides/Appointment_Brief.pptx). [workbook.py](workbook.py) thêm nhãn và nguồn vào Excel nhúng. Kho cung cấp sẵn bản đã dựng. Tái dựng cần môi trường tác giả có Node.js, Python và bộ công cụ Presentations. Lần dựng này dùng Node.js 24.24.0, Python 3.12.16, `@oai/artifact-tool` 2.8.268 và Presentations 26.1221.11919. Các lệnh chỉ kiểm nội dung ở trên đã chạy với Python 3.10.7.

Đặt biến `RUNTIME_NODE`, `RUNTIME_PYTHON` trỏ tới hai tệp thực thi, `RUNTIME_NODE_MODULES` tới thư mục chứa `@oai/artifact-tool` và `SKILL_DIR` tới thư mục Presentations chứa `container_tools`. Dùng đường dẫn tuyệt đối. Nếu môi trường đi kèm thư mục lệnh bổ sung, đặt thư mục đó đầu biến `PATH`.

```powershell
$d = 'reports/portfolio/slides'
& $env:RUNTIME_NODE --check "$d/build.mjs"
& $env:RUNTIME_NODE "$d/build.mjs"
```

Lệnh in đường dẫn chạy riêng `.cache/review-…` và tệp trong thư mục con `final`. Gán `$candidate` bằng đường dẫn thư mục `final` vừa tạo rồi kiểm.

```powershell
python -B -S -X utf8 "$d/verify.py" "$candidate"
python -B -S -X utf8 "$d/probe.py" "$candidate"
& "$d/render.ps1" "$candidate"
& "$d/exercise.ps1" "$candidate"
```

Rà từng ảnh trước khi chọn bản mới. Giữ `Portfolio_Brief.pptx` và `manifest.json` của cùng lần dựng. Mốc thời gian và định danh nội bộ có thể làm hai bản cùng nội dung khác SHA-256. Không phát hành tệp làm việc trong `.cache`.
