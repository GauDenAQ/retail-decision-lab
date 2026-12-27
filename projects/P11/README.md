# Chọn gói thanh toán và thời hạn hỗ trợ nào cho từng hộ kinh doanh?

```powershell
.\.venv\Scripts\python.exe lab.py run P11 --profile small --seed 42
.\.venv\Scripts\python.exe lab.py run P11 --profile small --seed 42 --set internal_scale=2
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Giá phụ của quỹ có đo được lợi ích khi cấp thêm tiền?](../../training/defense/questions.md#p11)**

## Kiến thức cần biết

Nhóm thanh toán cam kết quỹ ngay đầu chương trình 90 ngày. Mỗi hộ có một người đại diện đã đồng ý và chưa bị liên hệ hai lần trong kỳ gần nhất. Có thể không hỗ trợ hoặc chọn gói QR, gói QR kèm đối soát hóa đơn, trong một, hai hoặc ba kỳ 15 ngày. Quỹ giới hạn toàn bộ chi phí đã cam kết, kể cả hỗ trợ không tạo thêm hoạt động. Mục tiêu là lãi dự kiến từ dòng tiền ngoài ngân hàng cộng giá trị nguồn vốn theo số dư cuối ngày, trừ hỗ trợ. Đơn vị nghìn đồng. So sánh ưu đãi QR đại trà và xếp theo lãi trên mỗi đơn vị chi phí. Không biến tiền chuyển nội bộ thành số dư mới. Xem [AR25, UP và COST](../../RESEARCH.md).

Một hộ nhận thêm 100 nghìn trong ngày, 60 nghìn đến từ tài khoản khác cùng ngân hàng. Số dư tăng ròng cho toàn ngân hàng chỉ là 40 nghìn. Nếu giữ lại 75% sang ngày hôm sau và không có giao dịch mới, số dư ròng cuối hai ngày là 40 và 30, bình quân 35. Giá trị vốn tính theo 70 nghìn-ngày, không cộng cả số dư gộp lẫn phần bên ngoài.

## Đề bài giao cho kỹ sư

Dùng mã hộ tổng hợp, hồ sơ người đại diện, thị trường khu vực, doanh thu tham chiếu, giới hạn tiếp cận và tỷ lệ dịch chuyển. Chốt trước thời hạn và gói cho mỗi hộ. Tối đa hóa lãi 90 ngày với tổng chi phí không vượt quỹ. Trả JSON chứa `rows` gồm `household`, `package`, `days`, cùng `objective`, `status`, `spent`, `bound`, `gap`. Chấm độc lập bằng cách cộng dòng tiền từng ngày. Đo số dư mới bình quân, số hộ hoạt động thật trong mô phỏng, chi phí trên hộ và mức duy trì sau hỗ trợ.

Nếu cùng giá trị, ưu tiên giữ nghiệm cũ, sau đó gói có mã nhỏ và kỳ ngắn hơn. Quỹ bằng 0, tất cả điểm âm hoặc không có hộ hợp lệ phải cho phép bỏ qua. Kiểm tra trường hợp tất cả dòng tiền đến từ nội bộ, một hộ không thể nhận hai gói, hạ quỹ đi một đơn vị và cơ chế khi bảng quy hoạch động vượt giới hạn.

## Bài giải tham khảo

[flows.py](flows.py) dùng 90 ngày. Mã hộ bằng phần nguyên mã hồ sơ chia hai, chỉ thành viên có mã chẵn đại diện. Mỗi hộ là một cửa hàng giả định và dùng một tỷ lệ chi tiêu khác nhau. Doanh thu ngày tham chiếu $T$ bằng (5 lần thu nhập tháng + 3 lần chi tiêu tháng) chia 30. Hệ số theo ngày $s_t$ kết hợp chu kỳ 7 ngày, chu kỳ 30 ngày khác pha theo vùng và phần tăng đầu kỳ. Hộ không được hỗ trợ có xác suất hoạt động $p_0=0{,}07+0{,}4d+0{,}15a$ theo mức quen kênh số $d$ và hoạt động $a$.

Với $L$ ngày hỗ trợ, xác suất hoạt động tăng thêm là $(1-p_0)(1-\exp(-D r L/15))$. Hệ số $r$ cho QR bằng $0{,}17+0{,}16d$, cho gói đối soát bằng $0{,}19+0{,}28a+0{,}12g$ với phân khúc $g$. Sau ngày $L$, phần tăng thêm này giảm theo $b+(1-b)\exp(-(t-L)/18)$, trong đó $b$ phụ thuộc phân khúc, gói và hệ số duy trì. Không giả định mọi hộ giữ nguyên hành vi sau hỗ trợ.

Gọi $q_t$ là mức tăng xác suất ở ngày $t$. Dòng tiền tăng từ bên ngoài là $F_t=T s_t q_t (1-m)$, với $m$ là tỷ lệ nội bộ đã chặn trong [0,1]. Số dư cuối ngày $B_t=(0{,}66+0{,}05g)B_{t-1}+F_t$ và $B_0=0$. Tính cả sổ gộp với $m=0$ để đo mức sai khi bỏ qua dịch chuyển. Lãi là 15 điểm cơ bản nhân tổng $F_t$ cộng 4%/365 nhân tổng $B_t$ trừ chi phí cam kết. Đây là lãi thanh toán và lợi ích giữ vốn theo thời gian, hai nguồn thu giả định khác nhau. Không ghi nhận giá trị sau ngày 90. Các hệ số có thể thử trong `CONTROLS`. Khi quyết định, $D=1$ và tỷ lệ nội bộ dự báo theo hồ sơ. Khi chấm, nhu cầu và tỷ lệ dịch chuyển chịu hai cú sốc ẩn. Phần ứng dụng dùng giả định kinh tế, chưa ước lượng mô hình hành vi.

[model.py](model.py) quy đổi mỗi 15 ngày QR thành một đơn vị quỹ, gói đối soát cần hai đơn vị cùng kỳ. Mặc định mỗi đơn vị bằng 15 nghìn đồng. Lấy phần nguyên của tổng quỹ chia giá đơn vị. Với $V_i(c)$ là lãi cao nhất khi xét $i$ hộ và còn ngân sách cho phép là $c$, tính giá trị lớn nhất giữa $V_{i-1}(c)$ và $V_{i-1}(c-c_j)+v_{ij}$ với mọi gói đủ quỹ. Luôn đọc hàng trước nên không thể chọn một hộ hai lần. Mỗi nghiệm hoặc bỏ hộ cuối hoặc dùng đúng một trong sáu phương án của hộ đó. Lập luận quy nạp cho nghiệm tối ưu.

Sáu phương án, $n$ hộ, $B$ đơn vị quỹ cần $O(6nB)$ thời gian, hai hàng điểm và $n(B+1)$ byte truy vết. Tận dụng tổng cấp số nhân cho số ngày lưu tiền còn lại và dùng lại hệ số chung theo vùng, phân khúc, gói. [audit.py](audit.py) kiểm riêng bằng truy hồi số dư từng ngày. [Kiểm thử](test_p11.py) đối chiếu vét cạn và sửa sai một tệp thực.

Trên 40 triệu ô, bỏ ràng buộc quỹ khỏi từng hộ và tính cận trên $\lambda B + \sum_i \max(0,\max_j(v_{ij}-\lambda c_j))$ cho giá quỹ $\lambda\geq 0$. Thử 25 mức giá bằng chia đôi. Chỉ giữ các phương án thỏa quỹ, so thêm với tham lam. Ghi **FEASIBLE** kể cả khi cận sát điểm. Với dữ liệu nhỏ, dùng `--set dp_cells=0` để ép thử. Khi quỹ không ràng buộc, chọn từng phương án tốt nhất là chính xác.

### Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Hạt 42, 1.000 hồ sơ tương ứng 500 hộ. Chọn 136 hộ, cam kết 7.500 nghìn. Mô phỏng có 89 hộ hoạt động, trong đó 43 hộ tăng thêm khi so với không hỗ trợ, còn 20 hộ tăng thêm ở ngày 90. Chi phí tương ứng là 84,27 nghìn trên hộ hoạt động hoặc 174,42 nghìn trên hộ tăng thêm. Nếu mẫu số bằng 0 thì để trống. Sử dụng cùng biến ngẫu nhiên cho ba thời điểm giả định hoạt động có tính lồng nhau. Khác với số hộ đã mô phỏng, chỉ tiêu lãi và số dư là kỳ vọng có điều kiện.

Số dư tăng gộp bình quân ngày là 828.978 nghìn, chỉ 391.157 nghìn đến từ bên ngoài. Lãi chấm lần lượt là 1.707 nghìn khi đại trà, 7.205 nghìn khi xếp theo tỷ lệ và 10.607 nghìn khi giải toàn danh mục. Cùng hạt, khi nhân đôi tỷ lệ dịch chuyển, phương án toàn danh mục đạt 310 nghìn, thấp hơn 346 nghìn của tham lam. Nhánh đối ngẫu ở cấu hình gốc cho cùng lãi 10.607 nghìn, thời gian giải một lượt khoảng 1,3 ms so với 6,9 ms của quy hoạch động. Chưa thể ngoại suy tốc độ từ một lượt.

## Thực hành

Chạy `.\.venv\Scripts\python.exe -m pytest projects/P11 -q`. Thêm giới hạn riêng số máy đối soát theo vùng. Chấm 30 điểm cho sổ số dư gộp và ròng, 35 điểm cho giới hạn quỹ và thiết bị, 20 điểm cho đối chiếu vét cạn và 15 điểm cho giải thích đường đánh đổi chi phí và duy trì. Dùng lại ngân sách ở các vùng hoặc cộng trùng vốn nội bộ thì chưa đạt.

## Triển khai

Cần liên kết các tài khoản cùng hộ đúng quyền, nhận diện dòng tiền từ ngoài, tách tiền hàng và chuyển khoản nội bộ, kiểm chứng chu kỳ bán hàng và đo hoạt động sau ưu đãi. Không suy số dư mới của toàn ngân hàng từ số dư tài khoản được quảng bá. Dùng nhóm đối chứng, theo dõi phản hồi, chi phí, mức duy trì, yêu cầu hỗ trợ và sai số mô hình theo vùng. Dừng hỗ trợ mới nếu giá vốn, liên kết sai hộ hoặc tỷ lệ duy trì khiến lợi ích không còn đủ. Giữ các cam kết đã cấp theo điều kiện được phê duyệt.
