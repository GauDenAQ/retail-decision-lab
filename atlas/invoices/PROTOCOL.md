# C24 · Chọn hóa đơn khi có thể trễ thanh toán

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

## Đăng ký trước khi chạy

[VietinBank mô tả dịch vụ chuỗi cung ứng](https://www.vietinbank.vn/doanh-nghiep/san-pham-dich-vu/giai-phap-chuoi-va-nganh/giai-phap-chuoi-cung-ung-31-html). [HSBC trình bày quyền chọn nhận tiền sớm của bên cung cấp](https://www.business.hsbc.com/en-gb/solutions/supply-chain-finance). Hai trang chỉ xác lập bối cảnh. Tất cả cấu trúc danh mục, mức phí, chi phí, giới hạn và kịch bản dưới đây đều do nhóm nghiên cứu đặt ra. Không mô hình hóa quy trình cấp tín dụng, điều khoản hay hành vi của ngân hàng cụ thể.

Một lượt xét cùng lúc 24 hóa đơn nguyên khối từ 12 nhà cung cấp giả định đủ điều kiện và tự nguyện tham gia. Mỗi bên bán gắn một trong bốn bên mua. Tối đa một hóa đơn mỗi bên bán và 10 đơn vị vốn trên một bên mua. Không bắt buộc giải ngân hết vốn. Một đơn vị vốn bằng 10 triệu đồng. Số tiền ghi điểm tính bằng **nghìn đồng** cho toàn lượt, chưa tính vỡ nợ, thuế, rủi ro pháp lý hoặc vốn theo quy định.

- Dùng Python 3.10.7, random.Random riêng cho từng seed từ 74101 đến 74164. Theo thứ tự bên mua 0–3, bên bán 0–2 rồi lựa chọn 0–1, gọi randint lần lượt cho số đơn vị vốn a từ 2–7, kỳ hạn d từ 15–75 ngày, chênh lệch thu và chi vốn m từ 1–3 nghìn đồng mỗi đơn vị mỗi ngày, chi phí cố định c từ 10–55 nghìn đồng mỗi hóa đơn.
- Điểm danh nghĩa của hóa đơn là a × d × m − c. Mỗi ngày chậm trả làm mất thêm 3a nghìn đồng. Trong mô hình tối ưu, nhiều nhất một bên mua chậm 30 ngày. Suy ra điểm xấu nhất bằng tổng danh nghĩa trừ 90 nhân số đơn vị lớn nhất đã cấp cho một bên mua.
- Ba quy tắc cùng thông tin. Tham lam lấy phần dương theo điểm danh nghĩa trên vốn giảm dần, hòa ưu tiên số thứ tự nhỏ. Tối ưu danh nghĩa dùng đúng ràng buộc. Tối ưu tình huống xấu nhất xét lần lượt trần vốn mỗi bên mua từ 0–10. Với cùng mục tiêu ưu tiên điểm danh nghĩa cao, sau đó vốn ít, sau đó dãy mã hóa đơn tăng dần nhỏ hơn theo thứ tự từ điển.
- Chính là ngân sách 24 và một bên mua trễ. Ghi chênh lệch ghép cặp về điểm xấu nhất, danh nghĩa và số nhà cung cấp so với tối ưu danh nghĩa. Báo số thắng, hòa, thua, trung bình và cực trị. Chạy thêm ngân sách 16 và 32, hai bên mua trễ, và số ngày trễ 10 hoặc 60. Giữ nguyên quyết định khi đổi cách chấm. Không gán xác suất cho cú sốc.
- Vì phương pháp tối ưu trực tiếp điểm xấu nhất, thắng thước đo này là hệ quả thiết kế. Chỉ nghiên cứu tiếp nếu không vi phạm, tổng danh nghĩa mất tối đa 5% so với tối ưu danh nghĩa ở **từng ngân sách**, điểm xấu nhất tốt hơn nghiêm ngặt ít nhất 32/64 lượt ở ngân sách 24, và điểm trung bình khi hai bên cùng trễ 30 ngày không giảm ở bất kỳ ngân sách nào. Các ngưỡng là giả định đào tạo. Kết quả đạt cũng chỉ cho phép làm thêm mô phỏng.
- Đối chiếu nghiệm bằng vét cạn độc lập trên ca nhỏ. Ghi cả quyết định, điều kiện thất bại và kiểm tra bằng thuật toán độc lập. Không đổi ngưỡng sau khi mở kết quả. Thử nghiệm bổ sung này tách khỏi 16 bài và 100 cặp đã nghiệm thu.
