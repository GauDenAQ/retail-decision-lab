# Giao diện thí nghiệm và quy tắc chốt kết quả

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phiên bản đối chiếu là [v1.1.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v1.1.0). Mỗi thư mục mô hình có tệp `api.py`. Từ gốc kho, nhập `lab` trước để thiết lập đường dẫn và số luồng, sau đó nhập API của nghiên cứu.

- `run(seed: int, scenario: str) -> dict` nhận một số nguyên và một trong hai kịch bản `base`, `shift`. Tất cả phương pháp trong một lượt dùng cùng thông tin và giới hạn. Không đưa seed hoặc biến kết quả tương lai cho bộ chọn. Chỉ dùng nhãn thay đổi để tạo thông tin mà người ra quyết định thực sự có quyền biết hoặc để chấm sau khi khóa quyết định.
- Bản ghi phải tuần tự hóa được thành JSON chuẩn UTF-8. Tối thiểu có `seed`, `scenario`, `n` nguyên dương, `unit`, `input_hash` SHA-256 của đầu vào, `explanation` tiếng Việt, `methods` và `decisions`. Dùng khóa `baseline`, `reference`, `candidate` trong cả hai bảng. Có thể thêm đối chứng. Mỗi phương pháp có `score` hữu hạn, lớn hơn tốt hơn, `violations` nguyên đếm lỗi cứng lúc lập kế hoạch và các chỉ tiêu bổ sung có đơn vị trong tài liệu. Tách rủi ro phát sinh sau quyết định. Phân biệt giá trị dự báo và điểm ngoài mẫu.
- `audit(record: dict) -> list[str]` đọc nghiệm và tự đối chiếu, trả danh sách rỗng nếu khớp. Không gọi lại `run` hay bộ giải được kiểm. Phải bắt được nghiệm sai, thiếu trường và điểm bị sửa. Không khẳng định đã chứng minh tối ưu nhờ kiểm tra tính khả thi.
- Mỗi nhóm công bố cách tạo dữ liệu, giả định, mô hình, chỉ tiêu, phản ví dụ, độ phức tạp, bằng chứng thử nghiệm phát triển, bất định và bài thực hành. Kiểm tra bằng `python -m pytest studies -q`.

## Thiết kế xác nhận

| Bài | Mã Python | Quyết định | Phát triển |
|---|---|---|---|
| P04 | capital | Vốn và dự phòng | 3301–3330 |
| P08 | portfolio | Phân bổ và rủi ro đuôi | 3201–3230 |
| P09 | queueing | Bố trí ca và hàng chờ | 3401–3430 |
| P10 | retention | Hỗ trợ và tác động tăng thêm | 3101–3130 |
| P13 | inventory | Tồn quỹ dưới bất định | 3501–3530 |
| Phối hợp | coordination | Chọn kênh cùng năng lực nhân sự | 3701–3730 |

Dành 3601–3620 cho kiểm định riêng. Ngoài dãy phát triển có thể tạo ca nhỏ, đối chiếu ví dụ cũ và kiểm tra bất biến. Tập xác nhận dùng 100 seed mới cho mỗi bài, các bài có tập rời nhau. Cùng seed được lặp lại trong hai kịch bản để đo độ nhạy. Có 600 cụm quan sát và 1.200 lần đánh giá nếu đủ sáu bài. Không diễn giải hai kịch bản cùng seed thành hai quan sát độc lập. Không gộp tiền hay điểm giữa các nghiên cứu.

Phép so sánh chính có hướng xác định trước là `candidate − reference` trên kịch bản cơ sở. Điểm của đối chứng đơn giản, kết quả khi dịch chuyển và chỉ tiêu phụ phải được trình bày cùng, kể cả khi chúng bất lợi. Không tự đổi đối chứng chính sau khi chấm. Báo trung bình, độ lệch chuẩn, khoảng t hai phía 95% theo cặp, trung vị, phân vị 10%, cực trị và số thắng/hòa/thua với sai số tuyệt đối 10⁻⁸. Nếu tính kiểm định, dùng kiểm định t hai phía và hiệu chỉnh Holm trên sáu phép so sánh chính. Với mẫu hằng không dùng suy luận t, ghi rõ trường hợp suy biến. Khoảng này chỉ mô tả biến động trong mô phỏng, không phải bằng chứng triển khai tại ngân hàng.

Trước khi xem tập xác nhận, lưu dấu vân tay đầu vào thử nghiệm và mã của từng bài. Khi lỗi xảy ra phải giữ dấu vết và trả mã thoát lỗi. Khởi động lại chỉ tái sử dụng bản ghi đủ kiểm tra, có mã nguồn và tham số khớp. Nếu một thay đổi thuật toán dựa trên kết quả đã mở, đợt đó chuyển sang mục phân tích phát triển và phải dùng tập mới cho tuyên bố xác nhận.
