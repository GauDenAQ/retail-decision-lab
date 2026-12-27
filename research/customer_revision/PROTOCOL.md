# RDL-77 · Thiết kế sửa trước khi đo lại

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã đọc [kiểm chéo](../../quality/customer_review/README.md) và biết kết quả cũ ở cả hai tập. Đây là sửa lỗi có mục tiêu và đo hồi cứu. **Không còn tập mù trong lần chạy này.** Không rút thêm hạt, không thay kết luận đã khóa và không chọn mô hình theo điểm mới. Nếu muốn xác nhận độc lập, cần một đợt khác với thiết kế và mã băm do Leader công bố trước khi mở hạt mới.

## Điều chỉnh duy nhất

- [Journey](../journey/PROTOCOL.md) giữ mọi quyết định. Đếm số mã ở phiên sau nằm ngoài tập đặt trước cho candidate, kể cả khi tập đặt trước rỗng. Đổi kênh trên cùng mã vẫn thuộc tập cũ. Các chính sách không đặt rồi tối ưu lại giữ cách đếm cũ. So sai khác mọi chỉ tiêu và quyết định ở cả bốn tình huống, thêm ca riêng 6101 với 9 hồ sơ và quỹ (0,3).
- [Merchant](../merchant/PROTOCOL.md) dùng cờ lịch sử có sẵn. Khi ngày xuất phát t−1 không hoạt động, không thể rút khoản vòng. Loại khả năng ghép ngày đó cho **tất cả** phương án dựa vào phép ghép, gồm reference, candidate, covered, greedy. Không xóa ghi có, không đổi ngày có đối soát, xác suất quan sát, mẫu số mùa vụ, chi phí, quỹ hoặc dòng tiền thật. Ngày t không hoạt động vẫn có thể nhận khoản trả. Đối chiếu cùng hộ, cùng lịch sử, cùng dòng tiền tương lai cho mọi phương án và hai bản. Chỉ perfect được dùng tương lai để tạo cận.
- Kiểm tra thứ tự tối ưu theo dung sai quyết định 10⁻⁹, riêng với dung sai chấm tiền 10⁻⁶ nghìn. Đếm ngày và hộ phải nguyên. Thử ca một hộ lãi 5 × 10⁻⁷, sửa sổ thành một phần ngày, đảo dòng theo thời điểm và tráo kế hoạch. Đối chiếu kế hoạch ở bộ kiểm bằng cách tính lại từ lịch sử công khai.

## So sánh

Chạy riêng 12 hạt phát triển mỗi bài rồi 100 hạt từng bài đã dùng. Kiểm khóa nguồn gốc, đối chiếu lại mọi chỉ tiêu gốc theo hàng, không gộp hai tập. Giữ chỉ tiêu Journey là candidate trừ rolling trong base trên từng lô 180 hồ sơ. Merchant dùng trung bình đều của ba hiệu candidate trừ reference trên cùng hạt, đơn vị nghìn đồng cho 320 hộ trong 90 ngày. Tính cả chênh lệch giữa hai hiệu và thay đổi của từng phương pháp so với chính nó. Báo từng bối cảnh, kể cả phương án thua, số hộ đổi gói và số trường hợp lọc. Báo trung bình, SD mẫu, khoảng t mô tả 95% nếu có biến thiên và thắng/hòa/thua với ngưỡng 10⁻⁸. Không kiểm định ưu thế sau chọn. Mỗi hạt là một đơn vị. Không coi nhiều tình huống trên cùng hạt là độc lập.

Chi phí và tham số đều là giả định mô phỏng. Không dùng các con số này để ra quyết định với người thật.
