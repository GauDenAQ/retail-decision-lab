# P02 · Khi cùng một quy tắc chọn gói cho hai số đếm khác nhau

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận.** Khi đổi nhân tính toán OpenBLAS trên cùng máy, số ô mà phép kiểm chọn lại một mã khác thay đổi ở hạt 4620 và 4623. Cả hai là ô ở sát ngưỡng xử lý hòa. Các kế hoạch lưu trên đĩa giữ nguyên. Cả 3.456 dòng điểm, các kiểm tra lựa chọn và kết luận chính đều đạt trong dung sai ban đầu. Phạm vi gồm 18 hạt dựng lịch sử 4601–4618 và 12 hạt phát triển 4619–4630 của [nghiên cứu gốc](../../research/menu_stress/README.md).

## Hiện tượng trên CI

Lần kiểm ban đầu của PR #27 dừng ở tác vụ 161079040058, trường `/details/2/plan/edge_ties` của hạt 4621. Bảng dưới dùng số liệu chẩn đoán `P02_PROBE` của lần chạy 52095542362, trước khi áp dụng phép đối chiếu bổ sung. Cả hai máy CI báo NumPy 2.2.6, OpenBLAS 0.3.29, SkylakeX. Mỗi hạt được liệt kê có đúng một ô khác mã chọn lại, các hạt còn lại có số đếm bằng 0.

| Nguồn | Hạt có ô khác mã | Sai số điểm lớn nhất so với CSV | Trung bình chỉ tiêu chính | Số hạt thắng |
|---|---|---:|---:|---:|
| [Bằng chứng đã lưu](evidence.json) | 4620, 4621, 4626, 4629 | 8,1491 × 10⁻¹⁰ | 971,4866106393365 | 12/12 |
| [Windows · Python 3.10.11](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52095542362/job/161084150395) | 4620, 4626, 4629 | 5,7480 × 10⁻¹⁰ | 971,4866106392943 | 12/12 |
| [Ubuntu 26.04 · Python 3.10.22](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52095542362/job/161084150694) | 4620, 4621, 4626 | 5,7480 × 10⁻¹⁰ | 971,4866106392998 | 12/12 |

Đơn vị tiền là **nghìn đồng cho 1.000 hồ sơ trong 12 tháng**. Độ lệch chuẩn mẫu của chỉ tiêu chính trên Windows CI là 248,32566256612398. Chỉ tiêu này đo mức giảm tổn thất cơ hội xấu nhất từ `option` sang `robust` theo thứ tự gộp của giao thức. Số dương có lợi cho `robust`. Trung bình trên không đo doanh thu thực và cũng không bảo đảm mọi kịch bản đều có lợi.

## Một ô thay đổi như thế nào?

Ở hạt 4620, hai bảng quyết định `robust` sau thử 144 hồ sơ chỉ khác tại **K = 6**. Mã bên trái là 0, mã bên phải là 1119. Hai trọng số tìm bằng chia đôi cách nhau 2⁻⁴⁸. Với mỗi trọng số w, đặt q = 0,25 + 0,75w. Điểm của mã a là q nhân giá trị trung bình hậu nghiệm trừ (1 − q) nhân phí cố định.

Quy tắc lấy mã nhỏ nhất có điểm ≥ điểm đỉnh − 10⁻⁹. Ở đầu trái, điểm mã 1119 trừ điểm mã 0 bằng 1,0127223504 × 10⁻⁹ với nhân Haswell và 0,9999894246 × 10⁻⁹ với nhân Nehalem. Trong lần đầu, ô lưu mã 0 khác mã chọn lại. Trong lần sau, ô này khớp. Hạt 4623 đổi theo chiều ngược ở K = 8, hai mã 1756 và 1760.

Vì vậy `edge_ties` đếm số ô có mã lưu khác mã chọn lại trong một lần tính cụ thể. Hai điểm vẫn chênh dương ở hai bên ngưỡng. Không thể coi số đếm này là số nghiệm tối ưu bằng điểm. Việc đổi nhân đã đủ để tái hiện hiện tượng cục bộ. Nhật ký CI không xác định phép toán riêng lẻ nào gây khác biệt giữa hai hệ điều hành.
