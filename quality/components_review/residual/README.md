# Hậu kiểm sáu lịch thị trường chưa đạt cận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Khuyến nghị dùng ngoại tuyến để kiểm chứng.** Bốn lịch ban đầu đạt tối ưu. Hai lịch còn lại có thể tăng đúng 2 đồng dự báo mỗi lịch. Tăng như vậy cần thay đề xuất của 6 và 7 khách trong hai nghiệm tìm được. Phương pháp chưa được kiểm trên hạt mới, chưa có cơ sở thay bộ mặc định hoặc cập nhật lịch đang dùng.

Đây là nhánh nghiên cứu sau khi đã biết kết quả. Chọn đủ sáu ca có nhãn `open` trong 30 ca thị trường của [hồ sơ khóa](../../../research/portfolio_components/development.json). Không dùng hạt xác nhận. Các cận dưới và cận trên dưới đây đều do phép kiểm mới xác lập, đơn vị đồng dự báo trong 30 ngày. Giữ nguyên nhãn cũ và giá công khai.

| Cỡ | Hạt | Đề | v3 | Cách cận phụ cũ | Tối ưu hậu kiểm | Tăng |
|---|---:|---|---:|---:|---:|---:|
| 1.000 | 7503 | Ban đầu | 1.480.070 | 28 | 1.480.070 | 0 |
| 1.000 | 7503 | Biến động | 1.211.943 | 58 | 1.211.943 | 0 |
| 1.000 | 7505 | Ban đầu | 1.648.947 | 216 | 1.648.947 | 0 |
| 10.000 | 7502 | Biến động | 14.611.131 | 6 | 14.611.133 | 2 |
| 10.000 | 7504 | Ban đầu | 16.620.572 | 5 | 16.620.574 | 2 |
| 10.000 | 7504 | Biến động | 14.331.868 | 18 | 14.331.868 | 0 |

Lịch mới ở hạt 7502 giữ nguyên khoản giữ chỗ 13.200.000 đồng. Lịch mới ở hạt 7504 dùng thêm 2 đồng, đạt 16.500.000 đồng. Tổng thời lượng gọi không đổi ở cả hai. Số khách bị thay đổi là so với lịch v3 đã lưu. Hàm mục tiêu vẫn dùng lịch `prior` của đề cho mọi khoản phạt. Khi có nhiều nghiệm, [search.py](search.py) thử giữ người cũ cho cuộc gọi giữ nguyên, chỉ chấp nhận nếu cả lịch khả thi và điểm không đổi. Chưa chứng minh số lần thay đổi là ít nhất.

## Lệnh và hồ sơ

```powershell
.venv/Scripts/python.exe -B -m quality.components_review.residual --check
.venv/Scripts/python.exe -B -m quality.components_review.residual --rebuild
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider quality/components_review/residual
```

- [incumbents.json](incumbents.json) chứa lịch gốc do [capture.py](capture.py) dựng lại từ v0 khi cần lịch cũ và từ v2 khi v3 hòa điểm. Hồ sơ và đầu vào sau biến động phải có cùng dấu với báo cáo gốc.
- [certificates.json](certificates.json) chứa lịch mới nếu có, giá và phân nhánh, sổ đối chiếu và thời gian của phép đo. Mã SHA-256 chuẩn hóa LF là `f3a091dc250d09693274d421d65c7f22c0f473ca2f452e72a1cdf3cac098fa90`. Lệnh `--check` không chạy bộ giải. Lệnh `--rebuild` tính lại trong bộ nhớ. Các trường thời gian chỉ là quan sát lịch sử, không tham gia quyết định tối ưu.
- Các lệnh chỉ tạo hồ sơ lần đầu là `python -m quality.components_review.residual.capture` rồi `python -m quality.components_review.residual --write` trong môi trường dự án. Cả hai từ chối ghi đè. Giữ cùng dấu tệp trong [đợt kiểm trước](../README.md).

## Chứng minh bằng số nguyên

Gọi C là điểm v3 ban đầu, W là điểm lịch đang kiểm, T = W + 1. Đầu tiên kiểm trực tiếp lịch theo [hợp đồng](../../../dispatch/CONTRACT.md), sổ tính lại độc lập và phép đối soát nguồn. Lịch chứng minh mức W đạt được. Cần bác bỏ mọi khả năng đạt T.

1. [reduction.py](reduction.py) dùng giá gốc trên thang 10⁶ để giữ mọi lựa chọn có thể thuộc một lịch đạt ít nhất C + 1. Mỗi khách có một lựa chọn bỏ qua với đúng phí hủy nếu áp dụng. Chọn một lịch có giá trị cao hơn C nên không thể mất nhiều hơn dư địa hiện có so với cận chưa lấy sàn ở bất kỳ khách nào. Nếu tổng mức lớn nhất của mọi khách ở một tài nguyên không vượt hạn mức, có thể bỏ chiều đó. Với các lựa chọn cùng lượng dùng trên những chiều còn lại, chỉ giữ giá trị tốt nhất. Cố định khách còn một lựa chọn và trừ các lượng dùng bắt buộc. Hạn mức phụ của từng nhân viên lấy từ vét cạn số cuộc gọi theo độ dài trên số phút còn lại.
2. [search.py](search.py) dùng MILP để tìm lịch, LP để gợi ý giá. Có thể tách thành hai trường hợp nhận và loại một lựa chọn của một khách. Khi chênh cận LP sau quy đổi lớn hơn 250 đồng, thử tách một lần ở biến phân số gần 0,5 nhất. Ngưỡng này chọn sau quan sát, chỉ ảnh hưởng công việc cần làm. [proof.py](proof.py) bác nhánh thiếu hoặc sai định danh. Không suy ra tính tối ưu từ thông báo LP hay MILP.
3. Trên một nhánh, gọi b là hạn mức còn lại, F là giá trị cố định và q là giá không âm theo thang D = 10⁹. Mỗi phương án của khách i có lượng dùng u và giá trị g. Đặt Mᵢ bằng giá trị lớn nhất của Dg − q·u trên nhóm đó. Dư địa S bằng q·b + ∑Mᵢ − D(T − F). Muốn đạt T thì tổng các khoản lỗ Mᵢ − (Dg − q·u) cộng với q·w của tài nguyên thừa w phải không vượt S. Hệ thức đúng bằng khai triển khi w = b − ∑u. Từng khoản không âm.
4. [join.py](join.py) chỉ giữ các chiều có giá dương, nên miền xét có thể rộng hơn miền khả thi. Điều này an toàn để bác bỏ T. Tách xen kẽ các nhóm đã sắp theo mức lỗ của lựa chọn tốt thứ hai. Ở mỗi nửa, lưu lỗ thấp nhất cho từng tổng lượng dùng, loại lỗ lớn hơn S. Mã hóa hỗn hợp dùng cơ số lớn hơn tổng lượng lớn nhất của cả hai nửa trên từng chiều nên không có nhớ giữa các trường. Duyệt mọi vector thừa w nằm trong hạn mức với q·w ≤ S. Ghép hai khóa cộng đúng b − w, kiểm tổng lỗ hai bên cộng giá phần thừa. Nếu không thể đạt T ngay trong miền mở rộng thì cận nguyên không vượt W.
5. Giới hạn từng bảng là 450.000 trạng thái, nhiều nhất 5 chiều có giá dương và tối đa 5.000 tổ hợp phần thừa trước lọc. Vượt trần hoặc chưa bác được khả năng tăng điểm thì lệnh dừng lỗi. Không cắt bảng để nhận chứng minh. Ở hạt 7504 sau biến động với 10.000 khách, còn 112 nhóm sau phép chiếu. Hai bảng có 262.305 và 120.026 trạng thái. Dư địa chỉ cho phép thừa tối đa 25 đồng và buộc dùng hết hai hạn mức kênh có giá dương.

## Chi phí và giới hạn

Đo một lượt sau thiết kế trên Windows, Python 3.10.7, SciPy 1.15.3, NumPy 2.2.6, một luồng tính số. Sáu ca dùng 3,196 giây để dựng đề và đối chiếu lịch đầu vào, 6,235 giây tìm lịch và giá, 3,389 giây kiểm lại. Tổng ba phần 12,820 giây. Đỉnh bộ nhớ thường trú toàn tiến trình 252,81 MiB. Không gồm công chạy v0, v2 hay v3 để có hồ sơ đầu vào, chi phí đọc, ghi tệp và khởi động chương trình. Không so trực tiếp thời gian này với thời gian lập lịch từ đầu. Thử nghiệm mới dùng lại mã rút gọn và bộ xác minh cận khi tạo và khi đọc hồ sơ. Sáu kiểm thử riêng đối chiếu với vét cạn, quy hoạch động một chiều, nhánh thiếu, sửa điểm, đổi người và giới hạn bộ nhớ. Chưa đánh giá sai số dự báo thực tế hoặc chi phí triển khai.
