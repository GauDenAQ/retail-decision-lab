# Khảo sát ngoại tuyến · Điều phối hồ sơ P09

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Câu hỏi cho trưởng vận hành** — Nhật ký có đủ tin cậy để so lịch phục vụ không? Nếu có, phương án nào cải thiện đúng hạn mà không làm tăng chờ lâu ngoài mức chấp nhận? Đầu ra là quyết định tiếp tục diễn tập hoặc dừng để sửa dữ liệu, kèm các điểm phải thống nhất trước khi thiết kế một thử nghiệm khác.

[Phiếu quyết định đã dựng](REPORT.md) · [Quy cách dữ liệu](CONTRACT.md) · [Workshop và đáp án](WORKSHOP.md) · [Đối soát 360 tổ hợp](CHECKS.json) · [Biên bản](HANDOFF.md)

Đây là bài trình diễn ngoại tuyến trước bán. Không có khách hàng, hồ sơ thật, báo giá, quyền truy cập hay tuyên bố sẵn sàng triển khai. **Không gửi dữ liệu vào chương trình.** CLI không có chức năng nhập tệp, đường dẫn, URL, bảng tính hoặc hồ sơ qua đầu vào chuẩn.

## Đọc kết quả trước

Ở ca đêm mẫu 3401, lịch gốc hoàn tất đúng hạn 472/750. Nếu loại 188 hồ sơ tồn khỏi mẫu, cùng số hoàn tất cho tỷ lệ 83,99% thay vì 62,93%. Vì vậy phải chốt đồng hồ, mẫu số và cách xử lý trả lại trước khi so bất kỳ phương án nào.

Trong luồng cao điểm sớm của cùng hạt, lịch thích nghi EDF đạt 725 đúng hạn. Thêm ưu tiên hồ sơ chờ lâu còn 722, đồng thời giảm P95 chờ 14 phút và giảm số hồ sơ chờ quá 120 phút từ 21 xuống 0. Cả hai cùng lịch người đi làm. Nếu chỉ tối đa hóa số đúng hạn, lịch EDF thích nghi tốt hơn trong ví dụ. Để đổi sang ưu tiên chờ lâu, người duyệt phải nêu mức giảm SLA chấp nhận được hoặc ngưỡng bảo vệ trải nghiệm.

[Đối chiếu toàn bộ mẫu phát triển](CHECKS.json) cho thấy ở night với shift, candidate thắng baseline cả 30 hạt nhưng thua adaptive_edf ở 29 hạt, bình quân kém 8,2 hồ sơ đúng hạn/ngày. Ở night với base, candidate hơn adaptive_edf bình quân 0,37 hồ sơ, thua 11 hạt. Việc chọn đối chứng thay đổi diễn giải. Không dùng một ngày thuận lợi để suy ra hiệu quả chung. Không cộng lô sai, lô thiếu người hoặc lịch áp dụng trên cùng hạt thành các mẫu độc lập.

## Trình diễn bằng lệnh thật

Mở PowerShell tại gốc kho có môi trường theo [requirements.lock](../../requirements.lock). Không kết nối mạng. Mỗi lệnh tạo dữ liệu trong bộ nhớ và chỉ in bảng tổng hợp. Không có thao tác ghi đè tệp.

~~~powershell
.\.venv\Scripts\python.exe -B -m commercial.operations.cli check --fixture clean
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture dirty
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture overload
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --calendar night --scenario shift --seed 3401
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --calendar studio --scenario shift --seed 3401
.\.venv\Scripts\python.exe -B -m commercial.operations.cli report
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
.\.venv\Scripts\python.exe -B -m commercial.operations.cli suite
~~~

- `check` kiểm nhận. `compare` chỉ so khi kiểm nhận đạt. Mặc định `--fixture clean --seed 3401 --scenario base --calendar night`. Chỉ chấp nhận hạt phát triển từ 3401 đến 3430. Cấm lặp cờ kể cả trộn hai kiểu cú pháp.
- `report` xuất Markdown UTF-8 trên màn hình. [REPORT.md](REPORT.md) là bản lưu để đọc ngoại tuyến. `verify` dựng lại từ đầu, so toàn văn sau chuẩn hóa xuống dòng. `suite` phát lại toàn bộ ma trận và đối chiếu [CHECKS.json](CHECKS.json). Ba lệnh này không nhận tham số.
- Mọi phản hồi còn lại là JSON UTF-8. Xem mã thoát bằng `$LASTEXITCODE`. Mã 0 là qua cổng hoặc xác minh thành công, 1 là dừng do lỗi lô hoặc thiếu công suất, 2 là yêu cầu sai, 3 là không đối soát được. Hai lệnh dirty và overload chủ ý trả 1. Dừng khi mã khác dự kiến.
- `quality.rows` là số dòng nhận, `quality.affected` là số dòng bị đánh dấu theo bảng, `quality.errors` là số lần phát hiện theo quy tắc. Cùng một dòng có thể vi phạm nhiều quy tắc. Số lỗi tham chiếu có thể lớn vì từ chối dòng gốc sai. Khi lô không hợp lệ không báo tải. Khi lô thiếu công suất không trả điểm phương án.
- `load.hourly` gồm công gốc cần và công khả dụng theo từng giờ từ đầu ca, đơn vị phút. `load.subsets` kiểm thiếu hụt trên cả bảy tập kỹ năng. `methods` ghi các chỉ tiêu gốc, biến thể SLA, `delta_cases` theo hồ sơ và `delta_pp` theo điểm phần trăm. `matched_studio` chỉ thực hiện đối chiếu trực tiếp ở lịch studio, do lịch night có thêm giờ nghỉ.

## Vì sao có thể kiểm lại?

1. [Nguồn](source.py) dựng dữ liệu bằng [bộ sinh P09](../../projects/P09/model.py) qua [đầu vào của Studio](../../studies/queueing/inputs.py). Mẫu lịch sử là mô phỏng lịch luân phiên EDF, giữ đủ lượt chưa xong. Ngoài ba bảng quy định, không xuất biến ẩn, không tạo logger và không lưu dòng gốc. Nhận diện nguồn bằng cách dựng lại và so toàn bộ đối tượng chuẩn hóa. Cơ chế này chống nhận nhầm trong giao diện đóng. Nó không xác thực tệp bên ngoài và không bảo vệ trước người tùy ý sửa mã chạy.
2. [Cổng](gate.py) chuẩn hóa UTC và giờ Hà Nội, kiểm khóa, lần sửa, giờ nghỉ, gối việc và tải. Dựng lại sổ lịch sử nằm trong khâu tạo mẫu. Các phương án thay thế chỉ được chạy sau khi qua cổng. Quy tắc cụ thể trong [hợp đồng](CONTRACT.md).
3. [Điều phối từng phút](engine.py) dùng [chính sách cũ](../../studies/queueing/policy.py), chạy lại lịch gốc trên đúng bộ đã kiểm trước khi so phần còn lại. Lịch studio giữ nguyên cách tính cũ. Lịch night trừ nghỉ và chặn việc kéo qua nghỉ. Không sử dụng bất kỳ chính sách của vòng thí điểm mới. Mỗi lịch chỉ nhận cờ sửa khi hoàn tất lượt đầu. Quyết định chuyển ca không nhận hạt hoặc tên luồng.
4. [Cách tính](metrics.py) cộng chờ từng lượt. [Bộ đối chiếu](verify.py) lập tập phút bận, kiểm giờ nghỉ, đếm hồ sơ và tính chờ bằng thời gian trôi trừ công phục vụ và thời gian chuẩn bị đã đi qua. Chế độ studio đối chiếu thêm từng lần phân công, lịch vào ca và 10 chỉ tiêu với [bộ sự kiện Studio](../../studies/queueing/events.py). Hai cách dùng chung quy tắc ưu tiên của Studio. Việc khớp không chứng minh tối ưu hoặc tính đúng của chính bộ sinh.
5. [Trình dựng báo cáo](report.py) đọc riêng bảng tổng hợp P09 trong [báo cáo Studio](../../evidence/REPORT.md), kiểm lại sáu hiệu trung bình bằng số thập phân. Dùng các dòng này làm bối cảnh, tách hẳn khỏi mẫu diễn tập. Không đọc tệp kế hoạch xác nhận. [Ma trận](summary.py) lặp theo hạt, lịch night rồi studio, luồng base rồi shift, lô clean, dirty, overload. Dấu SHA-256 chỉ tính trên phản hồi tổng hợp JSON sắp khóa, ký tự ngoài ASCII đã thoát, phân cách gọn và LF sau từng phản hồi.

**Điều kiện trả kết quả.** Mỗi phương pháp nhận một bản sao riêng của đầu vào đã chốt. Cả hai chế độ đều qua [kiểm tra hành động](verify.py), gồm cơ hội nhận việc, thứ tự nhân sự, ưu tiên của từng lượt và đối chiếu sổ với nhật ký. Bộ kiểm tự tính ưu tiên từ thời điểm sẵn sàng, chờ cộng dồn, thời lượng và hạn. Không gọi lại bộ điều phối để quyết định lịch nào hợp lệ. Nếu lệch, trả mã 3 và STOP, không công bố điểm. [Các thử nghiệm chèn lỗi](test_operations_integrity.py) kiểm cả trường hợp đổi quy tắc, thay kiểu dữ liệu, sửa hạn sau khi phân công và hai sổ cùng bỏ hết việc.

Mỗi phép tính và đối chiếu dùng bản sao tách riêng, kể cả khi kiểm lịch ở bước cuối. [Phạm vi tin cậy nội bộ](CONTRACT.md#phạm-vi-tin-cậy-nội-bộ) mô tả thời điểm chụp, kiểm ma trận lịch sử và cờ phải sửa, thử sửa qua tham chiếu cũ và giới hạn đối với mã chạy chung tiến trình.

## Phạm vi dịch vụ có thể khảo sát

| Mốc và người phụ trách đề xuất | Bằng chứng cần có trước khi đi tiếp | Điều kiện dừng |
|---|---|---|
| Khởi động, trưởng vận hành và chủ dữ liệu | Phạm vi một hàng chờ, một loại ngày, định nghĩa hạn, danh sách trường tối thiểu, phân quyền và cách rút quyền | Chưa xác định ai duyệt, chưa thống nhất đồng hồ hay chưa có thẩm quyền |
| Diễn tập giả lập, kỹ sư và người kiểm tra | Cả ba trạng thái lô đúng dự kiến, giữ đủ số hồ sơ, phát lại được lịch gốc và báo cáo | Lẫn dữ liệu ngoài, mất lần sửa, trùng người, sai thời điểm biết thông tin hoặc lệch sổ |
| Đánh giá khả thi, trưởng vận hành và quản lý nhân sự | Chọn đối chứng thực sự có quyền tương đương, chi phí đổi ca, điều kiện nghỉ, giới hạn chờ và ngưỡng giảm SLA | Chỉ có đối chứng yếu, công suất thiếu hoặc chưa xác minh sự đồng ý khi đổi ca |
| Quyết định tiếp theo, người phê duyệt độc lập | Đề cương thử riêng trên dữ liệu được phép trong môi trường kiểm soát khác, mẫu mới và đường lui về lịch hiện hành | Thiếu phê duyệt hoặc chưa tách xác nhận khỏi thiết kế |

Gói này kết thúc ở diễn tập và tài liệu khảo sát. Không tích hợp hệ thống, không thu thập thông tin nhận dạng, không tính lợi ích tiền tệ. Mốc 20:00, cửa sổ nghỉ, thiếu một nửa nhân lực và cách xử lý lỗi đều là giả định minh họa. Không xem 30 hạt phát triển là bằng chứng ngoài mẫu. Chưa mô hình hóa ngày lễ, chuyển tồn nhiều ngày, hủy hồ sơ, năng suất riêng từng người hay thời gian phục vụ bị gián đoạn.
