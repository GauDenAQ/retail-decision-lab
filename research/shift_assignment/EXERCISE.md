# Bài thực hành P07 · Bảo vệ quyết định của trưởng ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Thời lượng gợi ý 75 phút. Nộp một trang quyết định, bảng tính tay và mã Python kiểm sổ. Phần tính tay dùng **nghìn đồng**, phần kiểm sổ dùng **đồng**. Ghi quyết định trước khi xem kết quả thực hiện, kể cả khi đoán lịch đó sẽ thua.

## Quy ước chung

Tất cả hồ sơ đã sẵn sàng. Mỗi hồ sơ đã bắt đầu phải làm trọn trên cùng một người. Giờ hẹn là giờ dự kiến bắt đầu, hạn là thời điểm hoàn tất muộn nhất để nhận đủ giá trị. Hoàn tất muộn mất 40% giá trị, đúng phút hạn vẫn nhận đủ.

Thời lượng thực bằng p phút dự kiến cộng −5, 0 hoặc +5 với xác suất 1/5, 3/5, 1/5. Các việc độc lập trừ khi đề nói khác. Mỗi lần sắp bắt đầu, kiểm còn đủ p + 5 phút trong ca hay không. Nếu thiếu, để hồ sơ đó vào hàng chờ và xét hồ sơ tiếp theo. Không biết trước nó có thể xong sớm. Không chèn việc mới ngoài thứ tự đã chọn.

## 1. Ưu tiên theo hạn có luôn đúng? · 15 điểm

Ca 55 phút. Một người đủ kỹ năng làm hai hồ sơ. Không tính phí ngoài trễ. Các việc tồn không có giá trị.

| Hồ sơ | p | Hạn | Giá trị |
|---|---:|---:|---:|
| A | 20 | 15 | 100 |
| B | 20 | 20 | 75 |

Tính điểm hai thứ tự khi thời lượng đúng dự kiến. Chứng minh cận trên bằng cách xét từng hồ sơ riêng lẻ. Cận này còn đúng cho **từng lượt thực hiện có nhiễu** trong mọi bài toán cùng loại không? Nếu bác bỏ, hãy cho một ví dụ ngắn.

## 2. Khóa việc dở · 20 điểm

Ca 70 phút, đang ở phút 15. Người 0 đã bắt đầu A lúc 0 và vẫn đang làm. Người 0 phải nghỉ ngay sau khi xong A. Người 1 đang rảnh và chỉ có kỹ năng làm B. Ba hồ sơ cùng vùng, chủ quan hệ đều là người 0.

| Hồ sơ | p | Hạn | Giá trị | Lịch gốc |
|---|---:|---:|---:|---|
| A | 20 | 30 | 80 | Người 0, phút 0 |
| B | 20 | 35 | 70 | Người 0, phút 20 |
| C | 40 | 65 | 50 | Chưa hẹn |

Phí tiếp quản khi người khác chủ quan hệ phục vụ là 18. Đổi người được hẹn hoặc hủy hẹn mất 6 một lần. Mỗi hồ sơ tồn mất 8.

- Tính phân phối giờ kết thúc A khi đã quan sát đến phút 15.
- Chốt lịch cho B, C. Giải thích có được phục vụ B trước phút 20 hay không và nêu giả định có thể làm thay đổi câu trả lời.
- Tính điểm danh nghĩa phần còn lại, kỳ vọng phần còn lại và điểm cả ca nếu mọi việc mất đúng số phút dự kiến. Tách từng khoản trừ.

## 3. Đúng kỳ vọng, sai một lượt · 25 điểm

Một người, ca 60 phút, hai việc. Không tính phí ngoài trễ, hồ sơ tồn không có giá trị.

| Hồ sơ | p | Hạn | Giá trị |
|---|---:|---:|---:|
| A | 25 | 60 | 100 |
| B | 30 | 55 | 50 |

Tính kỳ vọng của hai thứ tự, chỉ ra trường hợp việc sau bị chặn và trường hợp được làm nhưng muộn. Chọn một lịch rồi mới mở tình huống thực hiện bên dưới. Đề xuất cách kiểm hai lịch công bằng khi so nhiều lượt.

<details>
<summary>Mở sau khi ghi lại thứ tự đã chọn</summary>

A thực mất 30 phút, B mất 25 phút. Tính điểm cả hai lịch theo quy tắc nhận việc. Nếu cho bộ xếp thấy hai thời lượng từ đầu, phép so sánh có còn trả lời câu hỏi trên không?
</details>

Kiểm kết quả **sau khi làm tay** từ gốc kho với môi trường dự án.

~~~powershell
python -B -m research.shift_assignment example deadline
python -B -m research.shift_assignment example locked
python -B -m research.shift_assignment example spill
~~~

## 4. Truy từng đồng trong một ca thua · 25 điểm

Từ gốc kho, xuất bản ghi có sẵn vào một thư mục mới.

~~~powershell
python -B -m research.shift_assignment stored --seed 19727 --scenario absence --out runs/p07_baitap
python -B -m research.shift_assignment verify runs/p07_baitap/record.json
~~~

Viết mã chỉ đọc `record.csv`, không dùng hàm chấm đã có. Xác nhận mỗi mã xuất hiện đúng một lần trong mỗi lịch. Từ giá trị, thời điểm kết thúc và người phục vụ, tính lại từng khoản phí theo [mô tả trường](CONTRACT.md). Dùng đơn giá bài 2 sau khi đổi sang đồng. Với trễ, lấy phần nguyên xuống của 40% giá trị. So `candidate` với `reference` theo từng mã, tìm mọi hồ sơ có chênh lệch **ròng**. Giải thích kết quả bằng giờ dự kiến và thời gian thực còn lại. Có thể kết luận gì về khoảng cách tới cận danh nghĩa của hai lịch?

## 5. Bảo vệ trước hội đồng · 15 điểm

Xem [sổ 30 ca](development/observations.csv) ở kịch bản có người nghỉ. Nếu mỗi cuộc hẹn đã phục vụ nhưng bắt đầu trễ **trên** 30 phút phát sinh thêm một khoản bồi hoàn độc lập, đối chiếu [bảng cuộc hẹn](posthoc/appointments.csv) và tính mức nguyên đồng đầu tiên làm đảo dấu chênh lệch bình quân. Giữ nguyên lịch. Không tính khoản này cho hủy hẹn.

Viết khuyến nghị tối đa 100 từ. Nêu đối chứng chính, rủi ro với khách đã hẹn, một điều kiện cần kiểm chứng và ít nhất một lý do chưa nên dựa vào các số này để vận hành thật.

---

[Đáp án và thang điểm tự kiểm](ANSWERS.md) · [Trở lại nghiên cứu](README.md)
