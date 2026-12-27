# Bàn giao nghiên cứu phát triển P02 · RDL-109

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Trạng thái.** Bản phát triển đã chạy và kiểm cục bộ, chờ phản biện riêng. Không cập nhật chính sách gốc, không đưa vào sản phẩm, không đề xuất sử dụng một mức phí cụ thể.

## Các mốc

1. Đọc mô hình P02, kết quả so sánh ở báo cáo tổng hợp, sổ kiểm biểu phí, quyền chờ và phản biện liên quan. Chốt [giao thức chính](PROTOCOL.md) trước chấm, SHA-256 chuẩn LF `59a10e9cdcca2a91db4abe13f62283806f94d4860a9d6f0243b2d14c28e37e26`. Học 4601–4618, đo 4619–4630. Toàn bộ là hạt phát triển đã biết. Không dùng hạt xác nhận.
2. Chạy kiểm vét cạn nhỏ. [Chương trình thí nghiệm](experiment.py) lưu toàn bộ bảng trước khi tính ba kịch bản mục tiêu. Mỗi dòng `decisions.json` theo hạt chứa các kế hoạch, xác suất của từng kế hoạch, bảng theo J rồi khoảng K đóng hai đầu và mã hành động. Mã 0 là bỏ, mã dương trừ 1 để tra lưới P02. `proof.weights` là trọng số để tính cận dưới, khác `share` dùng để chọn kế hoạch.
3. Lưu điểm, tổng hợp và [dấu nguồn](sources.json). Chương trình kiểm lại 144 điểm gốc ở độ phủ đầy đủ, mọi ô quyết định và 3.456 dòng chấm. Đường kiểm dùng lại bộ sinh dân số và sổ tháng của nhóm phản biện P02. Không gọi lại bộ tối ưu. Khoảng cách lớn nhất giữa cận dưới và trên của hối tiếc kế hoạch khoảng 3,27 × 10⁻¹⁰ nghìn đồng.
4. Sau khi biết kết quả, tách riêng [giao thức tìm phản ví dụ](EXTENSION.md). Dùng hai bài tuyến tính mỗi hạt và lưu [nghiệm](witnesses.json). Khóa nguồn phụ trong trường `lock`. Đường kiểm [witness.py](witness.py) không nhập bộ giải, kiểm cân bằng và cận đối ngẫu cả 24 bài. [Ví dụ đổi dấu](counterexample.py) nội suy khối lượng còn cân nhắc từ nghiệm ngưỡng, kiểm tiền hai cách. Đây là hậu kiểm, không điều chỉnh chính sách.
5. Tái lập các bảng quyết định, thử tráo bảng, đổi tỷ lệ trộn, sửa cận, sửa hành động hiếm, thiếu dòng, sửa điểm CSV trong bộ nhớ và sửa nghiệm tuyến tính. Soát bảng số trong [báo cáo](README.md). Đã sửa bộ đọc bảng Markdown để phân biệt bảng mức lãi và bảng hiệu ghép cặp có tên phương pháp trùng nhau. Không đổi dữ liệu hay thước đo.

## Môi trường và mã thoát

Windows, Python 3.10.7 của dự án, NumPy 2.2.6, SciPy 1.15.3, pytest 8.4.2. Giới hạn một luồng, bài tuyến tính dùng HiGHS dual simplex. [Các lệnh kiểm](README.md#chạy-lại) chạy từ gốc.

| Lệnh sau `python -B` | Kết quả | Mã |
|---|---|---:|
| `-m research.menu_stress.experiment --build` | Tạo bằng chứng chính và kiểm, 9,27 giây | 0 |
| `-m research.menu_stress.experiment --check` | Tính riêng từ sổ tháng và so bảng, 6,80 giây | 0 |
| `-m research.menu_stress.adversary` | Tạo và kiểm 24 nghiệm | 0 |
| `-m research.menu_stress.witness` | Khoảng cách lớn nhất 9,99 × 10⁻¹⁶ tỷ lệ và 7,28 × 10⁻¹² nghìn | 0 |
| `-m research.menu_stress.counterexample` | Dựng lại đổi dấu 11/12 ở độ phủ 50% và cặp 70% ở 4620 | 0 |
| `-m pytest research/menu_stress -q -p no:cacheprovider` | 33 phép qua trong 21,00 giây | 0 |

Thời gian là số đo tại máy chạy. Dấu SHA-256 phát hiện lệch phiên bản khi giữ nguyên danh sách dấu, không chứng minh tác giả hay thời điểm tạo. Chưa kiểm hệ điều hành khác. Kiểm bằng chứng và kiểm tái sinh bảng có mục đích khác nhau. Bộ kiểm chấp nhận sai số số học trong giao thức, kiểm tái sinh còn so mã hành động từng ô. Dữ liệu có thể không đồng nhất từng byte giữa các thư viện.

## Điểm cần phản biện

- Mức bỏ lỡ giảm trung bình 971,49 so với quyền chờ cũ và 174,01 so với giả định điểm giữa. Khi mọi người đều cân nhắc, lãi bình quân lại giảm 163,68 so với quyền chờ cũ. Mức giảm bỏ lỡ chỉ 3,45 so với thành phần thuần và khoảng mô tả cắt 0.
- Cận tối ưu hóa áp dụng cho phân phối dự báo với tỷ lệ đồng nhất. Cận hậu kiểm cho phép thiếu người có chọn lọc trong từng kiểu hồ sơ. Đây là hai miền khác nhau. Không diễn giải kết quả đầu thành bảo đảm trước đối thủ thứ hai.
- Các tỷ lệ cân nhắc, khả năng đo J và cách phân bổ chi phí đều giả định. Khác biệt lớn nhất cần làm rõ là chi phí nào vẫn phát sinh trên người không tham gia và mức đóng góp phản thực của nhóm này. Thêm phản hồi theo cùng cách tuyển không tự trả lời hai câu hỏi đó.
