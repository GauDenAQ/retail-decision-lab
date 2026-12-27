# P05 • Nên hỗ trợ hồ sơ dở dang nào trước khi hết thời gian nhân viên?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Khi tới lượt, còn bao nhiêu người cần hỗ trợ?](../../training/defense/questions.md#p05)**

Chạy `.\.venv\Scripts\python.exe lab.py run P05 --profile small --seed 42`.

## Kiến thức cần biết

Điều phối viên hỗ trợ chốt kế hoạch hai ngày khi biết trạng thái hiện tại của từng hồ sơ. Có thể nhắn, gọi ngay hay sau 24 giờ hoặc không can thiệp. Dù được hỗ trợ, khách vẫn phải thực hiện đủ bước thông tin, xác minh, xác nhận và kích hoạt. Mục tiêu là số lượt hoàn tất tăng thêm kỳ vọng trong bảy ngày. Giới hạn cứng là số phút nhân sự trong hai ngày, cửa sổ trợ giúp, điều kiện liên hệ và một lựa chọn mỗi hồ sơ. So với đến trước phục vụ trước và ưu tiên hiệu quả tăng thêm trên phút.

Ví dụ đang dừng ở bước xác nhận. Xác suất qua bước này tăng từ 0,4 lên 0,7 sau khi gọi. Xác suất qua bước kích hoạt tiếp theo là 0,6. Hỗ trợ tăng 0,3 × 0,6 = 0,18 lượt hoàn tất kỳ vọng. Chỉ báo cáo mức tăng 0,3 sẽ bỏ qua rủi ro dừng ở bước cuối.

## Đề bài giao cho kỹ sư

Mỗi hồ sơ i có bước đang dừng kᵢ, danh sách các bước đã xong, số giờ chờ và xác suất có điều kiện pᵢₛ đi tiếp tại từng bước. Phương án a tốn tᵢₐ phút và chỉ thay đổi pᵢₖ thành p'ᵢₖ. Lợi ích vᵢₐ bằng (p'ᵢₖ − pᵢₖ) nhân tích các pᵢₛ ở mọi bước sau k. Mô hình giả định xác suất của từng bước đã điều kiện hóa theo việc đến được bước đó.

Chọn biến nhị phân xᵢₐ tối đa hóa Σ vᵢₐxᵢₐ với Σₐ xᵢₐ ≤ 1 và Σ tᵢₐxᵢₐ ≤ T. Mỗi hồ sơ chọn đúng bước dở dang, không tự động hoàn tất thay khách. Không gửi ở thời điểm quá 72 giờ kể từ khi dừng. Tập rỗng khả thi khi T không âm. Nộp danh sách mã, bước, kênh, độ trễ cùng mục tiêu dự báo. Báo số phút, chi phí và tỷ lệ bỏ dở kỳ vọng trước và sau.

## Bài giải tham khảo

[Bộ giải](model.py) • [Kiểm tra tệp](audit.py) • [Ca đối chiếu](test_p05.py)


Mỗi hồ sơ dừng ở một trong bốn bước. Kênh nhắn trong ứng dụng cần chỉ số sử dụng số từ 0,25. Cả hai kênh cần đồng ý liên hệ và dưới hai lần tiếp cận gần đây. Thời lượng theo bước lần lượt là 3, 5, 4, 3 phút khi nhắn và 7, 11, 8, 6 phút khi gọi. Chi phí giả định 1,2 nghìn đồng/phút, thêm 0,3 khi nhắn hoặc 2,5 khi gọi. Chi phí chỉ để theo dõi. Tín hiệu dừng, độ quen thuộc kênh số, thời gian chờ và độ khó tạo xác suất dự báo. Chấm lại với hệ số nhu cầu và độ nhạy ẩn. Hỗ trợ có thể phản tác dụng.

**Quy hoạch động.** Gọi F(i,t) là điểm lớn nhất với i hồ sơ đầu và tối đa t phút. F(0,t) bằng 0. So sánh F(i−1,t) với mọi F(i−1,t−tᵢₐ) + vᵢₐ vừa thời gian. Đọc toàn bộ lựa chọn từ hàng trước ngăn việc cấp hai lượt hỗ trợ cho một khách. Hòa điểm thì giữ phương án cũ. Duyệt từ cuối bảng để khôi phục quyết định.

Với N hồ sơ, tối đa A lựa chọn, T phút, thời gian O(NAT). Bảng điểm giữ hai hàng, nhưng khôi phục cần thêm NT byte. Quá 35 triệu ô thì dùng tham lam theo hiệu quả mỗi phút, báo khả thi và cận trên là tổng các giá trị tốt nhất từng khách khi bỏ quỹ thời gian. Thuật toán này có thể bỏ phí thời gian dư. Chẳng hạn ba phương án độc lập tốn 5, 4, 4 phút với lợi ích 0,36, 0,26, 0,26. Có 8 phút, tham lam đạt 0,36 còn hai phương án sau đạt 0,52.

Trong lần phát triển với 500 hồ sơ, seed 473, quỹ 900 phút, ưu tiên đến trước đạt 18,175 lượt tăng thêm khi chấm ẩn. Tham lam đạt 29,595 và quy hoạch động đạt 29,566. Quy hoạch động thắng về dự báo (30,071 so với 29,871) nhưng thua nhẹ ngoài mẫu. Tỷ lệ bỏ dở khi dùng quy hoạch động giảm từ 75,96% xuống 70,04%, chi phí 1.205,3 nghìn đồng. Dùng `--seed 473` trên lệnh đầu bài để tái tạo. Không coi chênh lệch nhỏ này là bằng chứng thống kê.

## Thí nghiệm tự làm

Thêm ngân sách riêng cho từng ngày. Mở rộng trạng thái để kiểm soát cả hai nhưng tránh cấp trợ giúp hai lần cho một hồ sơ. Tạo trường hợp còn phút ngày mai nhưng quyền hỗ trợ hết hôm nay. Chạy `.\.venv\Scripts\python.exe -m pytest projects/P05 -q`. Chấm 30 điểm mô hình, 30 điểm đối chiếu vét cạn, 20 điểm tính chi phí và 20 điểm phân tích dự báo sai. Bỏ qua bước bắt buộc hoặc dùng tương lai đều chưa đạt.

## Thực tế triển khai

Đây là bài về quỹ phút gộp cho hai ngày. Chưa xét số người từng khung giờ, khách tự hoàn tất trước lượt gọi hay yêu cầu hỗ trợ mới. Cần nhật ký thời điểm dừng, lịch sử xác nhận, thời lượng theo loại việc và nhóm ngẫu nhiên không hỗ trợ khi phù hợp. Trước khi gọi phải kiểm lại trạng thái và quyền liên hệ. Dừng nếu phát sinh bỏ qua xác minh hoặc tăng khiếu nại, chuyển về quy trình hỗ trợ do người kiểm soát.
