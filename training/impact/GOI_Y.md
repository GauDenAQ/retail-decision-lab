# Gợi ý · Một nhãn đo hai lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Gợi ý 1 · Từ mục tiêu đến đại lượng quan sát

Nếu biết xác suất thật p của mỗi hành động, hiệu ròng một người là m × (p[R] − p[T]) − (c[R] − c[T]). Lợi ích tự nhiên khi không liên hệ bị triệt tiêu vì cả hai so với cùng một mốc. Nếu T chọn 0 thì p[T] vẫn là xác suất tự duy trì hoạt động, không được thay bằng 0.

Đề chỉ cho biết A, Y và hai bộ số e, q. Chia `e_pct`, `q_pct` cho 100. Với từng hành động a, lấy

```text
IPW     H[a] = 1{A=a} × Y / e[a]
AIPW    Z[a] = q[a] + 1{A=a} × (Y − q[a]) / e[a]
```

Thay p lần lượt bằng H, Z trong hiệu ròng và cộng theo lô. Giá trị hiệu chỉnh có thể vượt [0,1]. Không chặn lại và không lấy trọng số cho phí đã biết. Khi R = T, hai số hạng bằng nhau kể cả khi Y = 1. Nếu A khác cả R lẫn T thì IPW chỉ còn hiệu phí, còn AIPW vẫn có hiệu dự báo.

## Gợi ý 2 · Tính tay rồi mới viết vòng lặp

Lấy m = 120, R = 1, T = 2, e = (0,35, 0,15, 0,50), q = (0,80, 0,20, 0,95). Phí R trừ T bằng 4 − 12 = −8 nên ta cộng 8. Quan sát A = 1, Y = 1.

- IPW cho 120 × (1/0,15 − 0) + 8 = **808**.
- AIPW cho 120 × (0,20 + 0,80/0,15 − 0,95) + 8 = **558**.
- Nếu A = 0, cả hai lựa chọn đều khác A. IPW bằng 8 còn AIPW bằng 120 × (0,20 − 0,95) + 8 = −82.

Các số này là đóng góp của một quan sát. Để tự kiểm tính đúng, chỉ trong ví dụ giấy này giả sử p = (0,40, 0,59, 0,46). Liệt kê sáu trạng thái dưới đây. Xác suất một trạng thái bằng e[a] nhân p[a] khi Y = 1, hoặc nhân 1 − p[a] khi Y = 0.

| A | Y | Xác suất | IPW | AIPW |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0,21 | 8 | −82 |
| 0 | 1 | 0,14 | 8 | −82 |
| 1 | 0 | 0,0615 | 8 | −242 |
| 1 | 1 | 0,0885 | 808 | 558 |
| 2 | 0 | 0,27 | 8 | 146 |
| 2 | 1 | 0,23 | −232 | −94 |

Nhân từng cột với xác suất rồi cộng. Cả hai kỳ vọng cùng bằng 120 × (0,59 − 0,46) + 8 = **23,6**. Số thật này không xuất hiện trong đề. Khi phân công ngẫu nhiên có xác suất dương, chính sách và q đã chốt trước, kỳ vọng của phần hiệu chỉnh trong Z là p[a] − q[a]. Cộng kỳ vọng không đòi các phân công cùng tầng độc lập. Phương sai lại phụ thuộc vào cách ghép.

## Gợi ý 3 · Tránh khoảng quá hẹp

Tính 8 hiệu d trong từng lô, không ghép lô này với lô khác. Dùng `statistics.stdev(d)`, không dùng `pstdev`. Mỗi đầu khoảng bằng trung bình cộng hoặc trừ `t975 × stdev(d) / sqrt(8)`. Đây là khoảng xấp xỉ vì số lô nhỏ và phân phối có thể lệch. Không suy diễn thành một bảo đảm với xác suất 95% cho từng người.

Ví dụ sáu trạng thái phỏng theo RDL-103 trong `quality/uplift_confirmation/lesson.py`. Đây là bài tập độc lập, không lấy danh sách xác nhận để tạo đề.
