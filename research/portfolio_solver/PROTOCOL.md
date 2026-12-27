# Điều phối nhiều cách giải với điều kiện bảo vệ điểm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là giao thức phát triển nội bộ. Không mở kho đánh giá đã khóa, không thay [bản gốc v0](../../dispatch/optimizer.py), [nghiên cứu v1](../scheduling/README.md) hay điểm của chúng. Chỉ xét điểm dự báo của lịch theo [hợp đồng](../../dispatch/CONTRACT.md).

## Điều kiện cần kiểm

Trên đầu vào hợp lệ, nếu chứng minh được tối ưu thì lịch tìm được không thể kém bất kỳ lịch khả thi của v0. Nếu chưa chứng minh, phải chạy v0 và giữ ít nhất số điểm đó. Chỉ bảo đảm so với v0 chạy được, kiểm hợp lệ trên cùng đề và môi trường, đặt một luồng cho thư viện số. Giữ v0 nếu hòa khi đã chạy v0. Nếu yêu cầu chính xác danh sách lượt như v0 trong mọi trường hợp hòa, phải chọn chế độ luôn so cả hai. Không suy từ điểm kế hoạch ra kết quả sau thực hiện.

- `guard` chạy v1 và kiểm theo từng mức. Gặp chứng cứ tối ưu thì được dừng. Nếu chưa đủ, thử bài toán nguyên chính xác khi quy mô thích hợp rồi quay về v0.
- `compare` luôn gọi cả hai. Dùng thêm bộ giải nguyên ở cùng điều kiện và giữ cận tốt nhất đã kiểm.
- Khi không có bằng chứng và v0 không hợp lệ, chỉ cung cấp lịch dự phòng có nhãn suy giảm. Tùy chọn nghiêm ngặt phải dừng bằng lỗi rõ ràng. Nếu hai chứng cứ mâu thuẫn, dừng ngay.

## Thiết kế đo

Dùng riêng các hạt phát triển 7201–7205. Mỗi hạt có ba quy mô 80/4, 1.000/8, 10.000/80 khách và nhân viên, mỗi quy mô gồm lịch đầu kỳ và `combined` cùng cơ chế của `dispatch.market`. Biến động dùng lịch đầu kỳ do v0 tạo. So v0, v1, guard, compare trên cùng đề. Đảo vòng thứ tự bốn phương pháp theo hạt và tình huống. Đơn vị điểm là đồng dự báo trong kỳ 30 ngày. Mỗi phương pháp đo một lượt trên mỗi đề sau khi làm nóng rồi tái lập riêng, không dùng thời gian làm điều kiện dừng thuật toán.

Thời gian guard và compare bao gồm đối soát và kiểm chứng bên trong, v0 và v1 là thời gian gọi riêng bộ lập lịch. Đo kiểm tra bên ngoài riêng cho cả bốn, gồm `dispatch.audit.audit`, `market.source_check` và kiểm lại chứng cứ bổ sung khi có. Báo số cải thiện, hòa, thấp hơn v0, số lần phải gọi lại v0, số chứng nhận tối ưu và thời gian từng cặp. Dùng trung vị tỷ số v0/chế độ và nêu số lần chậm hơn. Mẫu chỉ mô tả việc phát triển trên một máy.

Ca đối nghịch có quỹ 101 theo phản biện RDL-82 cùng các biến thể ngẫu nhiên công khai, trường hợp tỷ số đồng hạng, kênh chật, thiếu một đơn vị quỹ và số tiền lớn khiến quy hoạch động không thích hợp. Kiểm riêng bằng vét cạn hoặc công thức độc lập khi có thể. Thử giả lập bộ giải hỏng, thiếu chứng cứ và cận sai. Giữ mọi ca kém hoặc chậm. Không đổi hạt khi gặp lỗi.

Ưu tiên chế độ giữ được điểm v0, sau đó xét chi phí và khả năng kiểm tra. Khi có bất kỳ phần tử hợp lệ nào dưới điểm của v0 phải dừng đánh giá, điều tra và ghi rõ trước lần đo lại. Không dùng kết quả này làm cam kết độ trễ của dịch vụ.
