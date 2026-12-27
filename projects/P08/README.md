# Bao nhiêu vốn nên chuyển giữa sản phẩm, kỳ hạn và vùng để giữ rủi ro đuôi trong giới hạn?

`python lab.py run P08 --profile small --seed 42`

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Cùng phân bố lỗ từng tài sản, tại sao nên đổi danh mục?](../../training/defense/questions.md#p08)**

## Kiến thức cần biết

Đầu quý, ban kế hoạch giả lập chia một quỹ cố định cho ba dòng sản phẩm, hai kỳ hạn và bốn vùng trong một năm. Có thể giữ nguyên tỷ trọng. Mục tiêu là lợi nhuận sau phí chuyển vốn và sau khi trừ điểm phạt rủi ro. Lợi nhuận chưa trừ điểm phạt vẫn báo riêng. Đơn vị triệu đồng. Các ngưỡng hoàn toàn giả định.

CVaR mức α là lỗ trung bình trong phần 1 − α trường hợp tệ nhất, bao gồm trọng số lẻ ở biên. Với 4 mức lỗ 1, 2, 4, 10 có xác suất bằng nhau và α = 0,625, lấy 1,5 quan sát lớn nhất nên CVaR = (10 + 0,5 × 4) / 1,5 = 8. Lỗ ở đây là tổn thất tín dụng theo kịch bản. Kỳ vọng lợi nhuận đã trừ tổn thất một lần. Điểm phạt đuôi là sở thích quản trị rủi ro, không phải dòng tiền.

## Đề bài giao cho kỹ sư

Cho ma trận tỷ lệ tổn thất L, biên trước lỗ r, tỷ trọng cũ b. Trả 24 tỷ trọng w ≥ 0 cộng bằng 1. Không vượt trần từng dòng, vùng, ô và mức lỗ từng kịch bản. Giữ tỷ trọng ngắn hạn tối thiểu. Điểm trên một đơn vị vốn là (r − mean L)ᵀw − phí × ½Σ|w−b| − λ CVaR(Lw). Ước tính từ n kịch bản có cùng xác suất. Không lấy kịch bản chấm để chọn w. Đối chứng chia đều, cạnh tranh tối đa hóa riêng lợi nhuận. Không dùng đối chứng vi phạm. Nếu không có phân bổ đạt giới hạn, báo vô nghiệm và dừng so sánh. Hòa điểm có thể chọn bất kỳ nghiệm cùng mục tiêu.

## Bài giải tham khảo

[Mã LP](model.py) · [Kiểm tra bằng thứ tự thống kê](audit.py) · [Thử nghiệm biên](test_p08.py). Tối thiểu hóa theo t biểu thức t + Σ max(0,Lₛw − t) / [n(1 − α)]. Đưa từng phần dương và trị tuyệt đối về biến phụ với hai bất đẳng thức. Ma trận thưa cần O(n × 24) bộ nhớ, giải LP bằng HiGHS. Sàng theo biên trung bình có thể dồn vốn vào các nhóm cùng chịu cú sốc. Phí đủ lớn có thể khiến giữ nguyên là tối ưu. Nghiệm tối ưu chỉ áp dụng cho tập kịch bản huấn luyện hữu hạn. Các kịch bản chấm được tạo sau quyết định và dùng chung giữa các chính sách.

## Thí nghiệm tự làm

Chạy `python lab.py run P08 --set penalty=0 --set correlation=0.9`, đổi penalty thành 0.5 và 1.5. Vẽ lợi nhuận và CVaR, đánh dấu điểm ngoài mẫu bị chi phối. Kiểm tra bằng `python -m pytest projects/P08`. Bài đạt khi tính đúng phần lẻ ở biên, không nhầm hệ số phạt thành tiền thực chi và không vi phạm mức tập trung. Trong mẫu, khi λ tăng, nghiệm tối ưu không được tăng CVaR nếu các giả định khác cố định.

## Triển khai thực tế

Cần phân phối lỗ đồng thời, dòng tiền đáo hạn, giá chuyển vốn, chi phí tái cân bằng và các giả định thanh khoản được kiểm chứng. Mẫu nhỏ dễ bỏ sót đuôi. Thử đối chiếu ngược qua các giai đoạn căng thẳng. Dừng và đưa về hội đồng xét lại nếu quan hệ giữa nhóm thay đổi, đối chứng không còn khả thi hoặc dự báo dữ liệu thiếu.
