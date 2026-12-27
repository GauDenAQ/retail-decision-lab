# P07 · Xếp lịch chuyên viên khi ca làm có giờ nghỉ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn phụ trách một ca 90 phút. Có hai chuyên viên cùng địa bàn và tám hồ sơ. Hãy quyết định ai làm hồ sơ nào, bắt đầu lúc nào và hồ sơ nào cần chờ. Mục tiêu là thu được tổng giá trị phục vụ cao nhất sau khi trừ phí đổi người.

**Bài này có thể giải bằng tay.** Dùng hai dòng thời gian trên giấy và chỉ nộp một tệp JSON. Không cần viết chương trình, cài thêm thư viện hay truy cập mạng.

## Làm bài tại gốc dự án

Các lệnh dùng Python 3.10. Trên Windows có thể thay `python` bằng `.\.venv\Scripts\python.exe`.

**1. Tạo đề và mẫu nộp trống**

~~~powershell
python -m training.labs.p07.cli new --seed 42 --out runs/class_p07
~~~

Mở `runs/class_p07/case.json` để đọc đề. Điền vào `runs/class_p07/submission.json`. Lúc mới tạo, cả hai danh sách đều trống. Nếu tạo đề khác, dùng thư mục mới và seed nguyên từ 0 đến 2147483647. Không sửa đề hoặc mã đề.

**2. Chấm và tự sửa**

~~~powershell
python -m training.labs.p07.cli grade --case runs/class_p07/case.json --submission runs/class_p07/submission.json
~~~

Đọc `feedback`, chỉnh tệp nộp rồi chấm lại. Điểm `score` nằm trong khoảng 0–100. Trường `passed` cho biết đạt hay trượt. Lệnh trả mã 0 nếu đạt, 1 nếu trượt hoặc tệp lỗi. Mẫu trống trượt vì chưa ghi hồ sơ nào.

**3. Sau khi đã thử, tạo đáp án để đối chiếu**

~~~powershell
python -m training.labs.p07.cli solve --case runs/class_p07/case.json --out runs/class_p07/answer.json
python -m training.labs.p07.cli grade --case runs/class_p07/case.json --submission runs/class_p07/answer.json
~~~

Lệnh tạo đề và tạo đáp án từ chối ghi đè. Đáp án chỉ chứa quyết định, có thể dùng như một bài nộp. Nhiều lịch khác nhau có thể cùng đạt tối đa. [Lời giải và chứng minh](answers/README.md) được tách để học viên làm trước.

## Đọc đề

Đồng hồ bắt đầu từ phút 0. Khoảng [a,b) cho phép bắt đầu ở a, kết thúc đúng b. Chuyên viên 0 có kỹ năng A và B, làm việc từ phút 0 đến 30 rồi từ phút 40 đến 90. Chuyên viên 1 chỉ có A, làm việc từ phút 0 đến 50 rồi từ phút 60 đến 90. Mỗi người có 80 phút làm việc. Xem `staff`, `skills` và `windows` trong đề.

| Trường trong jobs | Ý nghĩa |
|---|---|
| id | Mã hồ sơ, dùng đúng số nguyên hiển thị trong đề |
| skill | Kỹ năng cần có |
| release | Phút sớm nhất được bắt đầu |
| due | Phút muộn nhất được hoàn tất |
| minutes | Thời gian xử lý liên tục, tính bằng phút |
| value | Giá trị nếu hoàn tất, tính bằng nghìn đồng |
| previous | Mã chuyên viên cũ, hoặc null khi chưa có |
| switch | Phí đổi chuyên viên, tính bằng nghìn đồng |

Hồ sơ đưa vào hàng chờ có giá trị 0 và không mất phí. Hồ sơ giao cho người cũ hoặc chưa có người cũ được nguyên giá trị. Nếu có người cũ và giao cho người khác, trừ `switch` đúng một lần. Mã người 0 vẫn là một người cũ hợp lệ.

### Nộp lịch

Giữ nguyên `case_id` mà lệnh tạo đề đã điền. Tệp chỉ gồm ba trường.

- `case_id` là mã đề.
- `rows` là danh sách các dòng phân công, mỗi dòng có đúng ba số nguyên `id`, `staff`, `start`. Ví dụ `{"id": 3, "staff": 1, "start": 30}` giao hồ sơ 3 cho chuyên viên 1 từ phút 30. Không cần gửi giờ kết thúc, giá trị hay điểm.
- `queue` là danh sách mã hồ sơ chưa giao. Ví dụ `[0, 2]` nghĩa là hồ sơ 0 và 2 chờ. Hai ví dụ chỉ minh họa định dạng.

Mỗi mã phải xuất hiện đúng một lần trong toàn bài. Thứ tự các dòng không ảnh hưởng điểm. Dùng JSON UTF-8 tối đa 64 KiB mỗi tệp. Không ghi chú trong JSON, không dùng khóa trùng, số thập phân hoặc giá trị đúng/sai thay cho số nguyên. Bộ chấm chỉ đọc dữ liệu.

### Kiểm tra lịch trước khi nộp

1. Chuyên viên phải có đúng kỹ năng. Không tách một hồ sơ cho nhiều người.
2. Nếu bắt đầu ở phút $s$ và cần $p$ phút, phải có $s\ge r$ và $s+p\le d$, với $r$ là thời điểm sẵn sàng và $d$ là hạn. Mọi phút bắt đầu nguyên đều được phép.
3. Cả đoạn $[s,s+p)$ phải nằm gọn trong một khoảng làm việc. Cộng đủ phút của cả ca chưa chứng minh lịch hợp lệ.
4. Hai hồ sơ của cùng chuyên viên không được chồng thời gian. Được nhận việc kế tiếp ngay phút vừa hoàn tất.
5. Không bỏ sót hồ sơ. Việc không xếp được phải vào `queue`.

## Ví dụ tính tay riêng

Có hai việc X và Y đều sẵn sàng từ phút 0, cần 30 phút và cùng hạn phút 30. X cần A, giá trị 90, người cũ là 0, phí chuyển 15. Y cần B, giá trị 80, chưa có người cũ.

Nếu giao X cho chuyên viên 0, Y phải chờ vì chỉ người 0 có B. Giá trị là 90. Giao X cho người 1 và Y cho người 0, cả hai cùng bắt đầu lúc 0, được $90-15+80=155$. Đây là tối ưu vì muốn làm cả hai thì Y bắt buộc thuộc người 0. Lịch đầu được $\lfloor100\cdot90/155\rfloor=58$ điểm.

Nếu đổi X thành việc cần 20 phút và xếp cho người 0 từ phút 20 thì việc đi qua giờ nghỉ 30–40. Dù hạn được nới đến 60, lịch đó vẫn vi phạm.

## Tiêu chí chấm

Gọi $V$ là giá trị sau phí và $V^*$ là giá trị khả thi tốt nhất do bộ chấm tính trực tiếp từ đề. Mọi đề sinh ra đều có ít nhất một hồ sơ làm được với giá trị dương.

| Điều kiện | Điểm | Kết quả |
|---|---:|---|
| Tệp lỗi, sai đề, thiếu mã hoặc bất cứ vi phạm cứng nào | 0 | Trượt |
| Lịch hợp lệ, kể cả khi cho tất cả chờ | $\lfloor100V/V^*\rfloor$ | Đạt từ 80 điểm |
| Lịch hợp lệ đạt $V^*$ | 100 | Đạt |

Với lịch hợp lệ, xem thêm `gross` (giá trị trước phí), `fees` (phí), `net` (giá trị sau phí), `optimum` (giá trị tốt nhất), `assigned` (đã giao) và `waiting` (chờ). Mốc 80 là tiêu chí thực hành giả định. Không có điểm thưởng riêng cho số lượng hồ sơ.

## Câu hỏi bảo vệ và mở rộng

- Khi nào việc trả phí đổi người lại tăng tổng giá trị? Chỉ ra một cơ hội bị mất khi giao việc A cho người có cả A lẫn B.
- Vì sao hai lịch có tổng số phút như nhau vẫn có thể khác tính khả thi? Dựng ví dụ chỉ sai một phút.
- Nếu hai lịch đạt cùng giá trị, bạn sẽ thêm tiêu chí nào để giảm thời gian chờ? Điều gì thay đổi nếu ưu tiên số hồ sơ trước giá trị?
- Khi tăng từ 8 lên 80 rồi 800 hồ sơ, hãy đề xuất cách giảm số cặp người–việc cần xét, cách kiểm tra nghiệm nhanh và cách báo khoảng cách tới cận trên. So với một cách tham lam theo giá trị ròng mỗi phút trên cùng dữ liệu. Không dùng vét cạn ở quy mô lớn.

Bài này kế thừa [P07 gốc](../../../projects/P07/README.md) về kỹ năng, phí chuyển và quyền để chờ. Phiên bản thực hành giữ một địa bàn và dùng giá trị công khai trong đề. Hạn trở thành ràng buộc cứng, có thêm phút sẵn sàng, giờ nghỉ và lịch bắt đầu cụ thể. Cấu hình và dữ liệu đều tự tạo cho mục đích học tập.

Kiểm tra ngoại tuyến bằng thư viện chuẩn tại gốc dự án.

~~~powershell
python -m unittest training.labs.p07.test_lab_p07_schedule -v
~~~
