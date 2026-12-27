# P02 · Nên mở gói dịch vụ nào khi khách có thể bỏ gói đang trả phí?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Tại gốc kho, dùng Python 3.10 trở lên. Các lệnh chỉ cần thư viện chuẩn. Trong PowerShell, thay `python` bằng `.\.venv\Scripts\python.exe` nếu chưa kích hoạt môi trường.

~~~powershell
python -m training.labs.p02.cli new --seed 42 --out runs/class_p02
python -m training.labs.p02.cli grade --case runs/class_p02/case.json --submission runs/class_p02/submission.json
~~~

Lệnh đầu tạo đề và mẫu nộp. Lệnh thứ hai **trượt có chủ đích** khi hai quyết định còn là `null`. Giữ nguyên `case.json`, sửa hai giá trị trong `submission.json` rồi chấm lại. Đạt khi có ít nhất **80/100 riêng bài P02** và không vi phạm điều kiện loại.

## Kiến thức cần biết

Bạn phụ trách biểu phí cho 12 nhóm khách giả lập. Trước kỳ dự báo, chọn mở hai hoặc ba gói, hoặc giữ nguyên toàn bộ chính sách. Khách tự chọn một phương án cho cả 12 tháng. Không được chọn thay khách hay đổi biểu giữa kỳ.

Bài này rút gọn [P02 gốc](../../../projects/P02/README.md) để có thể tính tay. Sở thích và hai kịch bản được cho trước. Một nhóm gồm những khách giống nhau hoàn toàn. Mô hình chọn phương án có ích lợi cao nhất thay cho xác suất lựa chọn của bài gốc. Dữ liệu luyện tập độc lập với thử nghiệm xác nhận của dự án.

### Đơn vị và điều kiện miễn phí

Các trường `_k` trong đề đo bằng **nghìn đồng**. Các trường tiền `_d` trong kết quả đo bằng **đồng**. Các trường `_pct` đo theo phần trăm. Ký hiệu A, B, C vừa dùng cho bậc gói vừa có thể là mã nhóm. Gói luôn có chữ số đi kèm, ví dụ A1.

`balance_30d_k` gồm ba số dư bình quân của ba quãng 30 ngày liên tiếp **đã kết thúc trước ngày chốt**. Mỗi ngày có cùng trọng số. Chốt quyền miễn cho cả kỳ, không dùng số dư tương lai. Mỗi tháng thu `fee_k`, trừ khi tổng ba số bình quân **lớn hơn hoặc bằng** ba lần `threshold_k`. Không làm tròn bình quân trước khi so.

**Tính tay.** Nhóm A có ba bình quân 10.000, 15.000 và 5.000 nghìn đồng. Bình quân 90 ngày là 10.000, đúng ngưỡng A1 nên thu 0. Nhóm B có ba số 9.999, 10.000 và 10.000. Tổng 29.999 nhỏ hơn 30.000, vẫn phải trả 18 nghìn đồng cho A1 nếu chọn. Chỉ xét tháng cuối sẽ sai cả hai trường hợp.

### Từ biểu phí đến lựa chọn của khách

Mỗi nhóm có `count` người. So sánh ích lợi theo thứ tự sau và giữ phương án đứng trước nếu hòa.

| Lựa chọn | Ích lợi để so sánh |
|---|---|
| OLD, gói cũ | `old_net_k`. Bỏ qua khi là `null` |
| SINGLE, dịch vụ lẻ | `single_net_k` |
| OUT, không tham gia | 0 |
| Bậc A, B rồi C nếu chào bán | `value_k[i] − phí thực thu × (weight_pct + weight_add) / 100` |

Hai ích lợi cũ đã phản ánh cảm nhận về phí. Không trừ thêm phí vào chúng. Chỉ nhóm có `eligible = true` được mời và có thể chọn gói mới. Chỉ số `i` là 0, 1, 2 cho A, B, C. Hệ số nhạy phí ảnh hưởng **lựa chọn**, không nhân vào tiền thu thật.

**Tự thử với biểu A1+B1.** Ở kịch bản cơ sở, nhóm A chọn giữa các mức 29, 11, 0, 35 và 14. Khách chuyển từ OLD sang A1. Gói cũ thu 30 và tốn 6 mỗi tháng nên đóng góp 24. Gói mới được miễn, thêm 14 từ sử dụng dịch vụ, tốn 4 vận hành và 8 × 40% = 3,2 cho quyền lợi. Đóng góp mới chỉ còn 6,8. Sau 12 tháng và 3 nghìn đồng tiếp cận một lần, chênh lệch của một người là (6,8 − 24) × 12 − 3 = **−209,4 nghìn đồng**, chưa tính chi phí cố định chung. Một lượt chuyển gói có thể làm mất tiền.

## Đề bài giao cho kỹ sư

### Chọn hai biểu trước khi biết kịch bản xảy ra

Mỗi giá trị nộp là `KEEP` hoặc một chuỗi mã ghép bằng dấu cộng, chẳng hạn `A1+B1` hoặc `A2+B2+C3`. Mở mới phải có đúng một gói A, đúng một gói B, có thể thêm đúng một gói C. Cả phí niêm yết và ngưỡng miễn đều **tăng nghiêm ngặt** theo bậc. Không đổi thứ tự, không có dấu cách. Mọi nhóm nhìn thấy cùng biểu nếu đủ điều kiện.

| Trường nộp | Việc cần tối đa hóa | Điểm tối đa |
|---|---|---:|
| `base` | Giá trị tăng thêm ở kịch bản cơ sở | 40 |
| `robust` | Giá trị thấp hơn giữa hai kịch bản của **cùng một biểu** | 60 |

Hai quyết định là hai phương án để hội đồng so sánh. Không cộng lợi ích của chúng. Trong cả hai mục tiêu, từng biểu đều phải vừa quỹ ở cả hai kịch bản. `KEEP` luôn có giá trị **tăng thêm** 0 dù danh mục cũ đang sinh tiền.

### Tính sổ tiền của một biểu

1. Trước khi mở, tính phương án thắng trong OLD, SINGLE và OUT. Mỗi dòng `outside` cho cặp **phí thực thu, chi phí vận hành tháng**. Lãi đóng góp cũ là hiệu hai số này.
2. Sau khi mở, tính lại lựa chọn theo bảng ích lợi. Một người còn dùng phương án cũ không làm thay đổi lãi hàng tháng. Với người chuyển sang gói mới, lấy phí thực thu cộng `usage_k[i] × usage_pct / 100`, trừ `service_k` và trừ `reward_k × min(100, redeem_pct + redemption_add) / 100`. Đây là đóng góp **mỗi tháng** của gói mới. `usage_k` là phần thu do sử dụng dịch vụ ngoài phí, chưa gồm khoản vận hành hay quyền lợi kể trên.
3. Lấy đóng góp mới trừ đóng góp cũ, nhân số người và 12 tháng rồi cộng các nhóm. Trừ `fixed_k × 12` cho mỗi gói được mở, kể cả gói không ai chọn. Trừ `contact_k` **một lần mỗi người đủ điều kiện** nếu có mở gói, kể cả người không đổi. Không nhân theo số gói.
4. Kiểm quỹ từng kịch bản bằng tổng chi phí quyền lợi dự kiến, vận hành cố định và tiếp cận, quy về đồng. Không vượt `budget_d`. Đây là trần chi dự kiến trong mô hình. **Không trừ quỹ thêm lần nữa**. Khoản vận hành biến đổi `service_k` đã trừ khi tính đóng góp nhưng nằm ngoài trần này.
5. Lặp riêng cho `base` và `stress`. `weight_add` và `redemption_add` là số điểm phần trăm cộng vào mức của nhóm. Nhân 100 trước khi so ích lợi. Đổi tiền sang đồng trước khi tính phần trăm để giữ kết quả nguyên. Không làm tròn trung gian.

### Lập trình và nộp

Viết hàm `choose(case)` trả về hai chuỗi theo thứ tự cơ sở rồi thận trọng. [Mã khởi đầu](starter.py) trả về `KEEP` cho cả hai mục tiêu. Có thể sao chép tệp đó thành `my_attempt.py` cạnh bản gốc rồi thay `starter` bằng `my_attempt` trong lệnh sau.

~~~powershell
python -m training.labs.p02.starter --case runs/class_p02/case.json --out runs/class_p02/my.json
python -m training.labs.p02.cli grade --case runs/class_p02/case.json --submission runs/class_p02/my.json
~~~

Các lệnh tạo tệp từ chối ghi đè. Chọn tên mới sau mỗi lần thử. Mẫu nộp chỉ có bốn trường gồm `case_id`, `disclaimer`, `base`, `robust`. Giữ nguyên hai trường đầu. Bộ chấm chỉ đọc JSON, không thực thi chương trình của bạn. Đầu vào UTF-8 tối đa 64 KiB, không có khóa trùng hoặc số thực. Chọn hạt nguyên từ 0 đến 2.147.483.647 khi tạo đề mới.

### Tiêu chí chấm

- Mỗi phần có trọng số W, giá trị đạt V, mức tốt nhất M trong các biểu khả thi. Nếu M dương, điểm phần đó là phần nguyên của `W × max(0,V) / M`. Khi M bằng 0, chỉ nhận đủ điểm nếu V bằng 0. Hai điểm phần được cộng sau khi lấy phần nguyên riêng.
- Nếu sửa đề, dùng sai mã đề, gửi thừa trường, nộp gói không hợp lệ hoặc vượt quỹ ở **bất cứ kịch bản nào** thì cả bài nhận 0. Không có điểm bù giữa các bài khác nhau.
- Xem `score`, `passed` và `feedback`. Mã thoát 0 nếu đạt, 1 nếu chưa đạt hoặc gặp lỗi. Trong `metrics`, mở `base.ledgers.stress` để xem biểu cơ sở khi điều kiện xấu đi. `robust.ledgers.base` cho biết cái giá phải trả khi chọn phương án thận trọng.
- `lost_old_fees_d` nằm trong `lost_fees_d`. `waived_face_d` là phần phí niêm yết được miễn, không có trong `fees_d` thực thu. Hai trường phụ này chỉ dùng để giải thích. Trừ lại bất kỳ khoản nào sẽ làm sai kết quả.

## Bài giải tham khảo

Sau khi thử, mở [lời giải, phản ví dụ và chứng minh](answers/README.md). Có thể đối chiếu với [mã tham khảo](answers/solution.py), [bộ chấm](grading.py) và [kiểm tra từng tháng](test_p02_lab.py).

~~~powershell
python -m training.labs.p02.cli solve --case runs/class_p02/case.json --out runs/class_p02/answer.json
python -m training.labs.p02.cli grade --case runs/class_p02/case.json --submission runs/class_p02/answer.json
python -B -S -m unittest training.labs.p02.test_p02_lab
~~~

## Thí nghiệm tự làm

Làm trên bản sao trong bộ nhớ, không sửa đề để nộp.

| Bài | Câu hỏi và tiêu chí tự kiểm |
|---|---|
| Tìm lỗi | Nếu xét riêng gói A và B rồi cộng kết quả thì khách nào bị tính hai lần? So A1+B1 với A2+B1. Phải giải thích được vì sao chỉ sửa phí tiếp cận vẫn chưa đủ. |
| Đổi nghiệp vụ | Nâng quỹ lên 90 triệu đồng, sau đó quay về đề gốc và thử giảm một nửa mọi ngưỡng miễn. Với từng thay đổi, ghi biểu được chọn, số biểu còn hợp lệ và mức thấp nhất. |
| Mở rộng | Nhân đồng thời quy mô các nhóm, chi phí cố định và quỹ với 1.000. Dùng trọng số nhóm để giữ nguyên số dòng. Cần giữ lựa chọn tối ưu và tăng đúng 1.000 lần giá trị. Không suy ra hiệu năng với từng khách khác nhau. |
| Bảo vệ | Khi nào nên giữ nguyên thay vì mở? Nêu nhóm đang trả phí có thể làm mất lãi, một kiểm tra đầu vào và điều kiện dừng thử nghiệm. |

Đối chiếu bằng `python -B -S -m training.labs.p02.answers.experiments` và `python -B -S -m training.labs.p02.answers.crosscheck`.

## Thực tế triển khai

Mô hình giả định hành vi và số dư đã biết, phí cố định và không rời gói giữa năm. Hai kịch bản không đo được quan hệ nhân quả hay bảo đảm trước mọi biến động. Muốn thử nghiệm cần kiểm nguồn số dư theo ngày, xác định nhóm đủ điều kiện, đối soát phí thực thu và chi phí quyền lợi. Tách nhóm đối chứng giữ chính sách hiện hành. Theo dõi lãi tăng thêm, chi phí, số khiếu nại và tỷ lệ khách cũ chuyển gói theo từng nhóm. Người phụ trách sản phẩm và kiểm soát rủi ro duyệt trước. Khi sai biểu phí, vượt trần hoặc làm giảm lãi ngoài mức cho phép đã duyệt, dừng mời mới, xử lý quyền lợi đã cam kết và quay lại chính sách cũ cho lượt tiếp theo.
