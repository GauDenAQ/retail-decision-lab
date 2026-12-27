# Chia ngân sách thử sản phẩm thế nào khi xem kết quả nhiều lần?

```powershell
.\.venv\Scripts\python.exe lab.py run P12 --profile small --seed 42
.\.venv\Scripts\python.exe lab.py run P12 --profile small --seed 42 --set effect_scale=0
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Chi bình quân có đủ để quyết định mở thử?](../../training/defense/questions.md#p12)**

## Kiến thức cần biết

Nhóm thử sản phẩm quyết định trước khi có kết quả về số cặp thử–đối chứng, thời lượng và số lượt xem tại mỗi phân khúc. Mỗi khách chỉ tham gia một lần. Có thể giữ chính sách ban đầu mà không thử. Ngân sách cam kết tổng của cả ba phân khúc phải đủ cả khi không dừng sớm. Mỗi phân khúc có thể thử một lần hoặc dùng hai đợt độc lập với điều kiện dừng đã chốt. Mục tiêu là lãi tăng thêm kỳ vọng trong 90 ngày, nghìn đồng, sau chi phí thử và thời gian chờ. So chia đều, phân bổ theo độ lệch chuẩn và chính sách dừng sớm.

Ví dụ có sáu lần xem giả thuyết, mỗi lần dùng mức 5%. Nếu độc lập và tất cả hiệu ứng bằng 0, xác suất có ít nhất một báo nhầm là $1-0{,}95^6\approx26{,}49\%$. Dùng mức $0{,}05/6$ cho từng phép thử hợp lệ thì xác suất báo nhầm toàn bộ không vượt 5% theo bất đẳng thức hợp, kể cả có phụ thuộc. Xem [căn cứ chung](../../RESEARCH.md) NEY, BONF và PEAK. Mọi con số triển khai ở đây là giả định mô phỏng.

## Đề bài giao cho kỹ sư

Cho số khách mỗi ngày, công suất tuyển, phí một cặp, phí mỗi ngày, độ lệch chuẩn và hiệu ứng kế hoạch của ba phân khúc. Đặt trước số cặp theo bội 20, tối đa 240 cặp mỗi phân khúc. Một cặp gồm một khách thử và một đối chứng độc lập. Phương án hai đợt dùng hai khối cỡ bằng nhau, mỗi khối tròn số lô. Giới hạn thời gian áp dụng riêng từng phân khúc chạy song song. Nếu không có phương án khả thi ngoài bỏ qua thì không chi. Khi hòa ưu tiên chi phí thấp, sau đó thứ tự phân khúc, số lô và lượt xem. Nộp JSON gồm ba dòng `segment`, `pairs`, `days`, `looks` và tổng `committed`, `objective`, `bound`, `gap`, `status`.

Khóa kế hoạch rồi chấm hai thế giới dùng chung nhiễu. Một thế giới có hiệu ứng bằng 0 để đo báo nhầm. Thế giới còn lại có hiệu ứng thật ẩn để đo công suất, xác suất triển khai nhầm hoặc bỏ lỡ lợi ích, lãi ròng, chi phí và tổn thất cơ hội thử nghiệm. Phải thử cả quỹ bằng 0, quỹ sát biên, dừng sớm, nhiều lần nhìn và phân bổ ngay khi độ lệch chuẩn không phản ánh lợi ích kinh doanh.

## Bài giải tham khảo

[design.py](design.py) ước lượng tỷ trọng lưu lượng từ dân số ngày chốt. Với $n_g$ hồ sơ ở nhóm $g$ trong $n$ quan sát, dự báo số người mỗi ngày bằng $240(n_g+10)/(n+30)$ làm tròn, tối thiểu 8 người nếu có dữ liệu. Công suất cặp mỗi ngày là phần nguyên của lưu lượng chia 7. Không có hồ sơ thì không mở thử nghiệm. Các nhóm chạy song song với công suất tuyển riêng. Hệ số 10 làm trơn là giả định, không phải số mẫu thử thu được.

Hiệu ứng kế hoạch trong ba phân khúc là 0,65, 1,7 và 1,9 nghìn/người. Độ lệch chuẩn kết quả mỗi nhánh là 4, 7 và 10, giả định đã biết. Phí trên cặp là 1, 2, 3 và phí mỗi ngày là 4, 6, 8 nghìn. Dùng một kiểm định chuẩn một phía cho hiệu ứng dương. Mỗi lần có $m$ cặp độc lập nên sai số chuẩn của chênh lệch hai trung bình là $\sigma\sqrt{2/m}$. Ngưỡng $z=\Phi^{-1}(1-\alpha/(3L))$ theo số đợt $L$ đã ấn định cho phân khúc. Nếu thống kê vượt $z$ thì triển khai. Nếu dưới $-z$ thì dừng vì tín hiệu bất lợi. Chỉ trường hợp còn lại mới mở đợt hai nếu đã đăng ký. Đợt sau kiểm tra phần dữ liệu **mới**, tránh nhìn nhiều lần cùng một mẫu. Ngưỡng hại là quy tắc dừng. Mức 5% ở đây kiểm soát báo thắng sai.

Đặt $p$ là xác suất vượt ngưỡng dương, $q$ là xác suất ở giữa, $d$ ngày một đợt, $A$ lưu lượng ngày, $\delta$ hiệu ứng, $C$ phí một đợt. Giá trị kỳ vọng là

$$m\delta-C + p(90-d)A\delta + \mathbf{1}_{L=2} q [m\delta-C+p(90-2d)A\delta].$$

Chỉ nửa thử nghiệm nhận tác động mới. Không ghi nhận lợi ích cho khách đợi trong thời gian thử. Kinh phí phải đủ tất cả các đợt đã đặt, không lấy khoản có thể tiết kiệm do dừng sớm để mở thử nghiệm khác.

[model.py](model.py) xét số lô và lượt xem trong từng phân khúc, ghép dần các trạng thái chi phí và lãi. Với cùng số nhóm đã xử lý, nếu một trạng thái tốn nhiều hơn mà lãi không tăng thì mọi phần mở rộng khả thi của nó đều có phương án thay thế ít tốn hơn. Vì vậy cắt trạng thái này vẫn giữ nghiệm tối ưu. Giới hạn thô với $g$ nhóm, $B$ đơn vị quỹ và $r$ lựa chọn mỗi nhóm là $O(gB(r+\log B))$ thời gian và $O(gB)$ bộ nhớ gồm đường truy vết. Đối chứng gồm chia đều theo vòng, phân bổ gần Neyman theo lưu lượng nhân độ lệch chuẩn chia căn chi phí cặp, và chia đều có dừng sớm. Chi phí tròn ngày khiến quy tắc Neyman chỉ là xấp xỉ. Neyman nhắm tới độ chính xác ước lượng, chưa chắc tối đa lãi.

[audit.py](audit.py) tính lại điểm bằng cách cộng từng nhánh thắng sớm, dừng bất lợi và thử tiếp. [test_p12.py](test_p12.py) dùng tích Descartes của tất cả phương án làm chuẩn. Với thử hai đợt ở mức $a$ mỗi lần, khi không có tác động thì xác suất báo thắng sai tại phân khúc là $a+(1-2a)a$. Đối chiếu xác suất lý thuyết cả ba nhóm với mô phỏng. Kiểm thử còn thay dữ liệu đợt hai khi đã dừng và kiểm tra không phát sinh chi phí hoặc đảo quyết định.

### Đọc báo cáo

Bộ chấm rút một sai lệch hiệu ứng theo từng hạt, rồi lặp mô phỏng trong kịch bản ấy. Mức sai lệch mặc định bằng 0,12 độ lệch chuẩn mỗi nhánh, nhân với trị tuyệt đối hệ số tác động. `effect_scale=0` làm cả hai thế giới cùng không có hiệu ứng. Các chính sách dùng chung mảng nhiễu theo phân khúc và lô. Mô phỏng trực tiếp chênh lệch hai trung bình chuẩn, tương đương hai mẫu độc lập có cùng phương sai đã nêu. Lợi ích tiền tệ dùng kỳ vọng thật trên số khách được tiếp xúc, tránh dùng nhiễu đo để tự chấm doanh thu.

- `null_fwer` đo tỷ lệ lượt có ít nhất một báo thắng sai dưới giả thuyết không toàn cục. `null_wilson95` là khoảng Wilson 95% cho độ bất định Monte Carlo của tỷ lệ này.
- `power` lấy trung bình xác suất triển khai ở các phân khúc có hiệu ứng dương, kể cả phân khúc chưa thử. Mẫu số rỗng thì để trống.
- `wrong_selection` đếm lượt có **ít nhất một** quyết định khác với quy tắc biết trước dấu hiệu ứng thật. Tác động rất nhỏ vẫn tính là dương. Đọc kèm `oracle_regret_k`, chênh lệch tiền so với triển khai ngay các phân khúc tốt từ ngày đầu.
- `within_scenario_se_k` chỉ là sai số chuẩn trung bình lãi trong cùng kịch bản. Việc lặp nhiều lần không loại bỏ sai lệch của tham số kế hoạch.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ở 1.000 hồ sơ, hạt 42 và 5.000 lượt, phương án tối ưu dự kiến dùng 80, 240, 60 cặp trong 8, 15, 9 ngày, quỹ cam kết 934 nghìn. Báo nhầm toàn cục 4,78%, khoảng Wilson 4,22–5,41%. Công suất trung bình 37,43%. Sai ít nhất một phân khúc ở 99,86% lượt, vì hiệu ứng thứ ba thực ra chỉ khoảng 0,002 nghìn và gần như luôn bị bỏ lỡ, còn nhóm đầu cũng thường không đủ bằng chứng. Lãi chấm 24.842 nghìn, dưới cách gần Neyman 25.039 nghìn dù lãi dự báo cao hơn. Mẫu phát triển cho thấy cần đánh giá đồng thời tiền và xác suất sai. Nếu không có hiệu ứng, phương án tối ưu không mở thử nghiệm, còn chia đều phải chi 950 nghìn.

## Thực hành

Chạy `.\.venv\Scripts\python.exe -m pytest projects/P12 -q`. Thêm quy tắc triển khai khi hiệu quả vượt ngưỡng có ý nghĩa kinh doanh. Cần đổi cả giả thuyết, công thức lãi, tiêu chí sai và chuẩn đối chiếu. Chấm 35 điểm cho kiểm soát báo nhầm, 25 điểm cho ngân sách, 25 điểm cho mô phỏng và 15 điểm cho lập luận. Nhìn trước kỳ sau hoặc chi vượt cam kết thì chưa đạt.

## Triển khai

Trước khi thử thật phải xác minh lưu lượng, phương sai, phân nhóm, can nhiễu giữa khách, thời gian trưởng thành của nhãn và chi phí sai lầm mỗi hướng. Dữ liệu có đuôi nặng, thời vụ hoặc tái sử dụng khách không thỏa giả định chuẩn độc lập. Cần đăng ký trước quy tắc dừng, giám sát bất lợi theo nhóm, giữ đối chứng và phê duyệt con người trước khi mở rộng. Nếu không đủ cơ sở hoặc có hại, quay về sản phẩm hiện tại.
