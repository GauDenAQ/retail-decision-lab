# P01. Báo cáo thử tải lập lịch liên hệ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[PowerPoint 12 trang](Scale_Brief.pptx) có ghi chú người nói, bảy bảng gốc của PowerPoint và hai biểu đồ với sổ Excel nhúng. Ở chế độ trình bày ngắn, có thể dùng các trang 2, 4, 7, 9 và 12. Khi cần giải thích cách kiểm cận, xem thêm các trang 3, 6, 8 và 10.

## Cách đọc số

- **Trang 2–3.** Ở ca thử tải 10 triệu, giá trị lịch dự kiến tăng 905.026 đồng trên mức gốc 17.162.716.787 đồng, tức +0,005273%. Cận trên giảm thêm 25.916 đồng. Tổng hai phần bằng 930.942 đồng trên khoảng gốc 989.519 đồng, nên khoảng thu hẹp 94,0803%. Khoảng còn lại 58.577 đồng chặn mức có thể cải thiện trong mô hình. Chưa chứng minh tối ưu tuyệt đối hay đo lợi nhuận.
- **Trang 4–6.** Kiểm định chính chỉ dùng 30 ca ở mốc 100.000. Ba ca một triệu và một ca mười triệu dùng mẫu lồng để thử tải. Mỗi tỷ lệ nhóm là trung bình tỷ lệ các ca. Tại vị trí 18 của mốc đầu, phép kiểm dùng 1.100 đồng trước dự phòng. Mức 353 đồng chỉ có sau khi giữ cận cũ.
- **Trang 7–8.** Kiểm trần tích lũy ở cuối mỗi khối 10.000 khách. Lịch chỉ cần đúng trần cuối kỳ vẫn có thể vượt quỹ ở các mốc trước. Mức hơn 9.346 đồng giữa hai lịch ở ca 10 triệu không xác định chênh lệch giữa hai tối ưu. Trang 8 dùng cả hai cận của từng bài.
- **Trang 9–11.** Thời gian theo hạn đã gồm lượt kiểm cuối và phát lại. Cột thời gian làm tròn riêng từng phần tới giây. RAM là đỉnh tiến trình. Phép so Windows và Ubuntu chỉ có trên các ca phát triển nhỏ.
- **Trang 12.** Đường dẫn `/scale/` là đường dẫn tương đối từ gốc website Retail Decision Lab. Báo cáo dựng ngoại tuyến. Không kiểm tra trạng thái xuất bản trang web.

## Nguồn và giới hạn kiểm chứng

[Ánh xạ chứng cứ](manifest.json) ghi dấu SHA-256 của PowerPoint, dấu từng nguồn văn bản đã chuẩn hóa LF, trường dữ liệu theo trang và các bảng, chuỗi biểu đồ. Ghi chú từng trang có đường dẫn và vị trí lấy số. Vị trí trong [CSV](../../../quality/scale_claims/extended_cases.csv) bắt đầu từ 1, trường `index` trong báo cáo JSON bắt đầu từ 0.

[Đọc và đối chiếu dữ liệu](evidence.mjs) kiểm 34 ca của [báo cáo tải](../scale-10m.json), [sổ trạng thái](../10m-status.json), [kết quả kiểm riêng](../10m-independent.json) và [tổng hợp mở rộng](../../../quality/scale_claims/extended_claims.json). Kết quả thực đo lấy từ bộ mở rộng. [Giao thức](../../../research/scale_trial/PROTOCOL.md) mô tả thiết kế trước đo. [Thuyết minh phép tính](../../../quality/scale_claims/README.md) giải thích công thức và phạm vi kiểm, phần số liệu cũ ở đó chỉ đến một triệu. [Đối chiếu nền tảng](../../../quality/scale_portability/README.md) dùng dữ liệu phát triển riêng.

Các phép đối chiếu chỉ đọc báo cáo đã lưu. Không mở danh sách rút riêng, không tạo đề xuất, không giải lại, không thay đổi kết quả và không tự xác nhận từng quyết định ở cấp khách. Câu chữ diễn giải gắn với phiên bản số liệu này. Khi thay chứng cứ cần biên tập và kiểm lại nội dung.

## Dựng lại từ gốc kho

Môi trường đã dùng gồm Node.js 24.24.0, `@oai/artifact-tool` 2.8.268, trình dựng PowerPoint cục bộ và bộ kiểm đi kèm phiên bản 26.1221.11919, phông Arial và Python 3.10 trở lên. [Nguồn dựng](build.mjs) dùng chính các thư viện này. [Bổ sung chú thích bảng tính](workbook.py) chỉ dùng thư viện chuẩn. Các gói công cụ không đi kèm trong thư mục báo cáo. Cần có sẵn môi trường tương thích và thiết lập các biến sau trong PowerShell.

- `RUNTIME_NODE` và `RUNTIME_PYTHON` trỏ tới hai tệp thực thi.
- `RUNTIME_NODE_MODULES` trỏ tới thư mục chứa `@oai/artifact-tool`.
- `SKILL_DIR` trỏ tới thư mục Presentations có `container_tools/artifact_tool_utils.mjs`, `native_layout_slots.mjs` và các trình kiểm Python trong `container_tools`.

```powershell
$d = 'reports/scale_study/slides'
& $env:RUNTIME_NODE --check "$d/evidence.mjs"
& $env:RUNTIME_NODE --check "$d/build.mjs"
& $env:RUNTIME_NODE "$d/evidence.mjs"
& $env:RUNTIME_NODE "$d/build.mjs"
```

Lệnh cuối in đường dẫn tới một thư mục mới dưới `.cache/slides224/`. Tệp `final/Scale_Brief.pptx` và `final/manifest.json` ở đó đi thành cặp. Không ghi đè bản bàn giao. Tệp `validation.json` ghi kết quả kiểm cấu trúc, chữ, bảng và biểu đồ. Mã định danh nội bộ, cách nén và thời điểm tạo có thể làm dấu của PowerPoint khác nhau giữa hai lần dựng. So sánh nội dung và dấu nguồn trước khi dùng phiên bản mới.

## Kiểm bản bàn giao

Đã mở trong Microsoft PowerPoint trên Windows và xem cả 12 trang ở kích thước 1.280 × 720. Đã đọc lại 12 phần ghi chú, đối chiếu 92 ô bảng và dữ liệu hai biểu đồ. Trên bản sao, đã sửa ô đầu và cuối mỗi bảng, sửa giá trị trong từng sổ Excel, làm mới, đổi kích thước hai biểu đồ, lưu rồi mở lại để kiểm. Đã thử thay đổi chân trang chung trên hai trang nội dung. Khi tự sửa số, chờ biểu đồ cập nhật trước khi lưu và sửa riêng chú thích, tiêu đề, ghi chú liên quan. Không kiểm thử trong Google Slides.
