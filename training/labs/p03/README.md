# P03 · Nên trả thêm lãi cho nhóm nào khi tiền gửi đáo hạn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn có một quỹ ưu đãi hữu hạn và trần nhận vốn theo kỳ hạn. Hãy chọn gói cho sáu nhóm A–F để **tối đa hóa giá trị vốn tăng thêm sau chi phí**. Mỗi nhóm phải được ghi nhận đúng một lần. Có thể giữ nguyên chính sách cho bất kỳ nhóm nào.

Đây là phiên bản tự học của [P03 gốc](../../../projects/P03/README.md). Bạn chỉ nộp quyết định JSON. Bộ chấm tự tính lại dòng tiền và điểm tối ưu, chạy ngoại tuyến bằng thư viện chuẩn Python 3.10. Không cần tài khoản hay dữ liệu bên ngoài.

## Tạo đề và thử lần đầu

Từ gốc kho, dùng Python 3.10. Trên Windows có thể thay `python` bằng `.\.venv\Scripts\python.exe`.

~~~powershell
python -m training.labs.p03.cli new --seed 42 --out runs/class_p03
python -m training.labs.p03.cli grade --case runs/class_p03/case.json --submission runs/class_p03/submission.json
~~~

Lệnh `new` tạo đúng hai tệp. `case.json` chứa đề. `submission.json` là mẫu chưa điền với sáu giá trị `null`. Lệnh `grade` ngay sau khi tạo đề phải báo chưa đạt, mã thoát 1. Đây là cách kiểm tra rằng bạn chưa vô tình nộp sẵn lời giải.

1. Đọc `terms` và `groups` trong đề. Tính riêng phần tăng thêm, chi phí kỳ vọng và số tiền phải giữ quỹ cho từng gói.
2. Chỉ sửa giá trị `choice` trong mẫu. Thay từng `null` bằng `"KEEP"` hoặc một `code` thuộc `offers` của đúng nhóm. Ví dụ một dòng hợp lệ là `{"group": "A", "choice": "3M+10"}`. Gói này có kỳ hạn ba tháng và cộng 10 điểm cơ bản mỗi năm. Không tự điền số tiền, điểm hay mã chương trình.
3. Giữ nguyên `case_id` và `disclaimer`. Không thêm trường. Nộp đủ sáu nhóm, thứ tự các dòng tùy ý. Chạy lại lệnh `grade` sau mỗi lần thử.
4. Muốn thử đề khác, chọn seed nguyên từ 0 đến 2.147.483.647 và thư mục mới. Lệnh tạo đề và lệnh sinh lời giải từ chối ghi đè. Nếu đã sửa nhầm đề, tạo lại trong thư mục mới với cùng seed.

Mỗi cờ chỉ được dùng một lần. Ví dụ, `--submission bài.json` và `--submission=bài.json` là hai cách viết của cùng một cờ. Nếu lặp cờ, kể cả khi hai giá trị giống nhau, lệnh trả mã 1 trước khi đọc đề, mở lời giải hoặc ghi tệp.

Tệp phải là JSON UTF-8, tối đa 64 KiB mỗi tệp. Bộ đọc chấp nhận dấu BOM đầu tệp, từ chối khóa lặp, số thực, NaN và dữ liệu không đọc được. Bộ chấm dựng lại toàn bộ đề từ seed và phiên bản trước khi đối chiếu nội dung. Việc tự thay ngân sách rồi tính lại `case_id` vẫn bị phát hiện. Đây là công cụ tự học. Nếu thay cả đề và bài nộp bằng một cặp hợp lệ khác, cần đối chiếu seed hoặc mã đề do người giao bài giữ riêng.

## Dữ liệu và đơn vị

Tất cả nhóm đều giả định đủ điều kiện. Trong một nhóm, các khoản cùng ngày đáo hạn, cùng xác suất và nhận cùng một gói. Các trường tiền có hậu tố `_k` dùng **nghìn đồng**. Ví dụ 100.000 đơn vị là 100 triệu đồng giả lập.

| Trường trong `case.json` | Ý nghĩa |
|---|---|
| `budget_k` | Hạn mức tiền lãi cộng thêm phải dự phòng cho cả chương trình. |
| `basis` | Mẫu số ngày trong năm, cố định bằng 365. |
| `terms[].months`, `cap_k` | Kỳ hạn theo tháng và trần tổng số tiền gốc cam kết ở kỳ hạn đó. |
| `replacement_bp`, `base_bp` | Giá vốn thay thế và lãi suất gốc của tiền gửi, tính bằng điểm cơ bản mỗi năm. |
| `groups[].group`, `start` | Mã nhóm và ngày bắt đầu kỳ tái tục giả lập, dạng năm-tháng-ngày. |
| `principal_k`, `other_k` | Tổng gốc đáo hạn và số dư tối đa có thể chuyển từ tài khoản khác trong cùng hệ thống. |
| `p0_pct`, `internal_pct` | Xác suất tái tục tự nhiên và tỷ lệ phần tăng dương có nguồn từ chuyển nội bộ. |
| `offers[].code`, `months`, `bonus_bp`, `p1_pct` | Mã gói, số tháng, lãi cộng thêm theo năm và xác suất tái tục khi dùng gói. Tra biên vốn và trần theo `months`. |

Các trường `_pct` chia cho 100 để đổi thành tỷ lệ. Một điểm cơ bản (bp) bằng 0,01 điểm phần trăm, nên 10 bp/năm tương ứng 0,001/năm. Các gói có kỳ hạn 3, 6 hoặc 12 tháng với hai mức cộng 10 hoặc 25 bp/năm. Đây là giả định bài tập.

## Cách tính cho một gói

Gọi $A$ là gốc, $C$ là số dư có thể chuyển nội bộ, $p_0,p_1$ là hai xác suất, $q$ là tỷ lệ chuyển nội bộ, $b$ là mức cộng theo bp và $s$ là `replacement_bp` trừ `base_bp`. Đây là biên lợi ích của một đơn vị vốn ròng mới trước khi trả ưu đãi.

Cộng đúng số tháng vào `start`. Nếu tháng đích không có ngày tương ứng thì lấy ngày cuối tháng đó. Gọi $D$ là hiệu hai ngày theo lịch, không cộng thêm một ngày. Dùng lãi đơn ACT/365 cố định kể cả khi đi qua 29/02. Đặt $f=D/(10\,000\cdot365)$.

$$
\Delta=A(p_1-p_0),\quad I=\min(C,q\max(\Delta,0)),\quad N=\Delta-I.
$$

$\Delta$ là tiền tăng thêm ở sản phẩm, $I$ là tiền đổi chỗ nội bộ, $N$ là vốn ròng mới. Tiền chuyển từ một tài khoản khác trong cùng hệ thống không làm tăng tổng nguồn vốn.

$$
R=A b f,\qquad E=p_1 R,\qquad G=N s f,\qquad V=G-E.
$$

- $R$ là quỹ phải cam kết nếu toàn bộ gốc nhận ưu đãi.
- $E$ là chi phí kỳ vọng trên **toàn bộ tiền tái tục khi có gói**, bao gồm cả phần vốn đã tự tái tục.
- $G$ là lợi ích giá vốn theo số ngày thực. Lãi gốc đã nằm trong biên $s$.
- $V$ là giá trị ròng của gói. Chỉ trừ chi phí kỳ vọng một lần. Khoản $R$ dùng kiểm hạn mức, không phải một chi phí bổ sung.

Chọn `KEEP` cho giá trị, quỹ và phần sử dụng trần bằng 0 theo quy ước đo **phần thay đổi chính sách**. Một nhóm chắc chắn tự tái tục có $p_0=p_1=1$. Nếu vẫn trả thêm lãi cho nhóm này thì $V=-R$.

### Ví dụ tính tay

Nhóm A có $A=100\,000$, $C=5\,000$, $p_0=50\%$, $q=20\%$. Với gói `3M+10`, $p_1=65\%$ và $s=600-400=200$ bp. Từ 31/01/2024 đến 30/04/2024 có 90 ngày.

- Sản phẩm giữ thêm 15.000. Chuyển nội bộ 3.000. Vốn ròng mới 12.000.
- Quỹ cam kết $100\,000\times10\times90/(10\,000\times365)\approx24{,}657534$.
- Chi phí kỳ vọng $0{,}65R\approx16{,}027397$. Lợi ích vốn $12\,000\times200\times90/(10\,000\times365)\approx59{,}178082$.
- Giá trị ròng xấp xỉ 43,150685 nghìn đồng. Nếu chỉ tính lãi ưu đãi trên 15.000 tăng thêm thì sẽ bỏ sót phần chi cho người vốn đã ở lại.

## Ràng buộc và thang điểm

Gọi $S$ là tập nhóm có ưu đãi. Tổng $R$ trên $S$ không vượt `budget_k`. Với mỗi kỳ hạn, cộng **toàn bộ gốc** các nhóm đã chọn kỳ đó và so với `cap_k` tương ứng. Không nhân gốc với xác suất. Chạm đúng trần vẫn hợp lệ. Không làm tròn trước khi so giới hạn.

Gọi $V_{\rm nộp}$ là tổng giá trị của phương án và $V^*$ là giá trị lớn nhất khả thi. Bộ chấm tính lại bằng số hữu tỉ và duyệt tổ hợp, không đọc đáp án có sẵn.

| Điều kiện | Điểm và kết quả |
|---|---|
| Hồ sơ lỗi, sai đề, thiếu hoặc lặp nhóm, mã gói không hợp lệ, vượt bất kỳ hạn mức nào | 0 điểm, trượt |
| Hợp lệ và $V^*>0$ | $\max(0,\lfloor100V_{\rm nộp}/V^*\rfloor)$ điểm, tối đa 100 |
| Hợp lệ và $V^*=0$ | 100 điểm nếu giá trị bằng 0, ngược lại 0 |
| Không vi phạm cứng và đạt ít nhất 80 điểm | Đạt, mã thoát 0. Mọi trường hợp trượt trả mã 1. |

Mọi đề sinh theo phiên bản này có ít nhất một gói dương khả thi. Chọn toàn `KEEP` hợp lệ nhưng chỉ đạt 0 điểm. Điểm chỉ dựa vào kết quả quyết định, không chấm mã nguồn hay văn phong.

Kết quả `grade` là JSON UTF-8 gồm `score`, `passed`, danh sách giải thích `feedback` và `disclaimer`. Nếu đủ dữ liệu tính tiền, `metrics` có `product_k`, `internal_k`, `net_k`, `reserve_k`, `bonus_cost_k`, `funding_k`, `value_k` lần lượt là tổng $\Delta,I,N,R,E,G,V$. `used_k` ghi gốc theo kỳ hạn, `optimum_k` là giá trị tốt nhất. Các số hiển thị làm tròn đến sáu chữ số thập phân. Bộ chấm dùng giá trị chính xác, nên không suy ngược điểm từ số đã làm tròn.

## Tự kiểm và câu hỏi bảo vệ

- Vì sao một gói kỳ vọng chỉ chi 320 vẫn có thể vượt quỹ 364? Hãy tìm trên đề 42 và xác định số phải dự phòng.
- Nếu chuyển nội bộ chiếm toàn bộ phần tăng và số dư khác đủ lớn, gói còn tạo bao nhiêu lợi ích vốn?
- Vì sao ưu tiên gói có $V/R$ cao nhất có thể làm mất nghiệm tốt hơn khi nhiều nhóm cùng tranh một trần kỳ hạn?
- Nếu tăng từ 6 lên 60 nhóm thì có còn duyệt được $7^{60}$ tổ hợp? Hãy xây biến nhị phân cho từng cặp nhóm và gói, nêu ràng buộc, đề xuất cận trên, mô tả cách báo khoảng cách tối ưu khi hết thời gian. Kiểm lại trên bài nhỏ trước khi tăng quy mô.

Chạy `python -m unittest training.labs.p03.test_p03_lab` để kiểm công cụ bằng thư viện chuẩn. Trong môi trường dự án cũng có thể chạy `python -m pytest training/labs/p03 -q`.

## Sau khi đã thử

~~~powershell
python -m training.labs.p03.cli solve --case runs/class_p03/case.json --out runs/class_p03/answer.json
python -m training.labs.p03.cli grade --case runs/class_p03/case.json --submission runs/class_p03/answer.json
~~~

Xem [lời giải và chứng minh](answers/README.md) sau khi tự nộp. Lệnh `solve` chỉ tạo tệp mới, không thay `submission.json`.

Bài học kế thừa [công thức P03](../../../projects/P03/funding.py) và [cấu trúc ràng buộc](../../../projects/P03/model.py). Phiên bản này cung cấp sẵn xác suất theo nhóm để tập trung vào lập ngân sách và tính dòng tiền. Bài gốc mô hình hóa phản ứng và kiểm trên kịch bản ẩn. Điểm 100 ở đây chỉ cho biết tối ưu theo giả định đã cho. Không suy ra tác động thực, mức lãi suất được phép hoặc khuyến nghị cho cá nhân.
