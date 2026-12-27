# Đánh giá việc điều phối lại trước khi thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Quy tắc tính điểm và cận](CONTRACT.md) · [Vấn đề cần giải](https://github.com/GauDenAQ/retail-decision-lab/issues/10) · [Cam kết mẫu](plan.sha256)

## Điều gì sẽ được đo?

Việc tính cả chi phí xáo trộn trong khi phân bổ có cải thiện kết quả mô phỏng sau khi trừ chi phí này không? Chỉ đánh giá việc chọn lại một lịch trong cùng kỳ 30 ngày. Không giả định biết ai sẽ mua, phát sinh chi phí thực tế hay lợi ích cuối kỳ khi lập lịch.

Mỗi hạt gồm 1.000 khách, tám nhân viên, ba sản phẩm và tối đa ba kênh. Đề xuất gốc do luồng P02–04 phát sinh. Hạn mức theo vùng, kỹ năng và quyền liên hệ lấy từ cùng một bộ dữ liệu. Số phút mỗi người tính chung cho kỳ. Không xếp lịch theo giờ thực. Phần giữ chỗ mỗi đề xuất làm tròn lên một đồng, điểm dự báo làm tròn tới đồng gần nhất, hòa ở nửa đồng chọn số chẵn. P04 chỉ đưa việc rà soát.

Bắt đầu với lịch do cùng bộ tối ưu lập khi chưa có kế hoạch trước đó. Mỗi lần thay đổi bắt đầu từ đúng lịch này. Không gộp tuần tự các lần thay đổi. Chấm việc hủy, thay đề xuất và bàn giao theo mức 600, 200 và 50 đồng. Đó là chi phí tăng thêm ngoài phí của kênh. Không trừ gì khi buộc hủy vì rút đồng ý. Các mức này là giả định của bộ sinh, chưa được định giá với doanh nghiệp.

## Bốn tình huống ghép cặp

| Mã | Quỹ còn | Vắng | Rút đồng ý trong cả tập |
|---|---:|---:|---:|
| absence | 100% | 1 | 0% |
| withdrawals | 100% | 0 | 10% |
| contraction | 75% | 0 | 0% |
| combined | 80% | 1 | 6% |

Số rút là tỷ lệ nhân quy mô, lấy sàn trước khi chọn. Sắp thứ tự theo dấu kiểm cố định theo hạt, loại biến động và mã. Việc chọn không dùng lịch hay nhãn đầu ra. Một người vốn không đồng ý có thể xuất hiện trong danh sách, khi đó không phát sinh lượt hủy mới. Người nghỉ ở hai kịch bản là một. Nhóm rút ở tình huống kết hợp nằm trong nhóm rút ở tình huống riêng. Hạn mức liên hệ theo từng kênh giữ nguyên.

## Chọn trước năm đối chứng

So với ứng viên tính cả phí khi chọn, năm cách dưới đây luôn được chấm trên lịch gốc với cùng mức phí. Thứ tự cũng là quy tắc phá hòa.

1. Giữ việc cũ còn phù hợp theo giá trị giảm dần rồi lấp chỗ trống.
2. Xóa kế hoạch cũ, tham lam theo giá trị.
3. Tham lam theo phần lợi thêm so với hủy việc cũ.
4. Tương tự nhưng chia cho khoản giữ chỗ, mẫu số tối thiểu một đồng.
5. Dùng cùng bộ tối ưu như ứng viên nhưng không đưa lịch cũ vào quá trình chọn.

Đối chứng chính của từng lần thay đổi là phương án có **điểm kế hoạch** tốt nhất trong năm cách. Không dùng kết quả cuối kỳ để chọn đối chứng. Đề xuất lịch bằng cách so ứng viên với đối chứng cũng trên điểm kế hoạch, giữ đối chứng nếu hòa. Phép kiểm chính vẫn dùng ứng viên nguyên bản, kể cả khi thua ngay lúc lập lịch. Cận đối ngẫu chỉ áp dụng cho điểm kế hoạch.

## Kết quả và giới hạn

Chấm trên nhãn ẩn chung theo khách của [thế giới gốc](../src/retail_lab/world.py). Lợi ích gộp và chi phí thực hiện làm tròn lần lượt tới đồng cho từng lượt. Điểm sau biến động bằng tổng lợi ích gộp trừ tổng thực chi, rồi trừ phí thay đổi lịch đúng một lần.

Phép chính duy nhất là **trung bình điểm sau biến động của ứng viên trừ đối chứng chính** theo 100 hạt mới. Mỗi hạt góp trung bình bốn chênh lệch, không coi 400 lượt là 400 mẫu độc lập. Dùng khoảng t hai phía 95% với 99 bậc tự do và kiểm định hai phía ở mức 5% nếu phương sai dương. Nếu phương sai bằng 0 chỉ mô tả. Đây là suy luận xấp xỉ theo cơ chế sinh. Không mở rộng bảo đảm xác suất sang các nghiên cứu cũ hay dữ liệu ngân hàng.

Mọi so sánh theo tình huống, mức phí, đối chứng đơn lẻ, chênh lệch dự báo, lỗi chiều, quy mô lớn và tốc độ chỉ dùng mô tả. Đếm đảo chiều khi hiệu điểm kế hoạch dương và hiệu sau biến động âm. Tính trung bình, phân vị 10% nội suy tuyến tính theo vị trí (n−1)/10, trung vị và số thắng, hòa, thua theo hiệu chính xác. Chấm lại với phí nhân 0 và 2, giữ nguyên các lịch và đối chứng. Không suy ra hiệu quả sau khi tối ưu lại theo các phí khác.

Mẫu phát triển có hạt 3701. Dùng riêng 100 số nguyên ngẫu nhiên phân biệt để xác nhận, ghi cam kết trước khi mở. Kiểm mọi lịch, kể cả khi ứng viên thua. Ghi lỗi và dừng nếu không hợp lệ, không rút bù hạt. Đối chiếu bảng, tái lập quyết định trên cùng máy trước công bố. Không nhập dữ liệu thực hoặc phát lệnh thực.
