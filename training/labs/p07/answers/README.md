# Lời giải mẫu · Phân công và xếp lịch P07

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Một lịch tối ưu cho seed 42

| Chuyên viên | Khoảng phút | Hồ sơ | Kỹ năng | Giá trị sau phí, nghìn đồng |
|---|---|---:|---|---:|
| 0 | 0–20 | 4 | B | 145 |
| 0 | 40–60 | 6 | B | 150 |
| 0 | 60–80 | 1 | A | 95 |
| 1 | 0–30 | 7 | A | 60 |
| 1 | 30–50 | 3 | A | 90 |
| 1 | 60–90 | 5 | A | 95 |

Hồ sơ 0 và 2 chờ. Không có phí chuyển. Tổng giá trị bằng $145+150+95+60+90+95=635$ nghìn đồng. Lịch dùng 60 phút của người 0 và 80 phút của người 1. Người 0 còn hai đoạn trống 20–30 và 80–90. Gộp chúng thành 20 phút sẽ vi phạm tính liên tục.

**Cận trên bằng tay.** Chỉ chuyên viên 0 nhận B. Cửa sổ 0–30 của người này chứa tối đa một việc vì mỗi việc cần ít nhất 20 phút. Cửa sổ 40–90 chứa tối đa hai việc. Với người 1, hai cửa sổ 0–50 và 60–90 lần lượt chứa tối đa hai và một việc. Vậy cả ca có tối đa sáu việc. Sáu giá trị trước phí cao nhất là 150, 145, 95, 95, 90, 60. Tổng 635, không thể tăng bằng cách chuyển người vì mọi phí đều không âm. Lịch trên đạt cận nên tối ưu.

## Hai cách tính độc lập

**Lời giải mẫu.** [Mã tìm kiếm](sample.py) liệt kê các cặp người và giờ khả thi trên lưới 10 phút. Mọi mốc sẵn sàng, hạn, giờ nghỉ và thời lượng trong đề đều là bội của 10. Với mỗi người, giữ nguyên thứ tự việc của một lịch hợp lệ bất kỳ rồi đẩy từng việc sang trái đến thời điểm hợp lệ sớm nhất. Mốc đầu là bội của 10 và cộng thêm thời lượng vẫn cho bội của 10. Nếu gặp giờ nghỉ thì chuyển sang cửa sổ tiếp theo. Bằng quy nạp, không việc nào kết thúc trễ hơn lịch cũ. Do đó có một lịch tối ưu trên lưới dù học viên được nộp phút nguyên bất kỳ.

Mã biểu diễn mỗi chuyên viên bằng chín ô thời gian, dùng các bit để phát hiện trùng. Với mỗi hồ sơ, thử các ô còn hợp lệ hoặc cho chờ. Cận trên của một nhánh lấy giá trị đã đạt cộng giá trị tốt nhất còn có thể lấy riêng cho từng hồ sơ chưa xét, bỏ qua mâu thuẫn giữa các hồ sơ ấy. Nếu cận không vượt lịch tốt nhất đang có, bỏ nhánh. Trong trường hợp xấu nhất, số nhánh tăng theo tích số lựa chọn của từng hồ sơ. Lưới 10 phút chỉ đúng với cấu hình đã nêu.

**Chuẩn chấm.** [Hàm optimal_value](../cli.py) không đọc lời giải mẫu. Với mỗi chuyên viên $j$ và tập hồ sơ $S$, giữ phút kết thúc sớm nhất $F_j(S)$, khởi đầu $F_j(\varnothing)=0$. Thử nối từng việc $i$ còn lại có kỹ năng phù hợp. Trong cửa sổ $[a,b)$ đặt $s=\max(F_j(S),r_i,a)$. Nếu $s+p_i\le\min(b,d_i)$ thì cập nhật $F_j(S\cup\{i\})$ bằng thời điểm kết thúc nhỏ nhất. Các cửa sổ đã sắp theo thời gian.

Nếu hai lịch phục vụ cùng tập cho cùng người, giá trị ròng bằng nhau. Lịch kết thúc sớm hơn có thể đợi để thực hiện bất kỳ phần tiếp theo nào của lịch kia. Vì vậy giữ một mốc sớm nhất cho mỗi tập là đủ. Mọi lịch đều có một việc cuối, nên truy hồi xét đủ mọi tập khả thi theo quy nạp. Chọn hai tập khả thi rời nhau có tổng giá trị lớn nhất. Phần còn lại chờ.

Với hai người và tối đa $w$ cửa sổ mỗi người, bước tạo tập tốn $O(wn2^n)$ thời gian, bộ nhớ $O(2^n)$. Mã ghép trực tiếp hai danh sách, tối đa $O(4^n)$ phép xét cặp. Có thể tính trước giá trị tốt nhất trên mọi tập con của phần bù để giảm bước ghép còn $O(n2^n)$. Cả hai cách vẫn chỉ hợp bài nhỏ.

## Khi tăng quy mô

Lọc trước các cặp thiếu kỹ năng hoặc không có khoảng trống đủ dài. Có thể thử xếp theo giá trị ròng mỗi phút rồi hoán đổi cục bộ, hoặc dùng mô hình khoảng thời gian tùy chọn có ràng buộc không chồng lấn. So nghiệm với cận từ việc bỏ qua giờ nghỉ, thời điểm sẵn sàng và hạn, vẫn giữ kỹ năng cùng tổng công suất. Lấy nghiệm tối ưu của mô hình nới lỏng hoặc cận trên hợp lệ của nó. Một lịch tham lam của mô hình nới lỏng không tự động là cận.

Để kiểm nhanh, nhóm theo chuyên viên, sắp tăng theo giờ bắt đầu, kiểm cặp kế tiếp và xác nhận từng việc nằm trọn một cửa sổ. Với số cửa sổ cố định, chi phí $O(n\log n)$. Nếu tối ưu số việc trước, cần so cặp (số việc, giá trị) theo thứ tự từ trái qua phải. Đây là mục tiêu khác với bài đang chấm.
