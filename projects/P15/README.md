# Khi nào cảnh báo trước một tuần có ích hơn ngưỡng số dư cố định?

```powershell
python extended.py run P15 --profile small --seed 42
python -m pytest projects/P15 -q
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Sắp riêng từng ngày làm đổi quyết định thế nào?](../../training/defense/questions.md#p15)**

## Kiến thức cần biết

Nhóm vận hành dịch vụ cảnh báo chốt quy tắc vào cuối ngày 0. Với mỗi tài khoản có thể ghi một cảnh báo giả định lúc chốt hoặc không ghi gì. Chỉ xét tài khoản đã đồng ý và nhận dưới hai thông báo gần đây. Mục tiêu là điểm cảnh báo tăng thêm trong bảy ngày so với im lặng. So với quy tắc dựa trên số dư hiện tại và dự báo chỉ dùng lịch thu chi. Không gửi tin, thay đổi số dư hoặc dịch chuyển tiền.

Một tài khoản còn 500 nghìn. Nếu số dư xuống 0 ngày 1, xuống −1 ngày 4 rồi lên 99 ngày 5, tài khoản bị thiếu lần đầu sau bốn ngày. Kiểm tra số dư cuối tuần sẽ bỏ qua biến cố. Chạm 0 chưa phải thiếu. Cảnh báo từ ngày 0 cho người dùng bốn ngày chuẩn bị.

Xét số dư tối thiểu trong tuần. Với năm đường có cực tiểu −40, −5, 0, 100, 120 nghìn, phân vị thực nghiệm 30% là giá trị thứ hai và kích hoạt cảnh báo. Phân vị 50% là giá trị thứ ba, bằng 0, nên không báo. Ngưỡng càng thấp càng dễ cảnh báo, đổi lại có thể làm phiền nhiều người.

## Đề bài giao cho kỹ sư

Đầu vào `accounts` dùng mã `id` liên tiếp từ 0. Đơn vị là nghìn đồng nguyên. Mỗi tài khoản là một chuỗi ngân sách chi tiêu theo tuần. Tuần $w=0,\ldots,12$ có ngày chốt $t_w=7(w-12)$. Số dư mở đầu từng tuần đã có sẵn, độc lập với số dư đóng của tuần trước. Mô hình không mô phỏng việc nạp tiền giữa hai tuần.

| Trường | Ý nghĩa |
|---|---|
| `balance[w]` | Số dư tại chốt, không âm |
| `plan[w][d]` | Dòng tiền đã lên lịch cho bảy ngày kế tiếp, thu dương và chi âm |
| `known[j]` | Ngày biết kết quả trọn tuần lịch sử $j<12$, sớm nhất là $t_j+7$ |
| `residual[j][d]` | Chênh giữa dòng thực và lịch. Để trống tuần chưa biết đến ngày 0 |
| `consent, recent` | Quyền nhận cảnh báo và số thông báo gần đây. Giả định điều kiện này không đổi trong giai đoạn so sánh |
| `scale` | Quy mô chi theo ngày dùng để sinh nhiễu. Bộ chọn ngưỡng không dùng trường này |

Chỉ dùng sai số các tuần $j<w$ đã biết tại $t_w$. Với từng tuần đủ điều kiện, cộng đường sai số bảy ngày của tuần đó vào kế hoạch của tuần cần dự báo. Giữ đúng thứ tự từng ngày. Cực tiểu theo từng đường là

$$M_{wj}=\min_{1\le k\le 7}\left[b_w+\sum_{d=1}^k (P_{wd}+e_{jd})\right].$$

Nếu chưa có sai số nào đã biết, dùng một đường có sai số bằng 0. Gọi $m$ là số đường. Cảnh báo nếu phần tử thứ $\lceil qm/100\rceil$ khi sắp tăng là số âm. Chọn một ngưỡng chung $q$ trong 10, 20, 30, 40, 50, 70, 90 phần trăm. Thêm lựa chọn tắt hoàn toàn, ký hiệu 0.

Dùng tuần 0–7 làm lịch sử khởi đầu. Chọn ngưỡng bằng cách phát lại tuần 8–11 với thông tin tại từng ngày chốt và chỉ chấm tuần đã báo cáo đến ngày 0. Mỗi cảnh báo đúng tránh phạt 5 điểm bỏ sót, báo nhầm mất 2 điểm và mọi cảnh báo đều mất 0,2 điểm phiền nhiễu. Tối đa hóa $5TP-2FP-0{,}2(TP+FP)$. Khi hòa, ưu tiên ít cảnh báo rồi ngưỡng số nhỏ hơn. Không có tuần đủ thông tin thì tắt. Tuần 12 chỉ dùng chấm sau khi đã khóa quy tắc.

Nộp `policy`, `q`, `rows` gồm cặp `id, day` với ngày 0, `validation`, `objective` tổng điểm hiệu chỉnh, trạng thái, khoảng cách và cận nếu có. Lựa chọn tắt luôn khả thi. Từ chối đầu vào trùng mã, ngày biết trước ngày kết thúc tuần, số dư mở âm hoặc dữ liệu tương lai. Đánh giá tuần mới theo điểm, số lần báo sai, bỏ sót trong và ngoài diện cho phép, số ngày báo trước trung bình ở những cảnh báo đúng và số cảnh báo trên 100 tài khoản đủ điều kiện.


## Bài giải tham khảo

[Mô phỏng bằng hai luồng ngẫu nhiên riêng](simulation.py) · [Chọn phân vị](model.py) · [Tính lại bằng sắp xếp](audit.py) · [Kiểm thử](test_p15.py)

Giả định chi theo ngày bằng chi tháng chia 28, tối thiểu 10 nghìn. Lịch có biến thiên theo thứ, kỳ nhận thu nhập và một khoản chi định kỳ. Sai số có phần ngẫu nhiên gần chuẩn và khoản bất thường âm. Tuần cuối dùng luồng ẩn độc lập. Tham số `shock_pct` chỉ thay đổi sai số tương lai. Mọi chính sách gặp cùng đường mô phỏng. Không giả định người nhận thay đổi hành vi sau cảnh báo.

- `baseline` báo khi số dư tại chốt không quá 500 nghìn. `planned` báo khi chỉ riêng lịch đã đưa số dư xuống âm. Cả hai đều tuân thủ cùng quyền liên hệ.
- `solve` đếm số đường $h$ chạm âm ít nhất một lần. Với $q>0$, phân vị đã nêu âm đúng khi $100h\ge qm$. Cách này không cần sắp. Lưu số đường và số lần chạm âm rồi thử toàn bộ ngưỡng. Tính bằng phần mười điểm nguyên. Chứng nhận tối ưu chỉ cho lưới và các tuần hiệu chỉnh.
- Trình kiểm đọc bản ghi đã lưu và sắp trực tiếp các cực tiểu để tính lại từng ngưỡng. Với $n$ người, $W$ tuần lịch sử, $V$ tuần cần dự báo, $D=7$ ngày, $G$ ngưỡng, chi phí bộ chọn là $O(nV(WD+G))$ thời gian, $O(n(WD+V))$ bộ nhớ với $V\le W$. Cỡ thử lần lượt 3, 24, 120, 600 và 2.400 tài khoản.
- Có nguy cơ nhìn trước khi lấy mọi tuần đã kết thúc nhưng chưa có nhãn. Ca ngày −27 kiểm chứng sai số biết muộn một ngày không ảnh hưởng quyết định tại −28. Một ca khác kiểm thời điểm thiếu giữa tuần khi cuối tuần đã hồi phục.

### Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Hạt 42, cỡ chuẩn 600 tài khoản, có 404 tài khoản đủ điều kiện. Tuần kiểm tra có 86 ca thiếu, trong đó 27 ca nằm ngoài diện được phép cảnh báo.

| Quy tắc | Số báo | Đúng | Nhầm | Bỏ sót | Sớm trung bình (ngày) | Điểm tuần |
|---|---:|---:|---:|---:|---:|---:|
| Số dư cố định | 17 | 2 | 15 | 84 | 5,50 | −23,4 |
| Lịch đã biết | 32 | 23 | 9 | 63 | 5,48 | 90,6 |
| Phân vị 30% | 76 | 40 | 36 | 46 | 5,83 | 112,8 |

Phân vị phát hiện thêm 17 ca so với lịch nhưng gây thêm 27 báo nhầm. Phí phiền nhiễu lên 15,2 điểm. Xác suất thực nghiệm $h/m$ có sai số Brier 0,080 so với 0,125 của dự báo bằng tỷ lệ thiếu lịch sử. Tuy nhiên độ lệch hiệu chỉnh có trọng số theo năm khoảng xác suất là 0,024, kém hơn mốc 0,016. Hai số này đánh giá cùng nguồn dự báo của các quy tắc trên tài khoản đủ điều kiện.

Với năm hạt 42–46, chênh so với lịch lần lượt +22,2, +7,6, −1,2, +33,0 và +26,2 điểm. Trung bình +17,56, độ lệch chuẩn mẫu 14,02. Đây là kiểm tra trong quá trình phát triển. Hạt 44 cho thấy tận dụng sai số cũ không phải lúc nào cũng có ích.


Giữ nguyên tài khoản và hạt 42. Khi `shock_pct=-100`, chi thực giảm mạnh và 75 trên 76 lần báo trở thành báo nhầm. Phân vị còn −160,2 điểm, thấp hơn ngưỡng cố định −37,4. Nếu tăng riêng phạt báo nhầm lên 8 điểm, phân vị chuyển sang 70% và chỉ đạt 20,8 điểm so với 36,6 của lịch. Khi `shock_pct=70`, phân vị cho 364,8 điểm nhưng vẫn bỏ sót 234 ca. Điểm là lợi ích so với không báo, không đại diện cho số thiếu hụt đã ngăn được.

Cùng cỡ chuẩn hạt 42, lần giải đầu sau hai đối chứng mất 15,75 ms. Trung vị bảy lượt xen kẽ trong một tiến trình, một luồng, là 72,56 ms khi tính lại đường đi từng ngưỡng bằng `_fit(data, {}, "quantile", cache=False)` và 16,59 ms khi dùng lại ma trận. Kết quả toàn bộ ngưỡng và danh sách trùng nhau. Đo riêng bước quyết định, chưa tính nhập dữ liệu hay chấm.

## Thí nghiệm tự làm

Thay chi phí phiền nhiễu cố định bằng phí tăng nếu hai tuần liền đều cảnh báo. Khi đó cần giữ lịch cảnh báo giả định từ tuần trước theo từng chính sách. Chạy `python -m pytest projects/P15 -q`. 30 điểm cho mô hình phí, 30 điểm cho phép kiểm theo ngày, 20 điểm cho phản ví dụ khi tăng phí và 20 điểm cho thử nghiệm ngoài mẫu. Dùng nhãn chưa đến hạn hay phát cảnh báo thật đều không đạt.

## Thực tế triển khai

Đây là giả định nghiệp vụ mức D. Cần xác nhận phạm vi tài khoản, chu kỳ lương, hiệu lực lịch trả, dữ liệu giao dịch có thể bị sửa và sự đồng ý phù hợp. Đo độ chính xác theo nhóm, khiếu nại, khả năng tắt và tần suất thực tế. Thử ngoại tuyến trước. Khi nhãn trễ hoặc sai số tăng vượt giới hạn đã duyệt, tạm dừng gợi ý và quay về cảnh báo do khách đặt. Mọi thay đổi tài khoản nằm ngoài phạm vi nghiên cứu.
