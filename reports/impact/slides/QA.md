# Biên bản kiểm bài trình chiếu P10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bài đã giao](Impact_Brief.pptx) · [Nguồn dữ liệu và cách dựng](README.md)

**Phạm vi.** Bản 16 trang 16:9, dung lượng 125.841 byte, SHA-256 `a0ec702a292c100b485e7b9d11503aa7d0abb288ab44a7eabed8dec37fb547a6`. Đã đối chiếu từng byte giữa bản giao và bản mở lại để xuất ảnh. Không phát hiện lỗi đóng gói hay hình học ở bước kiểm tự động. Không có liên kết ngoài bắt buộc để hiển thị tệp.

## Kiểm số và nội dung

- [Mã đối chiếu](verify.py) đọc ba tệp xác nhận, kiểm SHA-256 sau chuẩn hóa CRLF về LF với [kết quả kiểm chéo](../../../quality/uplift_confirmation/results.json) và [biên bản phát lại](../../../quality/impact/REPLAY.md). Đếm đủ 100 danh mục, 1.500 dòng duy nhất theo danh mục, tình huống và chính sách. Tính chi phí từ số người theo kênh. Dựng lại ma trận hành động T và R từ chuỗi quyết định.
- Tính hiệu theo cặp trên số chưa làm tròn. R trừ T đạt −66,85 nghìn đồng trên cả danh mục 90 ngày, khoảng t 95% từ −94,41 đến −39,30 trong mô phỏng. IPW và AIPW lần lượt cho khoảng từ −455,31 đến +343,01 và từ −411,36 đến +150,40. Tần số năm cột là 19, 12, 39, 22 và 8. Dấu âm nằm về phía R kém T. Chỉ số phụ không được diễn giải là lần xác nhận mới.
- [Mã dựng](build.mjs) chạy bộ giải JavaScript của bài tập 8801, đối chiếu dự báo, chi và điểm 5 chính sách ở 3 tình huống với phép tính từ lịch đã lưu. Trang 7 dùng tổng dự báo đã làm tròn đến đồng từng hồ sơ. Trang 8 mở kết quả theo xác suất ẩn, tách khỏi mẫu xác nhận. Đã đối chiếu đường dẫn nguồn của từng ghi chú và liên kết trong [hướng dẫn](README.md).
- Đọc lại thân ghi chú của 16 trang, 61 gợi ý cùng hai dòng nguồn mỗi trang. Kiểm tiêu đề đậm, dấu đầu dòng, khoảng trống, cảnh báo từng trang, các ô của 9 bảng, nhãn và trị số 3 biểu đồ so với 3 tệp Excel nhúng. Đối chiếu nội dung từng ô với bản kê trước khi xuất.
- Không chạy lại toàn bộ nghiên cứu hoặc huấn luyện. Trang 15 trích kết quả kiểm Windows đã ghi nhận. Không suy rộng sang hệ điều hành khác. Hiệu quả trên khách thật chưa được kiểm chứng.

## Kiểm hình ảnh

Đã nhập lại tệp cuối bằng Artifact Tool và xuất từng trang 1280 × 720. Xem đủ từng trang. Sau khi điều chỉnh, đối chiếu 10 ảnh không đổi từng byte và xem lại 6 trang thay đổi. Không thấy chữ bị che, mất dấu, đồ thị cắt nhãn hoặc tràn khỏi khung ở bộ render này.

| Trang | Nội dung đã xem |
|---|---|
| 1–2 | Bìa, dấu trừ của hiệu chính và khoảng tin cậy |
| 3–4 | Đơn vị đồng, điểm phần trăm và hai ví dụ dự báo |
| 5–6 | Mốc thời gian, phạm vi dữ liệu của T và R |
| 7–8 | Dừng trước khi xem kết quả, đơn vị đồng chuyển sang nghìn đồng |
| 9 | Giữ hai chữ số thập phân trên ba cột để phân biệt T với R |
| 10 | Nhãn khoảng âm, đơn vị, tần số và chiều so sánh |
| 11 | Cặp quyết định, tổng hàng và cột |
| 12–13 | Hai khoảng chứa 0, chi phí đo riêng và sai số theo danh mục |
| 14 | Ba giả định trên cùng danh sách, cả hai chính sách đều lỗ khi tác động giảm |
| 15–16 | Hai kết quả phát lại Windows, giới hạn và câu hỏi kết thúc |

## Kiểm chỉnh sửa

[Phép thử](edit_test.mjs) làm việc trên bản sao riêng. Thay chữ ở bìa, thay một ô bảng trang 3 và đổi cột đầu trang 9 từ 14,50 thành 44,50 để dễ thấy thay đổi. Ban đầu, chỉ đổi chuỗi của biểu đồ trong công cụ dựng chưa cập nhật số trong Excel nhúng. Phép thử cuối dùng cả API biểu đồ và API bảng tính, lưu rồi nhập lại để kiểm văn bản, ô, chuỗi và ba số ở cột B của Excel. Các giá trị đã sửa khớp nhau. Đã xem ba ảnh sau sửa. Bản sửa cố tình sai số bị trình đối chiếu từ chối. Bản giao có giá trị đúng 14,50 và SHA-256 trước sau không đổi.

Mã thoát của lần dựng cuối, kiểm bản gốc và thử sửa cuối đều bằng 0. Các tệp cục bộ phục vụ kiểm tra gồm `b04/validation.json`, `b04/checked.json`, `b04/content.json`, 16 ảnh và `edit02/edit.json` trong thư mục QA riêng. Không đưa bản chỉnh thử vào bộ phát hành.

Chưa kiểm qua giao diện Microsoft PowerPoint. Phông thay thế hoặc thiết lập vùng có thể làm đổi cách xuống dòng hay dấu thập phân trên nhãn biểu đồ số. Bản render hiện dấu chấm thập phân ở biểu đồ trang 9. Văn bản và bảng dùng dấu phẩy theo tiếng Việt.
