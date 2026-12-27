# P06 • Hoàn tiền thế nào để quỹ đủ chi cả khi mọi người cùng đạt trần?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Bảng tổng chi có đủ để ký quỹ hoàn tiền?](../../training/defense/questions.md#p06)**

Chạy `.\.venv\Scripts\python.exe lab.py run P06 --profile small --seed 42`.

## Kiến thức cần biết

Trước kỳ sao kê, nhóm sản phẩm chọn một ngưỡng chi, tỷ lệ và trần hoàn chung cho nhóm thẻ tham gia, hoặc không tổ chức. Tối đa hóa lợi nhuận tăng thêm trong kỳ, dùng nghìn đồng để báo cáo. Quỹ phải đủ để trả toàn bộ mức đã hứa. So với hoàn một tỷ lệ phẳng cùng điều kiện quỹ.

Ví dụ giao dịch 1.010.000 đồng, trả lại 10.000 đồng, ngưỡng 1.000.000 đồng. Hoàn 1% toàn bộ giá trị ròng nếu đạt ngưỡng, trần 15.000 đồng. Khách nhận 10.000 đồng. Nếu trả lại thêm 1 đồng, tổng ròng 999.999 đồng không đạt ngưỡng nên hoàn bằng 0. Một chương trình chỉ hoàn trên phần vượt ngưỡng là một bài khác.

## Đề bài giao cho kỹ sư

Theo mỗi thẻ i, mô phỏng chi tiêu nền trước hoàn trả, phần ví khác có thể chuyển sang thẻ, giao dịch hủy và phần dồn từ kỳ sau. Gọi Sᵢ là chi tiêu ròng đủ điều kiện sau hủy, T là ngưỡng, r là số điểm cơ bản, C là trần. Tiền hoàn Rᵢ bằng 0 nếu Sᵢ < T, ngược lại lấy số nhỏ hơn giữa C và phần nguyên của Sᵢr/10.000. Mọi tính toán thanh toán dùng đồng nguyên.

Chọn duy nhất một bộ (T, r, C) trong lưới. N thẻ tham gia thì phải có NC ≤ quỹ. Tối đa hóa tổng doanh thu biên từ phần chi tiêu thực tăng sau hoàn trả trừ tổng Rᵢ. Loại chi tiêu nền và số dồn từ kỳ sau khỏi lợi ích nhưng vẫn trả hoàn nếu đủ điều kiện. Không mở chương trình luôn khả thi. Nộp chính sách và bảng kiểm quỹ, phân biệt chi phí dự báo, thực chi mô phỏng và nghĩa vụ tối đa.

## Bài giải tham khảo

[Bộ giải và hạch toán](model.py) • [Chấm lại bằng số nguyên](audit.py) • [Kiểm thử biên](test_p06.py)


Mỗi hồ sơ trong kịch bản là một chủ thẻ đủ điều kiện tham gia. Chi tiêu quan sát được chia thành phần đang qua thẻ và phần ở kênh khác. Đây là giả định mạnh, vì ngoài đời tổ chức phát hành thường không quan sát hết ví khác. Tỷ lệ chuyển phụ thuộc độ quen thuộc kênh số, tỷ lệ hoàn hiệu dụng sau khi xét trần và khả năng đạt ngưỡng. Người đã đạt trần không có động lực chuyển thêm. Phần mua sớm từ tháng tới chỉ được dùng khi gần ngưỡng, có phản ứng và số dư ví đủ. Cả khoản nền và khoản kích thích đều bị trừ phần dự kiến hoàn trả trước khi tính thưởng.

Đối chứng mặc định hoàn phẳng 1%, trần 35 nghìn đồng hoặc thấp hơn nếu quỹ thiếu. Đối chứng mạnh hơn `best_flat` tìm tỷ lệ và trần tốt nhất khi ngưỡng bằng 0. Lưới chung có sáu ngưỡng từ 0 đến 8 triệu, năm tỷ lệ từ 0,25% đến 2%, bốn trần từ 15 đến 60 nghìn, thêm các trần phẳng 1% theo bội nghìn đến trần cũ. Giữ mọi lựa chọn phẳng trước đó giúp việc nới quỹ không vô tình loại một phương án đang tốt. Mỗi lựa chọn được tính trên tất cả thẻ. Hòa điểm ưu tiên trần thấp, ngưỡng thấp, tỷ lệ thấp, không chi nếu không có lãi. Duyệt M chính sách trên N thẻ mất O(MN) thời gian và O(N) bộ nhớ. Tối ưu chỉ được chứng minh trên lưới đã công bố.

Bộ kiểm định tính từng thẻ bằng số nguyên, tách biệt phép tính theo mảng của bộ giải. Kịch bản với 1.000 thẻ, seed 473 cho kết quả sau khi chấm lại chi tiêu và mức nhạy ẩn.

| Chính sách | Chi thực mô phỏng | Cam kết tối đa | Lợi nhuận ròng |
|---|---:|---:|---:|
| Hoàn phẳng 1% | 27.033,659 | 35.000 | −13.769,706 |
| Phẳng tối ưu | 8.588,401 | 35.000 | 7.640,128 |
| Tối ưu cả ngưỡng | 8.588,401 | 35.000 | 7.640,128 |

Ở seed này, đặt ngưỡng không có lợi hơn hoàn phẳng đã hiệu chỉnh. Phương án chọn tỷ lệ 0,25%, trần 35 nghìn. Tái tạo bằng `--seed 473`. Chỉ giữ quỹ bằng dự báo có thể thiếu, trong khi quy tắc NC luôn bảo đảm cả khi mọi người cùng đạt trần. Chênh lệch phải trả thêm nếu chỉ giữ quỹ dự báo nằm trong `overspend_if_only_expected_k`. Mức vượt quỹ cam kết bằng 0 theo thiết kế, không chứng minh mô hình dự báo chính xác.

## Thí nghiệm tự làm

Chuyển sang chỉ hoàn phần vượt ngưỡng. Viết kiểm thử ngưỡng đúng, trên và dưới đúng một đồng, trả hàng toàn phần và cả nhóm cùng chạm trần. Thử `--set conversion_scale=0` và `--set refund_bp=10000`, sau đó chạy `.\.venv\Scripts\python.exe -m pytest projects/P06 -q`. Chấm 30 điểm cho hạch toán nguyên, 30 điểm cho cam kết, 20 điểm cho so sánh các chính sách, 20 điểm cho trường hợp không có lợi ích. Không đạt nếu đếm giao dịch dồn kỳ vào phần phát sinh mới hoặc vượt quỹ.

## Thực tế triển khai

Cần quy tắc ghi sổ và làm tròn, giao dịch bị hủy sau sao kê, dữ liệu loại trừ, chi phí mạng thẻ, doanh thu biên và hành vi sau chương trình. Trước khi triển khai phải thử trên nhóm đối chứng ngẫu nhiên, đo nhiều kỳ để phát hiện mua sớm và chi tiêu bị dịch chuyển. Nếu chi phí bất thường hoặc sai điều kiện, tạm dừng nhận thêm đăng ký, xử lý đúng nghĩa vụ đã cam kết và chuyển kỳ sau về chính sách cũ sau phê duyệt.
