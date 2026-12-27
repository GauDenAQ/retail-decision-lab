# RDL-57 · Nhật ký phát triển P12

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Mốc trước thử. Đã đọc P12 gồm mô hình, cách chọn, đối soát và kiểm thử. [Giao thức](PROTOCOL.md) chốt trước đo với SHA-256 tệp gốc `da57428dd119caa52b978e4c246e73a36d81dd354dbdafdbf2fcae2dcf5604ff`. Phân biệt V1 dùng dữ liệu mới với việc lặp ngưỡng trên dữ liệu tích lũy. Giữ riêng kịch bản sai phương sai.


- Đã chạy đủ 30 lịch, 10.000 lần thử mỗi lịch ở từng tình huống. Mức báo nhầm khi toàn không 11,7837% nếu xem lặp sai và 4,7643% với cận hai mốc. Khi sai độ lệch chuẩn, phương án sau lên 27,02%. Kiểm khớp trực tiếp 3.600.000 lượt phương pháp V1 trong các thế giới tương thích. Chưa suy rộng ý nghĩa thống kê ra ngoài mô hình.

- Đã đối chiếu xác suất bằng tích phân theo mốc trước, mật độ còn tiếp tục với 48 và 80 nút, và cách tính vô hướng tại ba chỉ số mỗi lịch, mỗi phương pháp, mỗi tình huống. Độ lệch lớn nhất giữa hai mức tích phân khoảng 7,28 × 10⁻¹¹ theo thang gốc của các chỉ tiêu đã tích phân. Chỉ báo báo nhầm ở phép so sánh chính còn được dựng lại từ toàn bộ chuỗi nhiễu theo vị trí vượt ngưỡng đầu tiên, khớp cả trung bình và sai số chuẩn ghép cặp.
- Sau lần chạy đầu, phát hiện cách trình bày khoảng chuẩn khi sai số chuẩn quan sát bằng 0 sẽ cho khoảng suy biến. Đã chuyển sang `ci95 = null` trong các ô ấy và thêm cận trên một phía cho chỉ báo không thấy biến cố. Trường hợp điển hình là chọn có hại của `guard` trong `mixed`. Tích phân vẫn cho xác suất dương. Chạy lại cùng hạt, cùng quy tắc, mọi trung bình và phương sai thực nghiệm giữ nguyên. Thay đổi này bổ sung cách trình bày bất định sau khi đo. Không thay khung giao thức, ngưỡng hay chỉ tiêu.
- Kiểm độc lập [V1](v1_check.py) đã xét 92.334 lựa chọn khả thi cộng dồn trên 30 lịch mặc định, khớp giá trị tối ưu do V1 trả về. Ca nâng nhãn chia đều ở 5201 thành `OPTIMAL` qua được bộ đối soát V1, trong khi vét cạn chỉ ra thiếu 2.435,11 nghìn đồng dự báo. Giữ [ca tái hiện](test_sequential_p12.py) và kết quả, không sửa bản gốc. Test này ghi nhận hành vi phiên bản đã đọc. Nếu thay nguồn V1 phải đánh giá lại.
- Đã dùng [demo](demo.py) và hoàn thiện [bài thực hành](LESSON.md). Nhóm 2 ở ví dụ trễ chốt với 40 cặp trong phép kiểm nhưng phải trả phí cho 96 cặp. Chạy thêm sổ chi theo từng ngày cho năm lần thử đầu của hạt 5201, đủ năm thế giới và chín phương pháp, đối chiếu ba phần tổn thất.

## Tái lập và bàn giao

Chạy từ gốc, dùng [các lệnh và biến môi trường trong README](README.md#chạy-ngoại-tuyến). Kiểm lần cuối trên Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng.

| Công việc | Trạng thái | Mã thoát |
|---|---|---:|
| `research.sequential.demo --seed 5201 --scenario delayed --method adjacent --index 0` | Khớp đường đi vô hướng | 0 |
| `pytest research/sequential -q -p no:cacheprovider` | 28 phép kiểm đạt | 0 |
| `research.sequential.experiment --verify` | Tái chạy toàn bộ, khớp [JSON](development.json) ngoài `runtime` | 0 |
| `research.sequential.report --verify` | Khớp [bảng kết quả](TABLES.md) | 0 |

Lượt lưu mất 9,97 giây và đỉnh bộ nhớ tiến trình 105,64 MiB. Lượt xác minh mất 10,61 giây và đỉnh khoảng 106,80 MiB. Đây là số đo tại máy chạy. SHA-256 của giao thức sau chuẩn hóa CRLF thành LF là `514c1ddd24eb690c936c093a4fc8026175e314d238c89b127b299bb9815fc93d`. JSON ghi dấu vân tay nguồn tính và nhiễu từng hạt. [Danh sách tệp](SHA256SUMS) dùng cùng quy ước xuống dòng cho mọi tệp của nhánh trừ chính danh sách. Các mã băm giúp kiểm phiên bản, không chứng nhận nguồn gốc hay tính đúng của kết luận.

## Những điểm cần phản biện tiếp

1. Kiểm tra [chứng minh](MATH.md) ở bước bao hàm lần vượt đầu và điều kiện tỷ lệ độ lệch chuẩn. Bảo đảm chỉ cho số mốc cố định với cấu trúc nhiễu đã nêu. Chưa kiểm dữ liệu mất nhãn theo kết quả hoặc tương quan giữa khối.
2. Không lấy tỷ lệ mẫu làm chứng minh và không suy ra mọi phương án cùng mục tiêu. Trong `mixed`, cách hai mốc liền nhau dùng ít hơn khoảng 47 cặp so với `fixed` nhưng lãi thấp hơn 139,18 nghìn. Khi trễ, chỉ tiết kiệm 2,43 cặp.
3. Bằng chứng phát triển có điều kiện trên các lịch đã chốt, không nhận dữ liệu ngoài, không dùng hạt xác nhận. Chưa nghiệm thu độc lập, không thay kết luận cũ, không đưa ra hướng dẫn thử trên người thật.

