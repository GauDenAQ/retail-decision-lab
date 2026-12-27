# P11 mở rộng · Bài thực hành kiểm toán quyết định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đơn vị tiền là nghìn đồng. Tự giải trên giấy trước khi xem [các phép kiểm nhỏ](test_merchant.py). Mỗi câu có một tiêu chí chấm cụ thể.

## Đề

1. **Hai ngày, 2 điểm.** Ngày 1 có mua thật 40, nội bộ 60 và rút ra 20. Ngày 2 chỉ hoàn trả 20. Giữ 75% tiền bán hàng sang hôm sau. Tính dãy ghi có, ghi nợ, chi ra, số dư và tổng giá trị nguồn vốn theo 4%/365 mỗi ngày. Nếu bỏ toàn bộ tiền bán hàng thì sao?
2. **Ghép trùng, 2 điểm.** Hôm nay có hai khoản 1.000 cùng mã a và hôm qua có đúng một khoản đi 1.000 mã a. Hôm qua có thể đối soát. Xác suất từng ngày có thể đối soát là 1/2. Tính tiền mua ước tính theo ghép trực tiếp và sau khi điều chỉnh. Nêu một cách phát sinh khiến cả hai đều sai. Phân biệt với kết luận sai rằng đây là bằng chứng giao dịch gian lận.
3. **Chọn gói, 2 điểm.** Một hộ có hai gói khả thi với chi quỹ 1 và 2, lãi ròng 6 và 10. Quỹ bằng 2. So cách tham lam theo lãi trên chi và tối ưu theo nhóm. Thêm hộ thứ hai chỉ có một gói chi 1 cho lãi 7. Khi đó chọn thế nào?
4. **Ghép cặp, 2 điểm.** Ba tình huống có chênh lệch trung bình +1.618,46, +1.323,43 và −3.787,44. Cho hai tình huống đầu cùng trọng số. Tìm trọng số tình huống cuối khiến trung bình đổi dấu. Để ước lượng sai số chuẩn ở ba trọng số bằng nhau, cần những dữ liệu nào?
5. **Truy nguyên phần mềm, 2 điểm.** Tại gốc kho chạy `python -B -m research.merchant.inspect_case --seed 5801` trong .venv. Đối chiếu chênh lệch khi đổi nguồn với dòng 5801 của [bảng phát triển](development_clusters.csv). So sánh kết luận khi quan sát riêng hộ chịu mất mát lớn nhất với kết luận trên 100 hạt đánh giá.

## Lời giải và thang chấm

**1.** Ghi có lần lượt 100, 20. Ghi nợ 80, 0. Chi ra 0, 10. Số dư cuối 20, 30. Tổng 50 nghìn đồng-ngày, giá trị vốn 50 × 0,04/365 ≈ 0,00548 nghìn. Bỏ tiền bán hàng, số dư là −20, 0 nên mất 20 × 0,04/365 nghìn. Cho 1 điểm nếu cân hai ngày và 1 điểm nếu giải thích đúng phần mất vốn tạm thời.

**2.** Ghép một đối một xác định M = 1.000 tại E = 2.000. Đối soát trực tiếp giữ lại 1.000. Điều chỉnh M/(1/2) = 2.000 nên giữ 0. Nếu đó là hai giao dịch mua và khoản chi nhà cung cấp tình cờ trùng dấu vết, tiền mua thật là 2.000. Chỉ từ số tiền đã làm tròn và mã đối tác rút gọn không thể kết luận động cơ. Cho 1 điểm nếu ghép đúng đa tập và 1 điểm cho phản ví dụ.

**3.** Tỷ lệ 6 và 5 khiến tham lam chọn gói đầu, lãi 6, còn thừa 1 đơn vị do mỗi hộ chỉ nhận một gói. Quy hoạch động chọn gói thứ hai lãi 10. Khi có thêm hộ, phương án tốt nhất gồm hai gói chi 1, tổng lãi 13. Cho 1 điểm cho mỗi trường hợp.

**4.** Đặt A = (1.618,46 + 1.323,43)/2 và q là trọng số cuối. Trung bình bằng (1 − q)A − 3.787,44q, đổi dấu tại q = A/(A + 3.787,44) ≈ 27,97%. Cần ba hiệu ghép trên mỗi hạt để tính trung bình theo hạt, sau đó lấy SD mẫu của 100 trung bình chia 10. Ba trung bình riêng không cho biết hiệp phương sai. Cho 1 điểm cho ngưỡng và 1 điểm cho đơn vị ghép.

**5.** Cộng đóng góp chưa làm tròn của các nhóm mất gói, thêm gói, đổi gói và giữ nguyên cho −2.975,9373 nghìn, khớp cột `switch`. Riêng hộ 138 là một tình huống được chọn vì có mất mát lớn nhất. Trên 100 hạt đánh giá, chênh lệch trung bình riêng khi đổi nguồn là −3.787,44 nghìn mỗi danh mục, còn tiêu chí chính ba tình huống là −281,85. Cho 1 điểm khi tái hiện được tổng và 1 điểm nếu phân biệt minh họa chọn sau với phép so sánh chốt trước.

