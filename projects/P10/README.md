# Có nên liên hệ người dễ rời bỏ nhất khi chỉ đủ quỹ hỗ trợ một số ít?

```powershell
.\.venv\Scripts\python.exe lab.py run P10 --profile small --seed 42
.\.venv\Scripts\python.exe lab.py run P10 --profile small --seed 42 --set shock=-0.8
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Dự báo xác suất tốt hơn có thể chọn sai khách?](../../training/defense/questions.md#p10)**

**[Bài tự chấm · Đánh giá chính sách theo lô](../../training/impact/README.md)**

## Kiến thức cần biết

Nhóm giữ chân chốt danh sách sau ngày cuối kỳ. Mỗi khách có thể không được liên hệ, nhận hướng dẫn giao dịch số ngày 1 hoặc được hẹn hỗ trợ ngày 7. Chỉ khách đồng ý, đã giảm hoạt động ít nhất mức cấu hình, hoạt động hiện tại không quá 0,65 và ít hơn hai lần tiếp cận gần đây mới được xét. Mỗi can thiệp trọn gói tốn cùng một mức phí giả lập. Tối đa hóa lãi tăng thêm sau 90 ngày, đơn vị nghìn đồng. Thành công bền vững nghĩa là còn hoạt động ở cả ngày 60 và 90, được mô hình hóa bằng một nhãn nhị phân chung.

Đặt $p_a$ là xác suất bền vững nếu chọn hành động $a$, $m$ là lãi đóng góp nếu còn hoạt động và $c$ là phí. Điểm là $m(p_a-p_0)-c$. Với $m=100$, $c=5$, người có xác suất từ 5% lên 6% cho điểm −4 dù rủi ro rất cao. Người từ 50% lên 60% cho điểm +5. Khi quỹ là 5, liên hệ người thứ hai sẽ tốt hơn 9 nghìn. Xem [căn cứ](../../RESEARCH.md) AR25, UP, COST, GUARD. Ngân hàng có mô tả nhận diện nguy cơ. Mọi chính sách can thiệp và tham số ở đây do nhóm đặt.

## Đề bài giao cho kỹ sư

Dùng hồ sơ hiện tại và hai nhóm lịch sử đã đủ 90 ngày theo dõi. Huấn luyện mô hình bền vững từng nhánh trên đối chứng và hai nhánh can thiệp ngẫu nhiên. Chọn mức phạt bằng tập xác nhận muộn hơn. Dùng xác suất suy ra từ dữ liệu trước ngày chốt để chọn tối đa một hành động mỗi khách dưới quỹ. So phương án ưu tiên nguy cơ và ưu tiên phản hồi, cùng quy tắc đủ điều kiện. Nộp JSON với `rows` gồm `id`, `arm`, `day`, tổng `objective`, `status`, `bound`, `gap`. So với xác suất hằng từng nhánh trên khách mới, báo hiệu chỉnh và kết quả chính sách. Cấm đưa dữ liệu chấm vào huấn luyện.

Ràng buộc là tổng chi không quá quỹ, mỗi khách một lần, đúng kênh và ngày, không tự nới giới hạn. Không liên hệ luôn khả thi. Đồng điểm ưu tiên nhánh có ngày sớm hơn, sau đó mã khách nhỏ hơn. Loại điểm không dương ở phương án tối ưu. Kiểm trường hợp ngân sách bằng 0, độ tác động bằng 0, nhánh gây hại, nhãn đến muộn, thay thứ tự, ngưỡng vừa đủ và nghiệm vét cạn nhỏ.

## Bài giải tham khảo

[learning.py](learning.py) tạo một thử nghiệm lịch sử riêng, mỗi người xuất hiện đúng một lần và không có mặt trong dân số hiện tại. Mặc định lấy 7.200 hồ sơ. Ba nhánh có xác suất phân công bằng nhau. Tính ngày tương đối với ngày chốt. Các lượt huấn luyện ở ngày −420 đến −300 có kết quả sau 90–95 ngày. Tập xác nhận ở ngày −190 đến −96 hoàn toàn muộn hơn. Chỉ nhận nhãn đủ hạn và được ghi nhận trước mốc tương ứng. Dữ liệu lịch sử dùng để sinh mô hình có thể tái tạo bằng hạt trong manifest. Tệp `input.json` lưu trọng số, số hồ sơ, mốc của từng nhánh và dự báo, không lưu kết quả tương lai.

Với mỗi nhánh, hồi quy logistic dùng bảy thành phần gồm hằng, hoạt động, quen thuộc kênh số, mức giảm, số tiếp cận gần nhất, phân khúc và tích giữa mức hoạt động với độ quen kênh số. Phép đổi thang là hằng số đặt trước. Tối thiểu hóa âm log hợp lý cộng phạt bình phương bằng lặp Newton, thử hệ số 1, 8, 32 và chọn theo sai số Brier trên tập xác nhận. Nếu thiếu nhánh hoặc không hội tụ, dừng để kiểm tra. Không đưa mã định danh, hạt hay kết quả chấm vào mô hình.

[model.py](model.py) tính lãi khi một khách duy trì hoạt động là $70+\min(200,0{,}009\times\text{chi tiêu tháng})$. Cách đối chứng dùng nhánh có tỷ lệ bền vững quan sát cao hơn trong lịch sử, xếp theo nguy cơ $1-p_0$. Hai đối chứng khác lần lượt ưu tiên xác suất phản hồi sau hỗ trợ và xếp theo nguy cơ sau khi loại điểm âm, cá nhân hóa nhánh. Cách giải chính chọn nhánh có lãi tăng thêm dự báo lớn hơn trên từng hồ sơ, bỏ điểm không dương rồi lấy theo thứ tự giảm dần tới khi hết quỹ. Nếu một khách được chọn mà điểm thấp hơn người bị bỏ qua thì đổi chỗ không tốn thêm phí. Vì mỗi liên hệ đều có cùng phí, lặp phép đổi cho nghiệm tối ưu trên dự báo. Tính chất này mất nếu chi phí theo kênh khác nhau.

Tính với $m$ dòng lịch sử, $p=7$ biến, $I$ vòng Newton và $n$ hồ sơ hiện tại. Chi phí học mỗi tổ hợp nhánh và hệ số là $O(I(mp^2+p^3))$. Xếp hạng $O(n\log n)$, bộ nhớ (O(mp+np)). Lưu xác suất một lần để dùng chung cả bốn chính sách. [audit.py](audit.py) tính lại xác suất từ từng trọng số bằng số học vô hướng, kiểm thời gian, phân công, quỹ và cận tối ưu. [test_p10.py](test_p10.py) duyệt tất cả lựa chọn cho mẫu nhỏ và thay nhãn đến trễ để phát hiện rò rỉ.

Bộ chấm tạo thử nghiệm ảo trên **khách mới đủ điều kiện** với đúng một nhánh ngẫu nhiên mỗi người, dùng chung cho các chính sách. Brier là trung bình bình phương sai số xác suất. ECE là trung bình có trọng số của độ lệch giữa xác suất và tần suất quan sát trong năm khoảng bằng nhau. Chỉ số `uplift_rmse` được chấm riêng bằng hiệu xác suất thật mà trình mô phỏng biết. Chỉ tiêu chính là lãi kỳ vọng theo hiệu xác suất này, không phải tiền đã thu. Hai cột `durable_with`, `durable_without` dùng cùng biến ngẫu nhiên để đo chênh trên một lượt mô phỏng. `unnecessary` đếm các liên hệ có tác động không dương. Không thể nhận biết trực tiếp từng khách như vậy ngoài đời.

### Phản ví dụ và độ nhạy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Với 1.000 hồ sơ, hạt 42, có 306 hồ sơ đủ điều kiện. Brier của hồi quy là 0,238, thấp hơn xác suất hằng 0,256. ECE lại nhỉnh hơn theo hướng xấu, 0,077 so với 0,074. Trong 130 liên hệ, cách ưu tiên rủi ro cơ bản có 69 tác động âm. Lãi chấm của cách tối ưu là 2.138,10 nghìn, thấp hơn dự báo 3.463,70 nghìn. Ở quy mô 80 hồ sơ cùng hạt, xếp theo phản hồi đạt 94,09 nghìn, cao hơn 90,82 của cách tối ưu. Đây là mẫu phát triển, chưa đủ để xếp hạng chung.

Khi giữ nguyên lịch sử và giảm tác động tương lai bằng `--set shock=-0.8`, danh sách không đổi nhưng lãi chấm còn −1.457,91 nghìn. Khi đặt `--set effect=0` cho cả hai kỳ, bộ học vẫn có thể thấy hiệu ứng ngẫu nhiên. Cả bốn chính sách đều mất 650 nghìn trên lượt này. Vì vậy cần đối chứng liên tục và quyền tạm ngừng.

## Thực hành

Chạy `.\.venv\Scripts\python.exe -m pytest projects/P10 -q`. Thử đổi phí hỗ trợ ngày 7 thành gấp ba, thay bước sắp xếp bằng quy hoạch động theo quỹ rồi kiểm tra với vét cạn. Chấm 30 điểm cho ràng buộc và quỹ, 35 điểm cho chứng minh và so sánh nghiệm nhỏ, 20 điểm cho kiểm tra mốc quan sát, 15 điểm cho giải thích thua. Bài dùng nhãn tương lai chưa đạt.

## Triển khai

Trước khi thử cần thống nhất định nghĩa hoạt động, phí thực chi, độ trễ của nhãn, quyền từ chối, cửa sổ không làm phiền và chi phí duy trì nhóm đối chứng. Thực tế thường không phân công ngẫu nhiên, dữ liệu cũ có thể không bao phủ đầy đủ người hiện tại. Chưa có bằng chứng về nguyên nhân rời bỏ hay độ bền ngoài 90 ngày. Theo dõi dịch chuyển theo nhánh, tác động ròng và khiếu nại. Dừng nếu tín hiệu xấu vượt giới hạn đã duyệt và quay về hỗ trợ theo yêu cầu.
