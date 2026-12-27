# Phòng thực hành · Khi nào nên chờ thêm tín hiệu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đọc [giao thức](PROTOCOL.md) trước. Dùng giấy, bảng tính hoặc Python với thư viện chuẩn. Không dùng kết quả nhìn lại để đổi quy tắc điều động trên cùng tập.

## Bài 1 · Quyền mua và quyền thực hiện (2 điểm)

Trong 750 hồ sơ có 620 đúng hạn, 45 hoàn tất muộn, còn lại tồn. Có 50 hồ sơ chờ quá 120 phút, trong đó 20 hồ sơ tồn. Đã làm lại 1.600 phút và còn 8 lần sửa bắt buộc đã biết. Đã mua quyền cho 24 người và chuyển 8 người vào phút 60, 12 người vào phút 120. Hãy tính điểm và SLA, nêu lý do chờ lâu và tồn có thể cùng bị trừ.

## Bài 2 · Quyết định đầu ngày (3 điểm)

Đếm được 55 lượt trước phút 30. Từ bảng hối tiếc dưới đây, chọn số nhân viên cần chuyển ngay. Giải thích tại sao bài toán có 28 lịch cố định và 140 quy tắc có phản ứng ở lần hai nếu được báo đường tải.

| x | y tốt nhất nếu dồn sớm | Tiếc nuối dồn sớm | y tốt nhất nếu dồn muộn | Tiếc nuối dồn muộn |
|---:|---:|---:|---:|---:|
| 0 | 24 | 124,80 | 0 | 0,00 |
| 4 | 20 | 104,00 | 0 | 33,80 |
| 8 | 16 | 83,20 | 0 | 72,16 |
| 12 | 12 | 62,40 | 0 | 119,23 |
| 16 | 8 | 41,60 | 0 | 180,34 |
| 20 | 4 | 20,80 | 0 | 242,64 |
| 24 | 0 | 0,00 | 0 | 304,94 |

Tự tính lại một hàng bằng công thức trong README. Cập nhật quyết định khi hai nửa giờ tiếp theo có lần lượt (11,11), (22,23) hoặc (33,33) lượt. Vì sao không thể mặc định biết chắc đường tải ở lần hai?

## Bài 3 · Bảo vệ kiểm toán (3 điểm)

Chỉ còn một người phù hợp từ phút 570 đến phút 600. Ba việc đều sẵn sàng, các cặp (thời lượng, hạn) là (30,589), (10,590), (10,591). Không có sửa. Xét mọi thứ tự, bỏ qua việc không còn đủ chỗ. EDF có tối ưu số đúng hạn không? Tính điểm của hai lịch khác nhau nếu không mua quyền.

Sau đó chạy ví dụ trong README. Dùng `copy.deepcopy` trên bản ghi, lần lượt sửa người nhận việc thành `True`, xóa một lần sửa khỏi sổ và thay điểm thêm 0,01. Giải thích vì sao chỉ kiểm tra cân đối hồ sơ chưa đủ và vì sao Python cần so cả kiểu dữ liệu.

## Bài 4 · Quyết định có điều kiện (2 điểm)

Từ [bảng từng ngày](days.csv), lấy chênh lệch candidate trừ reference trên từng hạt ở shift và reversal. Viết biểu thức kỳ vọng nếu tỷ trọng reversal trong hai loại ngày bất thường là p. Tìm p hòa vốn rồi làm lại với delayed. Vì sao không nên dùng riêng tỷ trọng này để quyết định mua quyền?

---

## Đáp án đối chiếu sau khi tự làm

1. Tồn 85. Phí quyền 2,4, thực hiện 7,6, chờ 25, tồn 21,25, làm lại 20. Tổng 76,25. Điểm 543,75, SLA bằng 620/750 ≈ 82,67%. Chờ lâu phản ánh trải nghiệm, tồn phản ánh nghĩa vụ cuối ngày. Sự chồng lấn là giả định của hàm điểm cần được thẩm định.
2. Lấy cực đại mỗi dòng rồi lấy cực tiểu, nhận 83,20 ở x = 8. Với x = 4k có 7 − k khả năng cho mỗi y. Tổng từ 1 đến 7 bằng 28, tổng bình phương bằng 140. Ba cập nhật cho y lần lượt bằng 0, 12, 16. Hai thế giới có thể có cùng quan sát đến phút 90 rồi đi theo hai hướng khác nhau.
3. Hai thứ tự làm việc dài trước đều chỉ hoàn tất muộn một việc và tồn hai, điểm −0,50. Bốn thứ tự còn lại bỏ việc dài khi thiếu thời gian, hoàn tất hai việc ngắn đúng hạn và tồn một, điểm 1,75. Thuật toán EDF chỉ là quy tắc hàng chờ. Số lượng cân đối vẫn có thể che giấu phân công sai, phí sai hoặc nhầm mã. Python cho `True == 1`, kiểm toán phải từ chối cả khi giá trị so bằng.
4. Gọi a, b là chênh lệch trung bình ghép cặp trên shift và reversal. Tìm nghiệm của a + (b − a)p = 0 trong [0,1]. Xem `reversal_share` trong [bảng tổng hợp](summary.json). Mỗi chính sách có thể thắng ở một phần khác của khoảng. Cần thêm tỷ trọng ngày thường, so với lịch không mua quyền và thẩm định giá chuyển ca.

## Câu hỏi bảo vệ và nâng cấp

- Chứng minh hai cách tính hàng đợi trong bộ lập kế hoạch và kiểm toán tương đương khi tồn đầu ngày bằng không.
- Nếu người trực có quyền rút đồng ý ở phút 85, cần bổ sung quan sát gì để vẫn bảo đảm báo trước và không thay ca đang làm?
- Thử mô hình nhiều ngày với giới hạn đổi ca liên tiếp, chi phí theo từng người và quyền từ chối. Tách tập thiết kế với tập đánh giá mới. Khi tăng số tổ và số mốc, hãy so tìm kiếm động với liệt kê trên bài nhỏ trước khi mở rộng.
