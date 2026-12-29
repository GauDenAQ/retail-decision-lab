# Khi thuật toán đạt điểm cao hơn, ai chịu thiệt?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Mở bản PowerPoint](Decision_Review.pptx) để trình bày trong khoảng 7 phút. Bật chế độ xem dành cho diễn giả để đọc gợi ý nói, thời lượng và vị trí dữ liệu của từng trang. Các bảng có thể sửa ngay trong PowerPoint. Hai biểu đồ có bảng tính nhúng, kèm nguồn phía dưới các ô dữ liệu.

| Trang | Câu hỏi cần bảo vệ | Bằng chứng |
|---|---|---|
| 2–3 | Ai phải chờ lâu hơn khi đổi thứ tự phục vụ? | [Lịch hẹn](../../service/README.md), [kết quả sau khi sửa mô phỏng giờ đến](../../service/evidence/causal/summary.json) |
| 4 | Ghép đơn với khoản thu tiết kiệm thêm bao nhiêu so với cách đơn giản? | [Đối soát](../../receipts/README.md), [nhật ký theo tuần](../../receipts/evidence/weeks.csv) |
| 5–6 | Ưu tiên sửa sát giờ đóng cửa có làm giảm số hồ sơ đúng hạn? | [Thử nghiệm chính](../../roster/PROTOCOL.md), [thử nghiệm bổ sung](../../roster/REPAIR.md) |
| 7–8 | Lịch có đáp ứng nhu cầu của cả nhóm máy phục vụ kém nhất? | [Lịch tiếp quỹ](../../atm/README.md), [thử giảm dự phòng](../../atm/OBSERVATION.md) |
| 9 | Điều kiện nào đủ để bác bỏ một phương án có điểm cao? | Câu hỏi thảo luận và gợi ý trả lời trong ghi chú |

Trang 3 so lại trên cùng 256 ca đã có. Khi chỉ biết khoảng giờ đến, bảng dùng kết quả sau khi sửa cách xác định thời điểm nhân viên có thể chuyển sang việc khác. Trang 6 dùng 60 bộ dữ liệu mới, tách khỏi 80 bộ của trang 5. Trang 8 dùng 32 kỳ khác với trang 7. Các tình huống phát sinh từ cùng một bộ đầu vào không làm tăng cỡ mẫu.

## Kiểm tra bằng Python chuẩn

Chạy tại thư mục gốc của kho bằng Python 3.10 trở lên. Trên Windows có thể dùng `.venv/Scripts/python.exe` thay cho `python`.

```sh
python -B -S -X utf8 improvements/brief/slides/verify.py
```

[verify.py](verify.py) kiểm tra nội dung các ô số, hai bảng tính nhúng, ghi chú, thời lượng dự kiến và dòng công bố trên từng trang. [check_evidence.py](check_evidence.py) tính lại các chỉ số chính từ sổ ca, nhật ký tuần, bảng ngày và bản ghi từng kỳ. Các kiểm tra này dùng kết quả đã lưu, không chạy lại bộ giải hay đánh giá bố cục. Xem hướng dẫn trong từng nghiên cứu nếu cần sinh lại các lịch.

## Dựng lại bản trình bày

[Bộ dựng](build.mjs) dùng Node.js 24, `@oai/artifact-tool` 2.8.268, bộ công cụ trình bày 26.1221.11919 và phông Arial. Đây là phụ thuộc của môi trường soạn thảo. Chỉ cần PowerPoint để chỉnh trực tiếp tệp có sẵn. [workbook_notes.py](workbook_notes.py) thêm tên cột, nguồn và đơn vị vào hai bảng tính nhúng trước khi kiểm tra gói.

Nếu môi trường soạn thảo đã có các phụ thuộc trên, đặt các biến môi trường sau theo vị trí cài đặt cục bộ.

| Biến | Nội dung |
|---|---|
| `RUNTIME_NODE_MODULES` | Đường dẫn tuyệt đối tới thư mục chứa `@oai/artifact-tool` |
| `RUNTIME_PYTHON` | Đường dẫn tuyệt đối tới Python của môi trường soạn thảo |
| `SKILL_DIR` | Thư mục công cụ trình bày có thư mục con `container_tools` |

```sh
node --check improvements/brief/slides/build.mjs
node improvements/brief/slides/build.mjs
```

Mỗi lần chạy tạo một thư mục mới dưới `.cache/rdl-slides29/` và in đường dẫn bản đã kiểm tra trong `checked/Decision_Review.pptx`. Có thể truyền đường dẫn đó làm đối số cuối cho `verify.py`. Mã định danh đối tượng và thời gian tạo tệp có thể khác giữa các lần dựng. Nếu dữ liệu thay đổi, cần đối chiếu lại câu chữ, ghi chú, các mốc kiểm tra và bố cục từng trang trước khi dùng bản mới.
