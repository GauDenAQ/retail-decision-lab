# Bài tự học · Kiểm tra một quyết định dự phòng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng [quy tắc P04](README.md) và [bảng kết quả](development.json). Làm trên giấy các ca nhỏ trước khi xem đáp án. Không dùng dữ liệu thật. Nộp bảng tính, mã kiểm nghiệm riêng và một trang giải thích kết luận. Thang 100, đạt khi từ 80 và không có lỗi cứng, rò rỉ thông tin tương lai hay bỏ ca thua.

## Đề

**1. Dựng lại dòng tiền, 20 điểm.** Một đề xuất có Δ = 1.000, u = q = 0,5, PD = 0,02 và LGD = 0,5. Trần tổng 60 và trần vùng 60. Giữ nguyên PD. Tính D, EAD, K, EL, G và điểm nếu dùng đúng dự báo. Nếu nhu cầu nhân 1,32, đề xuất có vi phạm cứng ban đầu không? Có được chọn theo mô hình bảo vệ không? Tính lại khoản phạt, lưu ý không trừ EL hai lần.

**2. Liệt kê và phản ví dụ, 25 điểm.** Một hồ sơ có đúng hai phương án với cặp (vốn danh nghĩa, thu dự báo) bằng (100, 20) và (89, 18,5). Đây là các hệ số tự tạo cho bài toán chọn, không cần suy ngược P04. Cả hai có u = q = 0,5. Trần tổng và vùng đều 100, EL đủ rộng. Liệt kê mọi nghiệm hợp lệ kể cả giữ nguyên. So kết quả khi s = 0 và s = 0,16 với Γ = 1. Nêu tình huống mà nghiệm được bảo vệ thua.

Làm lại với hai hồ sơ ở hai vùng khác nhau, mỗi hồ sơ có một đề xuất vốn 4,6 và thu 1, giữ nguyên u, q. Trần tổng 10 và vùng 6. Liệt kê bốn tập con và so Γ = 1 với Γ = 2 ở s = 0,16.

**3. Phản biện bộ chấm, 25 điểm.** Từ hạt 4201, gọi API cho ba tình huống. So sánh mã băm, danh sách chỉ số và giá đối ngẫu. Thay danh sách phương án mới bằng danh sách gốc, tính lại checksum rồi chấm. Tạo hai ca lỗi khác, một ca sai điểm và một ca sai giá. Giải thích vì sao chỉ kiểm checksum không đủ. Tự viết phép tính E và dựng ví dụ chỉ vượt vùng.

**4. Đọc thống kê và mở rộng, 30 điểm.** Đọc `traces` theo `fields`, tự tính trung bình ba hiệu điểm từng hạt so với đệm 5%, chênh hai cực tiểu và trung bình ba mức thiếu cao nhất ở tình huống tăng mạnh. Báo một hạt thua dù nhu cầu tăng. Giải thích tại sao không dùng 90 làm cỡ mẫu. Đề xuất thay đổi để xử lý hàng trăm vùng, nêu cách so với liệt kê ở quy mô nhỏ.

## Gợi ý đáp án và câu hỏi bảo vệ

1. D = 250, EAD = 482,5, K = 57,9, EL = 4,825. G = 20,75 − 5,79 − 9 − 4,825 = 1,135. Phí giữ 2,1 vốn bằng 0,042. Điểm 1,093. Khi nhân 1,32, D = 330, EAD = 537,7, K = 64,524 và EL = 5,377. Vượt tổng và vùng cùng 4,524 nên chỉ phạt 4,524. G = 27,39 − 6,4524 − 9 − 5,377 = 6,5606 và điểm 1,9946. Giả định EL được phép đủ lớn. Kế hoạch gốc hợp lệ, quy tắc bảo vệ loại đề xuất. Vì sao có vượt vốn mà điểm lại tăng?
2. Với một hồ sơ, giữ nguyên cho −2 do phí trên toàn bộ trần. Hai lựa chọn riêng cho 20 và 18,28. Cấm lấy cả hai. Nhân vốn danh nghĩa với (0,31 + 0,69 × 0,25 × 1,32)/(0,31 + 0,69 × 0,25), được 111,4404 và 99,1820. Chỉ phương án sau chịu được đỉnh. Nếu thực hiện đúng dự báo, bảo vệ mất 1,72 điểm. Với hai hồ sơ, rỗng và từng đề xuất riêng luôn được phép, điểm lần lượt −0,2 và 0,892. Chọn cả hai cho 1,984. Một đỉnh và một vùng thường cần 5,1263 + 4,8631 ≈ 9,9894, còn hai đỉnh cần 10,2525. Vì sao bảo vệ từng vùng riêng chưa đủ để suy ra bảo vệ tổng?
3. Dùng [ca sửa sai](test_reserves.py) để đối chiếu sau khi tự làm. Với `stamp`, loại khóa `checksum` khỏi bản ghi trước khi tính lại. Nghiệm gốc bị loại ở trần bảo vệ. Giá âm hoặc điểm sai một đơn vị cũng phải bị phát hiện. Ví dụ y = (32,11,10,11), C = 100, R = 31 cho E = 1 do vùng đầu dù tổng chỉ 64. Một người biết cấu trúc bản ghi có thể tính lại checksum. Nếu họ thay cả quyết định lẫn mọi số liệu bằng một nghiệm khác hợp lệ thì cần bằng chứng nào để xác nhận nguồn gốc phương pháp?
4. Trung bình ba hiệu theo hạt là +263,24, chênh hai cực tiểu −372,27. Ba mức thiếu cao nhất trung bình 9.878,89 cho nghiệm mới và 14.336,39 cho đệm 5%. Hạt 4209 khi tăng mạnh thua 994,73. Các tình huống cùng hạt dùng chung hồ sơ, nhiễu và quyết định. Đơn vị lấy mẫu là hạt. Với nhiều vùng, thay các tổ hợp bằng biến ngưỡng và phần dương ở cuối [chứng minh](MATH.md). Thử mọi Γ nguyên trên bốn vùng, cả khi có độ rộng bằng nhau hoặc bằng 0. Cận LP chênh ít có chứng minh hết rủi ro sai mô hình không?

