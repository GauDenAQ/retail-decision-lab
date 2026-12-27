# Cách lập dự toán một đợt thử nghiệm ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Các giả định dưới đây dùng để thực hành lập giá dịch vụ. Không có căn cứ để coi đây là giá thị trường, báo giá đã duyệt hoặc tiền tiết kiệm của một tổ chức. Mỗi cột là một phương án độc lập, đơn vị **VND trước thuế**.

| Phạm vi | Thấp | Cơ sở | Cao | Ngày công thấp / cơ sở / cao |
|---|---:|---:|---:|---:|
| P07 · Phân công | 56.565.000 | 110.506.667 | 203.971.429 | 15 / 26 / 42 |
| P01 · Phân bổ kênh | 70.740.000 | 137.685.334 | 243.417.143 | 19 / 33 / 51 |
| P03 · Tiền gửi | 84.645.000 | 156.501.334 | 273.422.858 | 23 / 38 / 58 |

- **Thấp.** Một nguồn đầu vào đối soát sẵn và một vòng kiểm. Giả định hạ tầng 1,2 triệu, môi trường kiểm bổ sung 0,8 triệu, dự trù bảo hành 1,5 triệu, dự phòng 8%, biên mục tiêu 20%.
- **Cơ sở.** Phải ghép một số bảng và kiểm lại hai vòng. Các khoản tương ứng 2,4 triệu, 1,6 triệu, 3 triệu, 12%, 25%.
- **Cao.** Nhiều ngoại lệ, phải đối chiếu thêm lịch sử và kiểm thử lại. Các khoản tương ứng 5 triệu, 3 triệu, 5 triệu, 18%, 30%.

Giá vốn ngày công lần lượt là 2,2 triệu cho phụ trách sản phẩm, 2,6 triệu cho dữ liệu, 3,1 triệu cho tối ưu, 2,5 triệu cho phần mềm và 2,1 triệu cho kiểm định. Giá vốn đã phân bổ chi phí sử dụng nhân sự và tổ chức công việc. Đây là giả định chi phí của đơn vị cung cấp, tách biệt với lương cá nhân, đơn giá tính cho bên mua và thời gian lịch. Hạ tầng là khoản phân bổ cho môi trường được cấp sẵn. Khoản kiểm bổ sung chỉ dành cho tài nguyên chạy nghiệm thu, không tính lại ngày công kiểm định. Chưa dự kiến phí thư viện thương mại, nên cột bản quyền là 0. Bảo hành chỉ dự trù sửa lỗi đúng phạm vi đã chốt trong 30 ngày sau bàn giao.

Lấy tổng giá vốn cộng dự phòng rồi chia cho **1 trừ biên mục tiêu**, làm tròn lên đến một đồng ở bước cuối. Ví dụ P01 cơ sở có 85,2 triệu tiền công và 7 triệu chi phí khác. Sau 12% dự phòng, giá vốn là 103.264.000 đồng. Chia cho 0,75 được 137.685.333,33… đồng, làm tròn lên 137.685.334 đồng. Cách nhân 1,25 sẽ chỉ tạo biên 20% trên giá bán.

Xem [chi tiết từng vai trò](estimate.csv), [hàm định giá](pricing.py) và [kiểm đối chiếu bằng phân số](../tests/test_commercial.py). Khi thay giả định trong mã, tạo lại tệp bằng `python -m commercial.pricing --write`. Kiểm riêng bằng `python -m commercial.pricing` và `python -m pytest tests/test_commercial.py -q`. Hàm `price` nhận số tiền nguyên VND và tỷ lệ dạng chuỗi thập phân hoặc Decimal. Giá vốn âm, giá trị không hữu hạn và biên ngoài [0,1) đều bị từ chối. Hàm dùng phân số để chia chính xác trước khi làm tròn lên. Tỷ lệ có tối đa 12 chữ số thập phân.

Khi sửa bảng tham số, mỗi bài cần đủ ba kịch bản thấp, cơ sở và cao theo thứ tự đó. Mỗi kịch bản dùng đủ năm vai trò. Ngày công, đơn giá ngày và chi phí bổ sung trong cấu hình là số nguyên Python không âm. Nếu thêm một vai trò hoặc một kịch bản, cần sửa đồng thời cấu trúc đầu vào và bảng xuất. Bộ tính từ chối hàng thừa hoặc thiếu để tránh cộng ngày công mà bỏ sót tiền lương.

Dự toán không bao gồm kết nối hệ thống vận hành, phí dữ liệu hoặc kênh thật, tiền khuyến mại, trực vận hành, nâng cấp bảo mật hay chuyển giao sản phẩm dài hạn. Lập dự toán tích hợp riêng sau khi đo khối lượng, giao diện, yêu cầu dự phòng và quy trình quản trị mô hình.
